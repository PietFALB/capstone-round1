# MVP: AML alert triage assistant

A working web app for a level-1 analyst at Veldhaven Bank (fictional). The analyst picks an alert, generates an AI draft of the investigation write-up, sees the automatic checks, edits the note, decides and saves. **The AI drafts; the analyst decides.** All data is synthetic.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env          # add OPENAI_API_KEY (LangSmith keys optional)
streamlit run mvp/app.py
```

The app opens in the browser at http://localhost:8501. It needs `data/processed/alert_cases.csv` (included in the repo; rebuild with `python data_prep/build_alert_cases.py`).

## What the analyst can do

1. **Pick an alert from the queue** (sidebar). The queue is sorted by priority: alerts where the fan-in rule fired (🔶) come first, then alerts where three or more rules fired (▫️). This uses the dashboard finding that fan-in finds 10× more laundering per alert than any other rule.
2. **See the facts:** alert, customer profile, the **computed facts** (calculated in Python, not by the AI) and the transactions.
3. **Generate an AI draft** (gpt-4o-mini, prompt v4, temperature 0): five fixed sections, every statement sourced, no verdict. Time and token use are shown under the draft.
4. **See the automatic checks**: the same 8 checks as the LangSmith evaluation (valid transaction IDs, agreement with the computed facts, no verdict words, structure). Failed checks are shown as warnings with the reason.
5. **Edit the file note** (pre-filled from the draft's section 5), **choose a decision** (Close / Escalate to MLRO / More information needed), enter initials, confirm that the draft was checked, and **save**.
6. Every decision is logged in `mvp/decisions.csv`: alert, decision, analyst, time, whether a draft was used, check score, prompt version, model, final note. Handled alerts leave the open queue (toggle "Show handled alerts" to see them).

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

The MVP reuses, rather than copies, the project's components: the alert cases and computed facts from `data_prep/build_alert_cases.py`, prompt v4 from `prompts/alert_triage_v4.md`, and the checks from `langsmith/run_eval.py`. A prompt or check improvement therefore reaches the POC, the evaluation and the MVP at the same time.

```
data/processed/alert_cases.csv ─┐
prompts/alert_triage_v4.md ─────┼─> mvp/app.py ──> OpenAI (gpt-4o-mini) ──> draft
langsmith/run_eval.py (checks) ─┘        │                                   │
                                          └──── 8 automatic checks <──────────┘
                                          └──── analyst decision ──> mvp/decisions.csv
```

## Tested

- Without an API key: app loads, warning shown, generate disabled, manual decision possible.
- With a saved draft (A0321502, prompt v3 draft): checks shown (4 of 8 pass, as in LangSmith), note pre-filled, decision saved and logged.
- Validation: an empty form is refused with the missing fields listed.
- Live with an API key: draft generated in about 10 s at about $0.0008 per alert (see `langsmith/README.md`).

## Limits vs production

| MVP | Production |
|---|---|
| CSV queue of 60 synthetic alerts | Read-only link to the bank's monitoring system |
| Decision log in a CSV file | Case management system with access control and audit trail |
| Analyst identified by typed initials | Bank login (SSO) and role-based access |
| Runs on a laptop | Bank-managed hosting, EU data residency, pseudonymisation before every AI call |
| Checks shown as warnings | Policy on failed checks (e.g. a draft failing the citation check cannot be used) |
| No second-line view | Sampling view for second-line quality checks |
