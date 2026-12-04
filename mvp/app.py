"""
Glassbox – AML alert triage assistant for Veldhaven Bank (MVP)

Streamlit front end on top of a LangGraph workflow (mvp/graph.py):
    gather_facts → draft → check → ⏸ human_review → log_decision

An analyst picks an alert from the queue and starts the workflow. It runs until it pauses
for the human decision: the analyst reads the AI draft next to the computed facts, profile
and transactions, sees the automatic checks, edits the note and decides (close / escalate /
more information needed). The workflow then validates and logs the decision.

The AI drafts; the analyst decides. All data is synthetic.

Run:  streamlit run mvp/app.py     (from the repo root, so .streamlit/config.toml sets the theme)
"""

from __future__ import annotations

import html
import importlib.util
import os
import uuid
import re
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

# The workflow (loaded by path so the app runs from any working directory)
_spec = importlib.util.spec_from_file_location("veldhaven_graph", ROOT / "mvp/graph.py")
wf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wf)
ev = wf.ev  # shared prompt + checks
from langgraph.types import Command  # noqa: E402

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
STEPS = [("gather_facts", "Facts"), ("draft", "AI draft"), ("check", "Checks"),
         ("human_review", "Analyst decides"), ("log_decision", "Logged")]

INK, MUTED, ORANGE, GREEN, LINE = "#1B2430", "#4A5260", "#D9822B", "#2F7D5B", "#E2DCD5"
CSS = f"""
<style>
.block-container {{ padding-top: 4.8rem; max-width: 1500px; }}
.vh-header {{ display:flex; justify-content:space-between; align-items:center;
  background:{INK}; color:#F2EEE9; border-radius:12px; padding:14px 22px; margin-bottom:14px; }}
.vh-header .t {{ font-size:1.35rem; font-weight:700; letter-spacing:.2px; }}
.vh-header .s {{ font-size:.85rem; color:#C9C2BA; }}
.vh-header .tag {{ font-size:.8rem; border:1px solid #6B7486; border-radius:999px; padding:3px 12px; color:#E7E1DA; }}
.vh-steps {{ display:flex; gap:8px; flex-wrap:wrap; margin:4px 0 12px 0; }}
.vh-step {{ font-size:.85rem; border-radius:999px; padding:4px 12px; border:1px solid {LINE}; color:{MUTED}; background:#FFFFFF; }}
.vh-step.done {{ background:#E6F2EC; border-color:#B8D9C8; color:{GREEN}; font-weight:600; }}
.vh-step.wait {{ background:#FBEBDD; border-color:{ORANGE}; color:#8A4B12; font-weight:700; }}
.vh-step.skip {{ background:#F1EEEA; color:#8B8F98; text-decoration:line-through; }}
.vh-card {{ background:#FFFFFF; border:1px solid {LINE}; border-radius:12px; padding:14px 18px; margin-bottom:12px; }}
.vh-alert-id {{ font-size:1.5rem; font-weight:700; }}
.vh-meta {{ color:{MUTED}; font-size:.9rem; }}
.vh-rules {{ margin-top:8px; font-size:.95rem; }}
.vh-rules div {{ padding:2px 0; }}
.vh-chip {{ display:inline-block; font-size:.8rem; font-weight:600; border-radius:6px; padding:2px 8px; margin-right:6px;
  background:#ECE7E1; color:{INK}; }}
.vh-chip.hot {{ background:{ORANGE}; color:{INK}; }}
.vh-in {{ color:{GREEN}; font-weight:700; }}
.vh-out {{ color:#B5651D; font-weight:700; }}
.vh-check {{ font-size:.92rem; padding:3px 0; }}
.vh-check .n {{ color:{MUTED}; font-size:.8rem; display:block; margin-left:1.5rem; }}
.vh-score {{ font-size:1.05rem; font-weight:700; }}
.vh-kv td {{ padding:3px 10px 3px 0; vertical-align:top; font-size:.92rem; }}
.vh-kv td.k {{ color:{MUTED}; white-space:nowrap; }}
</style>
"""


@st.cache_resource
def get_graph():
    """One compiled graph (with its in-memory checkpointer) for the whole app session."""
    return wf.build_graph()


@st.cache_data
def load_cases() -> pd.DataFrame:
    df = pd.read_csv(wf.CASES, dtype=str).fillna("")
    # Prioritisation from the dashboard analysis: fan-in (R4) and alerts where
    # several rules fire are far more often real laundering -> show them first.
    df["n_rules"] = df["rules_triggered"].str.count("R")
    df["has_fan_in"] = df["rules_triggered"].str.contains("R4")
    df["priority"] = (df["has_fan_in"].astype(int) * 2 + (df["n_rules"] >= 3).astype(int))
    return df.sort_values(["priority", "n_rules"], ascending=False).reset_index(drop=True)


def load_decisions() -> pd.DataFrame:
    # A missing, empty or unreadable log means "no decisions yet", never a crash
    try:
        if wf.DECISIONS.exists() and wf.DECISIONS.stat().st_size > 0:
            return pd.read_csv(wf.DECISIONS, dtype=str).fillna("")
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        pass
    return pd.DataFrame(columns=["alert_id"])


def thread_cfg(aid: str) -> dict:
    """One graph thread per alert review; a new review of the same alert gets a new thread."""
    # The checkpointer is shared by all visitors (cache_resource), so the thread id
    # includes a per-browser-session id: one visitor's review never leaks into another's.
    sid = st.session_state.setdefault("sid", uuid.uuid4().hex[:8])
    n = st.session_state.setdefault("thread_n", {}).get(aid, 0)
    return {"configurable": {"thread_id": f"{aid}-{sid}-{n}"}}


def new_thread(aid: str) -> None:
    st.session_state.setdefault("thread_n", {})
    st.session_state["thread_n"][aid] = st.session_state["thread_n"].get(aid, 0) + 1


def friendly_error(err: str) -> str:
    if "AuthenticationError" in err or "401" in err:
        return "The OpenAI API key was rejected. Check OPENAI_API_KEY in your .env file."
    if "RateLimit" in err or "429" in err or "quota" in err.lower():
        return "OpenAI rate limit or quota reached. Wait a minute or check your OpenAI credit."
    if "Timeout" in err or "Connection" in err:
        return "Could not reach OpenAI (timeout or no connection). Check your internet and try again."
    if "NotFound" in err:
        return f"The model could not be used. Check OPENAI_MODEL in .env (now: {os.getenv('OPENAI_MODEL', wf.DEFAULT_MODEL)})."
    return "The AI draft could not be made. The alert can still be handled manually."


# ---------- small render helpers ----------------------------------------------------

def kv_lines(text: str) -> dict:
    out = {}
    for line in text.split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def kv_table(text: str) -> str:
    rows = "".join(f"<tr><td class='k'>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>"
                   for k, v in kv_lines(text).items())
    return f"<table class='vh-kv'>{rows}</table>"


def highlight_fact(line: str) -> str:
    t = html.escape(line)
    t = re.sub(r"\b(INSIDE|no issues found)\b", r"<span class='vh-in'>\1</span>", t)
    t = re.sub(r"\b(OUTSIDE|ISSUES FOUND)\b", r"<span class='vh-out'>\1</span>", t)
    if ":" in t:
        k, v = t.split(":", 1)
        t = f"<b>{k}:</b>{v}"
    return t


def transactions_df(text: str) -> pd.DataFrame:
    lines = [l for l in text.split("\n") if "|" in l]
    if not lines:
        return pd.DataFrame()
    head = [c.strip() for c in lines[0].split("|")]
    rows = [[c.strip() for c in l.split("|")] for l in lines[1:]]
    rows = [r for r in rows if len(r) == len(head)]
    return pd.DataFrame(rows, columns=head)


def steps_html(values: dict, nxt: tuple) -> str:
    """Workflow badges: done (green) · waiting (orange) · skipped · not yet."""
    out = []
    for key, name in STEPS:
        if key == "draft" and values.get("manual"):
            cls, mark = "skip", ""
        elif key == "draft" and values.get("draft_error"):
            cls, mark = "skip", ""
        elif key == "check" and values and not values.get("checks"):
            cls, mark = ("skip", "") if (values.get("manual") or values.get("draft_error")) else ("", "○ ")
        elif key == "human_review":
            cls, mark = ("wait", "⏸ ") if "human_review" in nxt else (("done", "✓ ") if values.get("logged_at") else ("", "○ "))
        else:
            done = {"gather_facts": bool(values.get("case")), "draft": bool(values.get("draft")),
                    "check": bool(values.get("checks")), "log_decision": bool(values.get("logged_at"))}[key]
            cls, mark = ("done", "✓ ") if done else ("", "○ ")
        label = name + (" · waiting" if cls == "wait" else "")
        out.append(f"<span class='vh-step {cls}'>{mark}{label}</span>")
    return "<div class='vh-steps'>" + "".join(out) + "</div>"


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

st.set_page_config(page_title="Glassbox – AML alert triage", layout="wide", page_icon="🔎")
st.markdown(CSS, unsafe_allow_html=True)
wf.load_env()
model = os.getenv("OPENAI_MODEL", wf.DEFAULT_MODEL)
has_key = bool(os.getenv("OPENAI_API_KEY") or os.getenv("VELDHAVEN_DRAFT_STUB"))

st.markdown(
    "<div class='vh-header'><div><div class='t'>Glassbox · AML alert review</div>"
    "<div class='s'>For Veldhaven Bank · The AI drafts; the analyst decides. Every draft is checked automatically.</div></div>"
    f"<div class='tag'>MVP · LangGraph · {html.escape(model)} · prompt {wf.PROMPT_VERSION} · synthetic data</div></div>",
    unsafe_allow_html=True)

if not wf.CASES.exists():
    st.error(f"Alert queue not found: `{wf.CASES.relative_to(ROOT)}`. "
             "Run `python data_prep/build_alert_cases.py` first (see mvp_documentation.md).")
    st.stop()
try:
    cases = load_cases()
except Exception as e:
    st.error(f"The alert queue could not be read ({type(e).__name__}). Rebuild it with "
             "`python data_prep/build_alert_cases.py`.")
    st.stop()
if cases.empty:
    st.info("The alert queue is empty. Nothing to review.")
    st.stop()

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"), icon="✅")

graph = get_graph()
decisions = load_decisions()
done_ids = set(decisions["alert_id"]) if "alert_id" in decisions else set()

# --- sidebar: the queue ------------------------------------------------------
with st.sidebar:
    st.header("Alert queue")
    n_done = len(done_ids & set(cases["alert_id"]))
    c1, c2 = st.columns(2)
    c1.metric("Open", len(cases) - n_done)
    c2.metric("Handled", n_done)
    show_done = st.toggle("Show handled alerts", value=False)
    queue = cases if show_done else cases[~cases["alert_id"].isin(done_ids)]
    if queue.empty:
        st.success("All alerts in the queue have been handled.")
        st.stop()

    def label(i: int) -> str:
        r = queue.loc[i]
        flag = "🔶 " if r["priority"] >= 2 else ("▫️ " if r["priority"] == 1 else "")
        tick = " ✓" if r["alert_id"] in done_ids else ""
        return f"{flag}{r['alert_id']} · {r['rules_triggered']}{tick}"

    idx = st.radio("Select an alert", queue.index.tolist(), format_func=label, label_visibility="collapsed")
    st.caption("Sorted by priority. 🔶 fan-in (R4): on our data 10× more often real laundering per alert. "
               "▫️ three or more rules fired.")
    if not has_key:
        st.warning("No OPENAI_API_KEY found. You can review and decide alerts manually, but not generate drafts.")

case = queue.loc[idx].to_dict()
aid = case["alert_id"]
cfg = thread_cfg(aid)
snap = graph.get_state(cfg)
values, nxt = snap.values or {}, tuple(snap.next or ())

# --- alert summary + workflow ----------------------------------------------------
meta = kv_lines(case["alert_text"])
rules = [r.strip() for r in case["rules_triggered"].split(",") if r.strip()]
chips = "".join(f"<span class='vh-chip{' hot' if r == 'R4' else ''}'>{r}</span>" for r in rules)
rule_text = [r.strip() for r in meta.get("Rules triggered", "").split(";") if r.strip()]
rules_html = "".join(
    f"<div><span class='vh-chip{' hot' if t.startswith('R4') else ''}'>{html.escape(t.split(' ', 1)[0])}</span>"
    f"{html.escape(t.split(' ', 1)[1] if ' ' in t else '')}</div>" for t in rule_text)
prio = ("<span class='vh-chip hot'>Priority: fan-in</span>" if case["priority"] >= 2 else
        "<span class='vh-chip hot'>Priority: 3+ rules</span>" if case["priority"] == 1 else "")
st.markdown(
    f"<div class='vh-card'><span class='vh-alert-id'>Alert {html.escape(aid)}</span>&nbsp;&nbsp;{chips}{prio}"
    f"<div class='vh-meta'>{html.escape(meta.get('Alert date', ''))} · customer {html.escape(meta.get('Customer reference', ''))} · "
    f"{html.escape(meta.get('Number of transactions in alert', ''))} transactions · "
    f"EUR {html.escape(meta.get('Total amount in alert (EUR, approx.)', ''))}</div>"
    f"<div class='vh-rules'><b>Rules hit:</b>{rules_html}</div></div>",
    unsafe_allow_html=True)
st.markdown("**Workflow**" + steps_html(values, nxt), unsafe_allow_html=True)

main, side = st.columns([1.75, 1], gap="large")

# --- left: tabs ---------------------------------------------------------------------
with main:
    t_draft, t_facts, t_profile, t_tx = st.tabs(["📝 AI draft", "🧮 Computed facts", "👤 Customer profile", "💳 Transactions"])
    with t_draft:
        if values.get("draft"):
            m = values.get("draft_meta", {})
            st.caption(f"AI-generated draft · {values.get('model')} · prompt {wf.PROMPT_VERSION} · "
                       f"{m.get('seconds')} s · {m.get('input_tokens')} + {m.get('output_tokens')} tokens · review before use")
            with st.container(border=True):
                st.markdown(values["draft"])
        elif values.get("draft_error"):
            st.error(friendly_error(values["draft_error"]))
        elif values.get("manual"):
            st.info("Manual handling: no AI draft for this alert.")
        else:
            st.info("No draft yet. Click **Generate AI draft** on the right, or handle the alert manually.")
    with t_facts:
        st.caption("Calculated in Python from the profile and the transactions, not by the AI.")
        st.markdown("<div class='vh-card'>" + "<br>".join(highlight_fact(l) for l in case["computed_facts_text"].split("\n"))
                    + "</div>", unsafe_allow_html=True)
    with t_profile:
        st.markdown("<div class='vh-card'>" + kv_table(case["profile_text"]) + "</div>", unsafe_allow_html=True)
    with t_tx:
        tx = transactions_df(case["transactions_text"])
        if tx.empty:
            st.code(case["transactions_text"], language=None)
        else:
            st.dataframe(tx, hide_index=True, use_container_width=True)

# --- right: actions -------------------------------------------------------------------
with side:
    st.markdown("##### 1 · AI draft")
    if not values:
        if st.button("Generate AI draft", type="primary", disabled=not has_key, use_container_width=True):
            with st.spinner("Running the workflow: facts → AI draft → checks… (about 10 seconds)"):
                graph.invoke({"alert_id": aid, "case": case, "model": model}, cfg)
            st.rerun()
        st.caption("Starts the workflow. It pauses when the draft is ready, until you decide.")
    elif values.get("draft"):
        st.caption("Draft ready: read it in the **AI draft** tab.")
    else:
        st.caption("No AI draft for this review.")

    st.markdown("##### 2 · Automatic checks")
    if values.get("checks"):
        scores, failed = values["checks"], values.get("checks_failed", [])
        n_pass = len(ev.PASS_FAIL) - len(failed)
        st.markdown(f"<span class='vh-score'>{n_pass} of {len(ev.PASS_FAIL)} passed</span>", unsafe_allow_html=True)
        if failed:
            st.warning("Read the flagged points before you rely on the draft.", icon="⚠️")
        rows = []
        for k in ev.PASS_FAIL:
            ok = scores[k] == 1
            note = "" if ok else f"<span class='n'>{html.escape(str(scores[k + '__comment']))}</span>"
            rows.append(f"<div class='vh-check'>{'✅' if ok else '⚠️'} {CHECK_LABELS[k]}{note}</div>")
        st.markdown("<div class='vh-card'>" + "".join(rows) + "</div>", unsafe_allow_html=True)
        st.caption(f"Red flags marked Yes in the draft: {scores['red_flags_yes']} (not a risk score)")
    else:
        st.caption("Shown once a draft exists.")

# --- full width: the analyst decision -------------------------------------------------
st.divider()
st.markdown("#### 3 · Your decision")
st.caption("The file note goes into the alert file. Edit the AI's draft into your own words, then decide and sign.")
prev = decisions[decisions["alert_id"] == aid] if "alert_id" in decisions else pd.DataFrame()
if not prev.empty:
    last = prev.iloc[-1]
    st.info(f"Already handled: **{last.get('decision', '')}** by {last.get('analyst', '')} "
            f"on {last.get('decided_at', '')[:16]}. A new decision will be added to the log.")
if values.get("review_errors"):
    st.error("Not saved. Still needed: " + "; ".join(values["review_errors"]) + ".")

draft_text = values.get("draft", "")
default_note = ""
if draft_text and "### 5." in draft_text:
    default_note = draft_text.split("### 5.", 1)[1].split("\n", 1)[-1].strip()

with st.form(f"decision-{cfg['configurable']['thread_id']}"):
    note = st.text_area("File note", value=default_note, height=240)
    c1, c2, c3 = st.columns([1.6, 1, 1.2], gap="large")
    decision = c1.radio("Decision", wf.DECISION_OPTIONS, index=None)
    analyst = c2.text_input("Analyst name or initials")
    reviewed = c3.checkbox("I have checked the draft against the facts and transactions")
    submitted = c3.form_submit_button("Save decision", type="primary", use_container_width=True)

if submitted:
    try:
        if not values:  # no draft requested: start the graph in manual mode; it pauses at human_review
            graph.invoke({"alert_id": aid, "case": case, "model": model, "manual": True}, cfg)
        graph.invoke(Command(resume={"decision": decision, "analyst": analyst,
                                     "note": note, "reviewed": reviewed}), cfg)
        after = graph.get_state(cfg).values
        if after.get("logged_at"):
            new_thread(aid)
            st.session_state["flash"] = f"Decision saved for {aid} ({decision}). Logged in `mvp/decisions.csv`."
        st.rerun()
    except OSError as e:
        st.error(f"Could not write the decision log ({e}). Check that the mvp/ folder is writable.")
