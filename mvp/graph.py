"""
Veldhaven Bank – AML alert triage: the MVP workflow as a LangGraph graph.

    START → gather_facts → draft ─┬→ check → human_review ─┬→ log_decision → END
                                  └──────────(no draft)──┘ └─(invalid: ask again)─┘

- gather_facts : the alert case with its computed facts (calculated in Python, not by the AI)
- draft        : one call to the LLM with prompt v4 (skipped for manual handling or on error)
- check        : the 8 deterministic checks from langsmith/run_eval.py
- human_review : the graph PAUSES here (LangGraph interrupt) until the analyst decides.
                 The decision is validated; an invalid one sends the analyst back.
- log_decision : the decision is appended to mvp/decisions.csv (audit trail)

The AI drafts; the analyst decides. The graph cannot reach log_decision without a
valid human decision. When LANGSMITH_API_KEY is set, every run is traced in LangSmith,
step by step.

Used by mvp/app.py (Streamlit). Run this file directly for a one-alert demo in the terminal:
    python mvp/graph.py --alert A0321502          (live draft, needs OPENAI_API_KEY)
    python mvp/graph.py --alert A0321502 --manual (no AI, manual handling)
    python mvp/graph.py --mermaid                 (prints the graph as a Mermaid diagram)
"""

from __future__ import annotations

import csv
import importlib.util
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, TypedDict

import pandas as pd
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

try:  # name differs between LangGraph versions
    from langgraph.checkpoint.memory import InMemorySaver
except ImportError:  # pragma: no cover
    from langgraph.checkpoint.memory import MemorySaver as InMemorySaver

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data/processed/alert_cases.csv"
DECISIONS = ROOT / "mvp/decisions.csv"
PROMPT_VERSION = "v4"
DEFAULT_MODEL = "gpt-4o-mini"
DECISION_OPTIONS = ["Close: no further action", "Escalate to MLRO", "More information needed"]
PLACEHOLDER = "[to be completed by analyst]"

# Shared prompt + checks (loaded by path: the folder name "langsmith" shadows the library)
_spec = importlib.util.spec_from_file_location("veldhaven_eval", ROOT / "langsmith/run_eval.py")
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)


class TriageState(TypedDict, total=False):
    alert_id: str
    case: dict
    model: str
    manual: bool              # True: no AI draft, the analyst handles the alert manually
    draft: str
    draft_meta: dict
    draft_error: str          # exception text if the AI call failed
    checks: dict              # output of ev.score_all (pass/fail + comments + red flags)
    checks_failed: list
    status: str
    review_errors: list       # why the last decision was refused
    decision: dict
    logged_at: str


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def load_env() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    if os.getenv("LANGSMITH_API_KEY"):
        os.environ.setdefault("LANGSMITH_TRACING", "true")  # LangGraph then traces every run


def openai_client():
    """OpenAI client; wrapped for LangSmith token/cost details when a key is set."""
    from openai import OpenAI
    client = OpenAI(timeout=60, max_retries=1)
    if os.getenv("LANGSMITH_API_KEY"):
        try:
            from langsmith.wrappers import wrap_openai
            client = wrap_openai(client)
        except Exception:
            pass  # tracing is a bonus; the graph works without it
    return client


def openai_draft(case: dict, model: str) -> tuple[str, dict]:
    """The one AI step: prompt v4 + this alert's case → draft text."""
    system, template = ev.load_prompt(PROMPT_VERSION)
    started = time.time()
    resp = openai_client().chat.completions.create(
        model=model, temperature=0,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": ev.fill(template, case)}])
    text = resp.choices[0].message.content or ""
    usage = getattr(resp, "usage", None)
    return text, {"seconds": round(time.time() - started, 1),
                  "input_tokens": getattr(usage, "prompt_tokens", None),
                  "output_tokens": getattr(usage, "completion_tokens", None)}


def stub_draft_from_env() -> Optional[Callable]:
    """Tests only: VELDHAVEN_DRAFT_STUB=<file> makes the draft step return that file's text."""
    path = os.getenv("VELDHAVEN_DRAFT_STUB")
    if not path:
        return None
    text = Path(path).read_text(encoding="utf-8")
    return lambda case, model: (text, {"seconds": 0.0, "input_tokens": 0, "output_tokens": 0})


def load_case(alert_id: str) -> dict:
    df = pd.read_csv(CASES, dtype=str).fillna("")
    row = df[df["alert_id"] == alert_id]
    if row.empty:
        raise KeyError(f"alert {alert_id} not found in {CASES.name}")
    return row.iloc[0].to_dict()


def validate_decision(answer: dict, has_draft: bool) -> list[str]:
    """The rules a human decision must meet before it can be logged."""
    problems = []
    note = (answer.get("note") or "").strip()
    if answer.get("decision") not in DECISION_OPTIONS:
        problems.append("choose a decision")
    if not (answer.get("analyst") or "").strip():
        problems.append("fill in your name or initials")
    if len(note) < 30:
        problems.append("write a file note (at least a sentence)")
    if PLACEHOLDER in note:
        problems.append(f"replace '{PLACEHOLDER}' with your own decision text")
    if has_draft and not answer.get("reviewed"):
        problems.append("confirm that you checked the draft")
    return problems


def append_decision(path: Path, row: dict) -> None:
    new = not path.exists() or path.stat().st_size == 0  # empty file: write the header again
    with path.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)


# --------------------------------------------------------------------------
# The graph
# --------------------------------------------------------------------------

def build_graph(draft_fn: Optional[Callable] = None, decisions_path: Path = DECISIONS, checkpointer=None):
    draft_fn = draft_fn or stub_draft_from_env() or openai_draft

    def gather_facts(state: TriageState) -> dict:
        case = state.get("case") or load_case(state["alert_id"])
        return {"case": case, "alert_id": case["alert_id"], "status": "Facts ready",
                "model": state.get("model") or os.getenv("OPENAI_MODEL", DEFAULT_MODEL)}

    def draft(state: TriageState) -> dict:
        if state.get("manual"):
            return {"draft": "", "status": "Manual handling (no AI draft)"}
        try:
            text, meta = draft_fn(state["case"], state["model"])
            if not text.strip():
                raise ValueError("empty response from the model")
            return {"draft": text, "draft_meta": meta, "draft_error": "", "status": "Draft written"}
        except Exception as e:  # the analyst can still handle the alert manually
            return {"draft": "", "draft_error": f"{type(e).__name__}: {e}", "status": "AI draft failed"}

    def check(state: TriageState) -> dict:
        scores = ev.score_all(state["draft"], ev.reference_for(state["case"], {}))
        failed = [k for k in ev.PASS_FAIL if scores[k] == 0]
        return {"checks": scores, "checks_failed": failed,
                "status": "Draft ready – CHECK NOTES" if failed else "Draft ready – awaiting analyst"}

    def human_review(state: TriageState) -> dict:
        answer = interrupt({  # ⏸ the graph waits here for the analyst
            "alert_id": state["alert_id"],
            "status": state.get("status"),
            "has_draft": bool(state.get("draft")),
            "checks_failed": state.get("checks_failed", []),
            "previous_errors": state.get("review_errors", []),
        })
        problems = validate_decision(answer, has_draft=bool(state.get("draft")))
        if problems:
            return {"review_errors": problems, "status": "Decision refused – see errors"}
        return {"decision": answer, "review_errors": [], "status": "Decision accepted"}

    def log_decision(state: TriageState) -> dict:
        d, scores = state["decision"], state.get("checks") or {}
        used = bool(state.get("draft"))
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        append_decision(decisions_path, {
            "alert_id": state["alert_id"],
            "decision": d["decision"],
            "analyst": d["analyst"].strip(),
            "decided_at": now,
            "ai_draft_used": "yes" if used else "no",
            "checks_passed": f"{sum(scores[k] for k in ev.PASS_FAIL)}/{len(ev.PASS_FAIL)}" if used else "",
            "prompt_version": PROMPT_VERSION if used else "",
            "model": state.get("model", "") if used else "",
            "file_note": d["note"].strip(),
        })
        return {"logged_at": now, "status": "Decided and logged"}

    g = StateGraph(TriageState)
    g.add_node("gather_facts", gather_facts)
    g.add_node("draft", draft)
    g.add_node("check", check)
    g.add_node("human_review", human_review)
    g.add_node("log_decision", log_decision)
    g.add_edge(START, "gather_facts")
    g.add_edge("gather_facts", "draft")
    g.add_conditional_edges("draft", lambda s: "check" if s.get("draft") else "human_review",
                            {"check": "check", "human_review": "human_review"})
    g.add_edge("check", "human_review")
    g.add_conditional_edges("human_review", lambda s: "human_review" if s.get("review_errors") else "log_decision",
                            {"human_review": "human_review", "log_decision": "log_decision"})
    g.add_edge("log_decision", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


# --------------------------------------------------------------------------
# Terminal demo
# --------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--alert", default="A0321502")
    p.add_argument("--manual", action="store_true", help="skip the AI draft")
    p.add_argument("--mermaid", action="store_true", help="print the graph as Mermaid and exit")
    a = p.parse_args()
    load_env()
    graph = build_graph()
    if a.mermaid:
        print(graph.get_graph().draw_mermaid())
        raise SystemExit
    cfg = {"configurable": {"thread_id": f"cli-{a.alert}-{int(time.time())}"}}
    graph.invoke({"alert_id": a.alert, "manual": a.manual}, cfg)
    st = graph.get_state(cfg)
    print(f"\nPaused before: {st.next} · status: {st.values.get('status')}")
    if st.values.get("draft"):
        print("\n" + st.values["draft"][:1500] + "\n…")
        print("Failed checks:", st.values.get("checks_failed") or "none")
    if st.values.get("draft_error"):
        print("AI draft failed:", st.values["draft_error"])
    print("\nYour decision:")
    for i, o in enumerate(DECISION_OPTIONS, 1):
        print(f"  {i}. {o}")
    choice = DECISION_OPTIONS[int(input("Number: ")) - 1]
    answer = {"decision": choice, "analyst": input("Initials: "),
              "note": input("File note: "), "reviewed": input("Checked the draft? (y/n): ").lower() == "y"}
    graph.invoke(Command(resume=answer), cfg)
    st = graph.get_state(cfg)
    print(f"\nStatus: {st.values.get('status')}", st.values.get("review_errors") or "")
