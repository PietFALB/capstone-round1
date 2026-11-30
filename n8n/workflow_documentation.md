# n8n POC: AML alert triage assistant

**Use case:** use case 1 from `research/use_cases.md`. The AI drafts the write-up for a transaction monitoring alert; the analyst decides.
**Instance:** Ironhack-hosted n8n (`ac-ft-26-10-05.n8n.irn.hk`)
**Workflow export:** `workflow.json`

## What it does, in one sentence

When the analyst clicks *Execute*, the workflow takes the next three new alerts from the queue, has GPT-4o-mini draft a structured, sourced write-up for each, writes the draft back to the queue and marks the alert "Draft ready – awaiting analyst". The `analyst_decision` column is left empty on purpose: **only a human decides**.

## Workflow (4 nodes + model)

```
[Manual trigger] → [Data table: Get row(s)] → [Basic LLM Chain + OpenAI Chat Model] → [Data table: Update row(s)]
                    status = "New", limit 3     system prompt + alert case              same alert_id: status, ai_draft,
                                                                                         ai_model, drafted_at
```

| # | Node | Settings | Why |
|---|---|---|---|
| 1 | Manual Trigger | n/a | Demo control; in production this would be a schedule or a webhook from the monitoring system |
| 2 | Data table → Get row(s) | table `veldhaven_alert_queue_v2` (v4 data: `veldhaven_alert_queue.csv`), `status = New`, limit 3 | The Data table acts as the analyst's work queue; limit keeps demo runs fast and cheap |
| 3 | Basic LLM Chain | System message: `prompts/alert_triage_v4.md`; user message: ALERT, CUSTOMER PROFILE, COMPUTED FACTS, TRANSACTIONS | One prompt, versioned in the repo, shared with the LangSmith test |
| 3a | OpenAI Chat Model | `gpt-4o-mini`, temperature 0 | Cheap and fast; temperature 0 keeps the draft close to the input |
| 4 | Data table → Update row(s) | condition `alert_id = {{ $('Get row(s)').item.json.alert_id }}`; updates `status`, `ai_draft`, `ai_model`, `drafted_at` only | Writes each draft to its own alert; `ai_model` records which prompt version wrote it |

## Input data

`n8n/veldhaven_alert_queue.csv` (60 alerts), built by `data_prep/build_alert_cases.py` from the IBM AML synthetic transactions and the synthetic customer profiles. Each row contains four text blocks:

- **ALERT:** rules triggered, date, number of transactions, total
- **CUSTOMER PROFILE:** segment, business activity, risk rating, expected activity, KYC notes (KYC = "know your customer", the bank's customer file)
- **COMPUTED FACTS:** all numbers and profile checks, **calculated in Python**, not by the AI
- **TRANSACTIONS:** the transactions in the alert, with IDs

The ground-truth label (laundering or not) is **not** in this file; it is kept separately in `langsmith/ground_truth.csv` for evaluation only.

## Iteration log: what we tested, what went wrong, what we changed

| Version | Tested on | What went wrong | Change |
|---|---|---|---|
| **v1** | A0321502 (a real laundering case) | Compared one day's total with the *monthly* expected volume; invented "round amounts" (€2,553.66, €26.02); claims without transaction IDs; leaned towards a verdict ("aligns with the profile"); **missed** several payments to the same counterparty within minutes using different payment methods | **v2:** numbers calculated in Python ("computed facts"); the AI may not calculate; every claim needs a source; judgement words banned; new checklist items |
| **v2** | A0034100, A0301292 | A0034100 correct. A0301292: said USD was "outside the expected profile of EUR", while the profile expects USD, and put this in the draft file note | **v3:** rule that profile checks may only come from the computed facts; fixed questions on payment purpose and counterparty |
| **v3** | A0321502, A0301292 | A0321502 much better (2.2x, 9 counterparties, payment groups spotted). Still: USD error on A0301292 (now even citing "[Computed facts]"); KYC issue missed; counterparty question copied the instruction; "etc." in citations | **v4:** computed facts rewritten as plain statements ("all currencies used (USD) are INSIDE the expected profile"), explicit KYC check and "counterparties to clarify" lines; prompt points to them |
| **v4** | 10 alerts in LangSmith (same prompt and data as n8n), incl. A0321502 | A0321502: all 8 automatic checks pass; currency and KYC errors gone (citations, verdict, KYC, format checks 100% on 10 alerts). Remaining: 3/10 drafts copied the counterparty instruction instead of naming accounts; 2/10 put the Decision line inline | **v5 (planned):** let Python write the counterparty question with the accounts filled in; details in `langsmith/README.md` |

**Main lesson:** prompt rules alone did not stop the model from misreading a negative fact ("outside expected profile: none"). What worked was (1) letting Python do every calculation and comparison, (2) presenting facts in plain positive wording, and (3) **checking every draft automatically** (see `langsmith/README.md`). Model drafts, Python verifies, human decides.

Evidence: the v2/v3 drafts are saved in `n8n/runs/drafts_v2_v3_manual_copy.csv`; the automatic checks on them are in `langsmith/results/offline_drafts_v2_v3_manual_copy.csv`.

## Why this fits Veldhaven

- No new systems: the workflow sits next to the existing monitoring tool and only *drafts*.
- Human in the loop by design: no automatic closing, escalating or reporting.
- Every draft is traceable: which prompt version, which model, when (columns `ai_model`, `drafted_at`), and in LangSmith every input and output.

## What this POC does not prove (limits vs production)

| POC | Production would need |
|---|---|
| Synthetic data, 60 alerts | Real alerts via the bank's monitoring system, pseudonymised before the AI call (risk R4) |
| Manual trigger | Event-driven trigger, queueing, retries |
| OpenAI API (US provider) | Data processing agreement, EU data residency, DPIA (data protection impact assessment); possibly an EU-hosted model |
| Bootcamp-hosted n8n, shared credential store | Bank-managed, access-controlled environment with audit logging |
| Automatic checks run afterwards in LangSmith | Checks built into the workflow, so a draft that fails a check is flagged before the analyst sees it |
| Known error on currency wording (v1–v3) | Pilot measurement of error rates with real analysts (see success criteria in Round 2) |
| No error handling | Friendly handling of missing API key, provider down, empty queue |
