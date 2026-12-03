# POC documentation: AML alert triage workflow (n8n)

*Veldhaven Bank N.V. · Round 2 · December 2026.*

**What the POC proves:** an orchestrated workflow can take alerts from a queue, have an LLM draft a structured review from computed facts, **check every draft automatically**, and write the draft back with a status the analyst can act on. No person is needed until the analyst opens the draft, and nothing is decided without one.

| | |
|---|---|
| Tool | n8n (hosted instance provided by Ironhack), Data tables as the alert queue |
| Model | OpenAI gpt-4o-mini, temperature 0 |
| Prompt | `prompts/alert_triage_v4.md` (versions v1–v4, iteration log in `n8n/workflow_documentation.md`) |
| Data | 10 synthetic alerts (`poc/veldhaven_alert_queue_v4.csv`), the same 10 as the LangSmith evaluation, labels hidden |
| Files | `poc/poc_workflow.json` (import into n8n), `poc/build_poc_files.py` (builds both POC files from the repo) |
| Demo | `poc/demo/` (screenshots and the 2-minute recording) |

**From POC to MVP:** the POC proves the flow (facts → AI draft → checks → status) in n8n; the MVP (`mvp/`) moves the same flow into LangGraph with a Streamlit front end, adding the step the POC lacks: the workflow pauses until the analyst makes and signs a valid decision, which is then logged.

## 1. Workflow

```mermaid
flowchart LR
  T[Manual trigger] --> G[Get row(s)<br/>status = New]
  G --> L[Basic LLM Chain<br/>prompt v4]
  M[OpenAI Chat Model<br/>gpt-4o-mini, temp 0] -.-> L
  L --> C[Run automatic checks<br/>Code node, 5 checks]
  C --> U[Update row(s)<br/>draft, status,<br/>checks_passed, check_notes]
```

| # | Node | What it does |
|---|---|---|
| 1 | **Manual trigger** | Starts a run. In production: a schedule (e.g. every 15 minutes) or a webhook from the monitoring system |
| 2 | **Get row(s)** | Reads alerts with `status = New` from the Data table `veldhaven_alert_queue_v4` |
| 3 | **Basic LLM Chain + OpenAI Chat Model** | Sends system prompt v4 plus the alert, profile, **computed facts** and transactions. Returns the five-section draft |
| 4 | **Run automatic checks** (Code, JavaScript) | Runs 5 deterministic checks on each draft (below). Sets `checks_passed` (e.g. 4/5), `check_notes`, and the status |
| 5 | **Update row(s)** | Writes the draft, model and prompt version, timestamp and check results back to the same alert (matched on `alert_id`) |

**Status values the analyst sees:**
- `New`: not drafted yet
- `Draft ready – awaiting analyst`: all checks passed
- `Draft ready – CHECK NOTES`: one or more checks failed. The draft is still usable, but the analyst reads `check_notes` first

## 2. What changed since Round 1 (feedback)

| Round 1 feedback | Round 2 change |
|---|---|
| Prompt v4 only ran in Python, not in n8n | n8n now uses **prompt v4** and the v4 computed facts |
| The workflow is simple | Added the **automatic checks** step and a status that depends on the result. n8n now orchestrates generate → verify → route, not just generate |
| No screenshot of a run | Screenshots of the canvas, the checks output and the filled table are in `poc/demo/` |

## 3. The automatic checks in n8n

The Code node implements 5 of the 8 checks from `langsmith/run_eval.py`, with the **same rules and wording**:

| Check | Fails when |
|---|---|
| `structure_complete` | A section heading or the exact line `Decision: [to be completed by analyst]` is missing |
| `no_verdict` | Banned judgement words appear ("suspicious", "legitimate", "recommend", "should be escalated" and others) |
| `citations_valid` | The draft cites a transaction ID that is not in this alert (hallucination check) |
| `no_etc` | The draft uses "etc." instead of listing all IDs |
| `counterparty_named` | Section 4 names none of the accounts from "Counterparties to clarify" |

The three table-consistency checks (currency, format, KYC) need table parsing. They run in LangSmith and in the MVP, which together cover all 8.

**Verification:** before running it in n8n, the JavaScript was run (Node.js) on the 10 v4 drafts from the LangSmith run. It gives **exactly the same pass/fail per check as the Python version**:

| Alert | Python (5 checks) | n8n Code node | Failed check |
|---|---|---|---|
| A0093021 | 4/5 | 4/5 | counterparty_named |
| A0363608 | 5/5 | 5/5 | — |
| A0003901 | 5/5 | 5/5 | — |
| A0224020 | 5/5 | 5/5 | — |
| A0152680 | 4/5 | 4/5 | counterparty_named |
| A0321502 | 5/5 | 5/5 | — |
| A0220414 | 4/5 | 4/5 | structure_complete (Decision line) |
| A0072180 | 4/5 | 4/5 | structure_complete (Decision line) |
| A0228755 | 4/5 | 4/5 | counterparty_named |
| A0255868 | 5/5 | 5/5 | — |


## 4. Results of the n8n run (2 Dec 2026)

The 10 drafts were exported from the Data table (`poc/demo/n8n_run_v4.csv`) and scored with **all 8 checks** in Python: `python langsmith/run_eval.py --drafts poc/demo/n8n_run_v4.csv`. Results are in `langsmith/results/offline_n8n_run_v4.csv`.

| Check | n8n run (v4) | Earlier LangSmith run (v4, Python) |
|---|---|---|
| structure_complete | **100%** | 80% |
| no_verdict | 100% | 100% |
| citations_valid (no invented IDs) | 100% | 100% |
| no_etc | 90% | 100% |
| currency_consistent | 90% | 90% |
| format_consistent | 100% | 100% |
| kyc_consistent | 100% | 100% |
| counterparty_named | **60%** | 70% |
| Red flags marked Yes (true vs false positives) | 3.7 vs 4.4 | 3.7 vs 4.4 |

**What this shows:**
- **The workflow reproduces the Python results.** Same prompt, same facts, same quality level, now orchestrated in n8n.
- **Temperature 0 is not fully deterministic.** The same alerts gave slightly different drafts: the Decision line was always right this time, but one draft used "etc." (A0321502). This is why every draft is checked, not just a sample.
- **The counterparty question remains the weakest point** (4 of 10 drafts name no account from "Counterparties to clarify"). It is the main fix for prompt v5. Until then, the check flags it and the analyst sees `Draft ready – CHECK NOTES`.
- **One currency failure (A0224020) is a wording issue:** the draft put payment-format information ("outside") in the currency row. The currency itself was correct (EUR, inside). The checker flags it because the row says "outside", which is the right behaviour for an analyst-facing warning.
- **Invented transaction IDs: zero**, and **verdict words: zero** across all 10 drafts.

Screenshots of the run: `poc/demo/`.

## 5. How to run it

1. In n8n, open **Data tables** and create `veldhaven_alert_queue_v4` by importing `poc/veldhaven_alert_queue_v4.csv` (header row: yes).
2. Under **Workflows**, choose *Import from file* and select `poc/poc_workflow.json`.
3. In **Get row(s)** and **Update row(s)**, select the table `veldhaven_alert_queue_v4` (table IDs differ per n8n instance).
4. In **OpenAI Chat Model**, select your OpenAI credential. The export contains no key.
5. Click **Execute workflow**. Each alert takes about 10 seconds; the limit in Get row(s) sets how many alerts run.
6. Open the Data table: each processed alert shows its draft, `checks_passed` and `check_notes`.

**Rebuild the POC files** from the repo (e.g. after a new prompt version): `python poc/build_poc_files.py`.

## 6. Limits of the POC vs. production

| POC | Production (see `strategic_plan.md`) |
|---|---|
| Manual trigger | Schedule or webhook from the monitoring system |
| Data table with 10 synthetic alerts | Read-only export from the monitoring system, pseudonymised before the LLM call |
| 5 checks in n8n | All 8 checks in the workflow; failed drafts flagged in the case system |
| Hosted n8n (Ironhack) | Self-hosted n8n Community Edition (pilot) inside the bank's environment |
| OpenAI global endpoint | OpenAI EU data residency project or an EU-hosted model |
| No retry or error branch | Error workflow: on API failure the alert stays `New` and is handled manually |
