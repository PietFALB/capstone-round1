# MVP: AML alert triage assistant

A working MVP for a level-1 analyst at Veldhaven Bank (fictional): a **LangGraph workflow** (`mvp/graph.py`) with a **Streamlit front end** (`mvp/app.py`). The analyst picks an alert; the workflow gathers the computed facts, has the AI draft the investigation write-up, runs the automatic checks and then **pauses until the analyst decides**. The analyst edits the note, decides and saves; the workflow validates the decision and logs it. **The AI drafts; the analyst decides.** All data is synthetic.

**From POC to MVP:** the n8n POC (`poc/`) proved the flow works (facts → AI draft → checks → status). For the MVP the same flow moved into LangGraph, so the human decision is built into the process itself (an interrupt the workflow cannot pass without a valid decision), and every step can be tested in code and traced in LangSmith.

## The workflow (LangGraph)

```mermaid
flowchart LR
  S([start]) --> F[gather_facts<br/>computed facts]
  F --> D[draft<br/>gpt-4o-mini, prompt v4]
  D -->|draft written| C[check<br/>8 deterministic checks]
  D -->|manual or AI error| H
  C --> H{{human_review<br/>⏸ waits for analyst}}
  H -->|invalid decision| H
  H -->|valid decision| L[log_decision<br/>mvp/decisions.csv]
  L --> E([end])
```

| Node | What it does |
|---|---|
| `gather_facts` | Loads the alert case with its computed facts (`data/processed/alert_cases.csv`, built in Python, not by the AI) |
| `draft` | One call to gpt-4o-mini with prompt v4. Skipped for manual handling; on an API error the workflow goes straight to the analyst, who can handle the alert manually |
| `check` | The 8 checks from `langsmith/run_eval.py`; sets the status "Draft ready – awaiting analyst" or "Draft ready – CHECK NOTES" |
| `human_review` | **LangGraph `interrupt`**: the workflow stops and waits. The Streamlit form resumes it with the analyst's decision. An incomplete decision (no decision, no initials, no real note, placeholder still in the note, draft not confirmed as reviewed) is refused and the workflow waits again |
| `log_decision` | Appends the decision to `mvp/decisions.csv` with model, prompt version and check score: the audit trail |

The workflow keeps its state per review in a checkpointer (one thread per alert review). With `LANGSMITH_API_KEY` set, LangSmith shows every run step by step as a graph.

**Terminal demo** (no browser): `python mvp/graph.py --alert A0321502` runs one alert and asks for the decision in the terminal; `--manual` skips the AI; `--mermaid` prints the graph.

**Demo video (2 min):** [https://youtu.be/uSnB4lCt83E](https://youtu.be/uSnB4lCt83E): alert A0133408 (fan-in), live draft with 8/8 checks passed, an incomplete save refused, decision logged.

**Live app:** [https://capstone-round1-aoyypzoc6dz94aqvtvk5bu.streamlit.app](https://capstone-round1-aoyypzoc6dz94aqvtvk5bu.streamlit.app), hosted on Streamlit Community Cloud from this repo (`mvp/app.py`). The OpenAI key sits in Streamlit secrets with a separate, budget-capped key; decisions saved there reset when the app restarts.

## Run it

```bash
pip install -r requirements.txt   # includes langgraph and streamlit
cp .env.example .env              # add OPENAI_API_KEY (LangSmith keys optional)
streamlit run mvp/app.py
```

The app opens in the browser at http://localhost:8501. It needs `data/processed/alert_cases.csv` (included in the repo; rebuild with `python data_prep/build_alert_cases.py`).

## What the analyst can do

1. **Pick an alert from the queue** (sidebar). The queue is sorted by priority: alerts where the fan-in rule fired (🔶) come first, then alerts where three or more rules fired (▫️). This uses the dashboard finding that fan-in finds 10× more laundering per alert than any other rule.
2. **See the facts:** alert, customer profile, the **computed facts** (calculated in Python, not by the AI) and the transactions.
3. **Generate an AI draft** (gpt-4o-mini, prompt v4, temperature 0): this starts the workflow, which runs facts → draft → checks and pauses for the analyst. A progress line shows where it is (✓ Facts → ✓ AI draft → ✓ Checks → ⏸ Analyst decides → ○ Logged). Five fixed sections, every statement sourced, no verdict. Time and token use are shown under the draft.
4. **See the automatic checks**: the same 8 checks as the LangSmith evaluation (valid transaction IDs, agreement with the computed facts, no verdict words, structure). Failed checks are shown as warnings with the reason.
5. **Edit the file note** (pre-filled from the draft's section 5), **choose a decision** (Close / Escalate to MLRO / More information needed), enter initials, confirm that the draft was checked, and **save**.
6. Every decision is logged in `mvp/decisions.csv`: alert, decision, analyst, time, whether a draft was used, check score, prompt version, model, final note. Handled alerts leave the open queue (toggle "Show handled alerts" to see them).

## UX choices

The instructor suggested improving the UX, for example with Lovable. A Lovable prototype was prepared (`mvp/lovable/`: prompt and demo data) but not built: it would have been a second, non-working screen beside the real MVP. Instead the UX of the working MVP itself was improved, so the demo and the product are the same thing:
- Theme in the presentation's colours (`.streamlit/config.toml`) and a header showing model, prompt version and "synthetic data".
- An alert card with rule chips and a priority badge (fan-in, 3+ rules).
- The LangGraph workflow as step badges: done ✓, waiting ⏸ (orange), skipped.
- Tabs: AI draft · Computed facts (INSIDE/OUTSIDE highlighted) · Customer profile · Transactions (sortable table).
- A fixed action column: 1 · AI draft, 2 · Automatic checks ("6 of 8 passed", reasons under each failure).
- 3 · Your decision across the full width, so the file note, the analyst's own words, gets the most space.

## Error handling

| Situation | What the app does |
|---|---|
| No `OPENAI_API_KEY` | Warning in the sidebar; the "Generate" button is disabled; alerts can still be reviewed and decided manually |
| Key rejected, quota or rate limit, timeout, no connection, unknown model | A plain-language message explaining what to check; the alert can still be handled manually |
| Empty AI response | Treated as an error, nothing shown as a draft |
| Alert queue file missing or unreadable | Clear message with the command that rebuilds it; app stops safely |
| Empty queue / all alerts handled | Message instead of an empty screen |
| Incomplete decision | Not saved; the app lists what is missing (decision, initials, a real note, the placeholder "[to be completed by analyst]" still in the note, confirmation that the draft was checked) |
| Decision log not writable | Error message instead of a crash |
| LangSmith not configured | The app works without it; with `LANGSMITH_API_KEY` set, every call is traced |

## How it fits the rest of the project

The MVP reuses, rather than copies, the project's components: the alert cases and computed facts from `data_prep/build_alert_cases.py`, prompt v4 from `prompts/alert_triage_v4.md`, and the checks from `langsmith/run_eval.py`. A prompt or check improvement therefore reaches the evaluation and the MVP at the same time.

```
data/processed/alert_cases.csv ─┐
prompts/alert_triage_v4.md ─────┼─> mvp/graph.py (LangGraph) <──> mvp/app.py (Streamlit)
langsmith/run_eval.py (checks) ─┘     facts → draft → checks → ⏸ analyst → log
                                              │                            │
                                     OpenAI gpt-4o-mini            mvp/decisions.csv
```

## Tested (3 Dec 2026)

**Workflow (`mvp/graph.py`), with a saved v4 draft in place of the live call:**
- Normal path: pauses at `human_review` with status and failed checks; an incomplete decision is refused (4 reasons listed) and the workflow waits again; a valid decision is logged (row in the decision log, checks 8/8).
- Manual path (`manual=True`): skips draft and checks, pauses for the analyst, logs the decision with "ai_draft_used = no".
- AI error path (simulated timeout): goes straight to the analyst with the error recorded; the alert can still be handled manually.

**App (Streamlit AppTest, same saved draft):** loads without errors; "Generate AI draft" runs the workflow (progress line ✓ ✓ ✓ ⏸); an empty save is refused with the missing items; a complete decision is saved and logged, and the alert leaves the open queue.

**Live with an API key:** draft generated in about 10 s at about $0.0008 per alert (see `langsmith/README.md`).

Test hook: `VELDHAVEN_DRAFT_STUB=<file>` makes the draft step return that file's text instead of calling OpenAI (tests only).

## Limits vs production

| MVP | Production |
|---|---|
| CSV queue of 60 synthetic alerts | Read-only link to the bank's monitoring system |
| Analyst starts the workflow per alert | n8n (the POC tool, self-hosted Community Edition in the pilot) as integration layer: fetches new alerts on a schedule, pre-runs the LangGraph workflow so drafts are ready when the analyst opens an alert, and passes decisions on to case management |
| Decision log in a CSV file | Case management system with access control and audit trail |
| Analyst identified by typed initials | Bank login (SSO) and role-based access |
| Runs on a laptop | Bank-managed hosting, EU data residency, pseudonymisation before every AI call |
| Checks shown as warnings | Policy on failed checks (e.g. a draft failing the citation check cannot be used) |
| No second-line view | Sampling view for second-line quality checks |
