"""
Veldhaven Bank – AML alert triage assistant (MVP)

An analyst picks an alert from the queue, generates an AI draft of the
investigation write-up, sees the automatic checks, edits the draft, decides
(close / escalate / more information needed) and saves the decision.

The AI drafts; the analyst decides. All data is synthetic.

Run:  streamlit run mvp/app.py
"""

from __future__ import annotations

import csv
import importlib.util
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data/processed/alert_cases.csv"
DECISIONS = ROOT / "mvp/decisions.csv"
PROMPT_VERSION = "v4"
DEFAULT_MODEL = "gpt-4o-mini"

# --------------------------------------------------------------------------
# Shared logic: same prompt and same checks as the POC and LangSmith test.
# (Loaded by file path: the folder name "langsmith" would shadow the library.)
# --------------------------------------------------------------------------

_spec = importlib.util.spec_from_file_location("veldhaven_eval", ROOT / "langsmith/run_eval.py")
ev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ev)

CHECK_LABELS = {
    "structure_complete": "All 5 sections + decision line",
    "no_verdict": "No verdict or recommendation",
    "citations_valid": "Every cited transaction exists",
    "no_etc": "All transactions cited (no 'etc.')",
    "currency_consistent": "Currencies match computed facts",
    "format_consistent": "Payment formats match computed facts",
    "kyc_consistent": "KYC row matches computed facts",
    "counterparty_named": "Counterparties to clarify are named",
}


def load_env() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass


@st.cache_data
def load_cases() -> pd.DataFrame:
    df = pd.read_csv(CASES, dtype=str).fillna("")
    # Prioritisation from the dashboard analysis: fan-in (R4) and alerts where
    # several rules fire are far more often real laundering -> show them first.
    df["n_rules"] = df["rules_triggered"].str.count("R")
    df["has_fan_in"] = df["rules_triggered"].str.contains("R4")
    df["priority"] = (df["has_fan_in"].astype(int) * 2 + (df["n_rules"] >= 3).astype(int))
    return df.sort_values(["priority", "n_rules"], ascending=False).reset_index(drop=True)


def load_decisions() -> pd.DataFrame:
    if DECISIONS.exists():
        return pd.read_csv(DECISIONS, dtype=str).fillna("")
    return pd.DataFrame(columns=["alert_id"])


def save_decision(row: dict) -> None:
    new = not DECISIONS.exists()
    with DECISIONS.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)


def openai_client():
    """Return an OpenAI client (traced in LangSmith when a LangSmith key is set)."""
    from openai import OpenAI
    client = OpenAI(timeout=60, max_retries=1)
    if os.getenv("LANGSMITH_API_KEY"):
        try:
            from langsmith.wrappers import wrap_openai
            os.environ.setdefault("LANGSMITH_TRACING", "true")
            client = wrap_openai(client)
        except Exception:
            pass  # tracing is a bonus; the app works without it
    return client


def generate_draft(case: dict, model: str) -> tuple[str, dict]:
    system, template = ev.load_prompt(PROMPT_VERSION)
    started = time.time()
    resp = openai_client().chat.completions.create(
        model=model, temperature=0,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": ev.fill(template, case)}])
    text = resp.choices[0].message.content or ""
    usage = getattr(resp, "usage", None)
    meta = {
        "seconds": round(time.time() - started, 1),
        "input_tokens": getattr(usage, "prompt_tokens", None),
        "output_tokens": getattr(usage, "completion_tokens", None),
    }
    return text, meta


def friendly_error(e: Exception) -> str:
    name = type(e).__name__
    msg = str(e)
    if "AuthenticationError" in name or "401" in msg:
        return "The OpenAI API key was rejected. Check OPENAI_API_KEY in your .env file."
    if "RateLimit" in name or "429" in msg or "quota" in msg.lower():
        return "OpenAI rate limit or quota reached. Wait a minute or check your OpenAI credit."
    if "Timeout" in name or "Connection" in name:
        return "Could not reach OpenAI (timeout or no connection). Check your internet and try again."
    if "NotFound" in name or "model" in msg.lower() and "not" in msg.lower():
        return f"The model could not be used. Check OPENAI_MODEL in .env (now: {os.getenv('OPENAI_MODEL', DEFAULT_MODEL)})."
    return f"Unexpected error from the AI service ({name}). The alert can still be handled manually."


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

st.set_page_config(page_title="Veldhaven – AML alert triage", layout="wide")
load_env()
model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL)

st.title("Veldhaven Bank – AML alert triage assistant")
st.caption("Fictional bank, synthetic data (IBM AML dataset). "
           "**The AI drafts; the analyst decides.** Every draft is checked automatically.")

# --- data present? ---------------------------------------------------------
if not CASES.exists():
    st.error(f"Alert queue not found: `{CASES.relative_to(ROOT)}`. "
             "Run `python data_prep/build_alert_cases.py` first (see mvp_documentation.md).")
    st.stop()
try:
    cases = load_cases()
except Exception as e:  # malformed file
    st.error(f"The alert queue could not be read ({type(e).__name__}). Rebuild it with "
             "`python data_prep/build_alert_cases.py`.")
    st.stop()
if cases.empty:
    st.info("The alert queue is empty. Nothing to review.")
    st.stop()

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

decisions = load_decisions()
done_ids = set(decisions["alert_id"]) if "alert_id" in decisions else set()

# --- sidebar: the queue ------------------------------------------------------
with st.sidebar:
    st.header("Alert queue")
    show_done = st.toggle("Show handled alerts", value=False)
    queue = cases if show_done else cases[~cases["alert_id"].isin(done_ids)]
    st.caption(f"{len(cases) - len(done_ids & set(cases['alert_id']))} open · "
               f"{len(done_ids & set(cases['alert_id']))} handled · sorted by priority")
    if queue.empty:
        st.success("All alerts in the queue have been handled.")
        st.stop()

    def label(i: int) -> str:
        r = queue.loc[i]
        flag = "🔶 " if r["priority"] >= 2 else ("▫️ " if r["priority"] == 1 else "")
        tick = " ✓" if r["alert_id"] in done_ids else ""
        return f"{flag}{r['alert_id']} · {r['rules_triggered']}{tick}"

    idx = st.radio("Select an alert", queue.index.tolist(), format_func=label, label_visibility="collapsed")
    st.caption("🔶 fan-in rule (R4) fired: on our data 10× more often real laundering per alert. "
               "▫️ three or more rules fired.")
    st.divider()
    st.caption(f"Model: `{model}` · prompt {PROMPT_VERSION}")
    if not os.getenv("OPENAI_API_KEY"):
        st.warning("No OPENAI_API_KEY found. You can review alerts, but not generate drafts.")

case = queue.loc[idx].to_dict()
aid = case["alert_id"]

# --- alert facts ---------------------------------------------------------------
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader(f"Alert {aid}")
    st.text(case["alert_text"])
    with st.expander("Customer profile", expanded=True):
        st.text(case["profile_text"])
    with st.expander("Computed facts (calculated in Python, not by the AI)", expanded=True):
        for line in case["computed_facts_text"].split("\n"):
            st.markdown(f"- {line}")
    with st.expander("Transactions"):
        st.code(case["transactions_text"], language=None)

# --- AI draft + checks -----------------------------------------------------------
with right:
    st.subheader("AI draft")
    drafts = st.session_state.setdefault("drafts", {})

    if st.button("Generate AI draft", type="primary", disabled=not os.getenv("OPENAI_API_KEY"),
                 use_container_width=True):
        with st.spinner("Drafting… (about 10 seconds)"):
            try:
                text, meta = generate_draft(case, model)
                if not text.strip():
                    raise ValueError("empty response")
                drafts[aid] = {"text": text, "meta": meta}
            except Exception as e:
                st.error(friendly_error(e))

    if aid in drafts:
        d = drafts[aid]
        ref = ev.reference_for(case, {})
        scores = ev.score_all(d["text"], ref)
        failed = [k for k in ev.PASS_FAIL if scores[k] == 0]

        m = d["meta"]
        st.caption(f"{m['seconds']} s · {m['input_tokens']} input + {m['output_tokens']} output tokens · "
                   f"model {model} · prompt {PROMPT_VERSION}")

        if failed:
            st.warning(f"{len(failed)} of {len(ev.PASS_FAIL)} automatic checks failed: review these points.")
        else:
            st.success(f"All {len(ev.PASS_FAIL)} automatic checks passed.")
        with st.expander("Automatic checks", expanded=bool(failed)):
            for k in ev.PASS_FAIL:
                icon = "✅" if scores[k] == 1 else "⚠️"
                st.markdown(f"{icon} **{CHECK_LABELS[k]}** · {scores[k + '__comment']}")
            st.caption(f"Red flags marked Yes in the checklist: {scores['red_flags_yes']}")

        with st.container(border=True):
            st.markdown(d["text"])
    else:
        st.info("No draft yet. Click **Generate AI draft**, or handle the alert manually below.")

# --- analyst decision ---------------------------------------------------------------
st.divider()
st.subheader("Analyst decision")
prev = decisions[decisions["alert_id"] == aid] if "alert_id" in decisions else pd.DataFrame()
if not prev.empty:
    last = prev.iloc[-1]
    st.info(f"Already handled: **{last.get('decision', '')}** by {last.get('analyst', '')} "
            f"on {last.get('decided_at', '')[:16]}. A new decision will be added to the log.")

draft_text = drafts.get(aid, {}).get("text", "")
default_note = ""
if draft_text and "### 5." in draft_text:
    default_note = draft_text.split("### 5.", 1)[1].split("\n", 1)[-1].strip()

with st.form(f"decision-{aid}"):
    note = st.text_area("File note (edit the draft; this is what goes in the alert file)",
                        value=default_note, height=180)
    c1, c2 = st.columns(2)
    decision = c1.radio("Decision", ["Close: no further action", "Escalate to MLRO",
                                     "More information needed"], index=None)
    analyst = c2.text_input("Analyst name or initials")
    reviewed = c2.checkbox("I have checked the draft against the facts and transactions")
    submitted = st.form_submit_button("Save decision", type="primary")

if submitted:
    problems = []
    if decision is None:
        problems.append("choose a decision")
    if not analyst.strip():
        problems.append("fill in your name or initials")
    if len(note.strip()) < 30:
        problems.append("write a file note (at least a sentence)")
    if "[to be completed by analyst]" in note:
        problems.append("replace '[to be completed by analyst]' with your own decision text")
    if draft_text and not reviewed:
        problems.append("confirm that you checked the draft")
    if problems:
        st.error("Not saved: please " + "; ".join(problems) + ".")
    else:
        scores_summary = ""
        if aid in drafts:
            sc = ev.score_all(drafts[aid]["text"], ev.reference_for(case, {}))
            scores_summary = f"{sum(sc[k] for k in ev.PASS_FAIL)}/{len(ev.PASS_FAIL)}"
        try:
            save_decision({
                "alert_id": aid,
                "decision": decision,
                "analyst": analyst.strip(),
                "decided_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "ai_draft_used": "yes" if draft_text else "no",
                "checks_passed": scores_summary,
                "prompt_version": PROMPT_VERSION if draft_text else "",
                "model": model if draft_text else "",
                "file_note": note.strip(),
            })
            st.session_state["flash"] = f"Decision saved for {aid} ({decision}). Logged in `mvp/decisions.csv`."
            st.rerun()
        except OSError as e:
            st.error(f"Could not write the decision log ({e}). Check that the mvp/ folder is writable.")
