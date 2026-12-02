# Capstone: AI Consulting Pitch for Veldhaven Bank

**Client (fictional):** Veldhaven Bank N.V., a digital bank with about 180 employees, based in Amsterdam
**CEO:** Chleo, who says AI is "a black box" and doesn't trust it
**Use case in focus:** an AML alert triage assistant. The AI drafts the investigation write-up for each alert; the analyst decides.
**Author:** Pieter Albrecht, Ironhack AI Consulting & Integration bootcamp

> Veldhaven Bank is an invented company. All data in this repo is public synthetic data (IBM AML dataset) or generated synthetic data. There is no real customer or personal data.

**Dashboard (Tableau Public):** [Veldhaven Bank: AML alert review, where the analyst time goes](https://public.tableau.com/app/profile/pieter.albrecht/viz/VeldhavenAMLalertdashboard/VeldhavenBankAMLalertreviewwheretheanalysttimegoes)
**Short on time? Read in this order:** this README → `dashboard/` → `n8n/workflow_documentation.md` → `langsmith/README.md` → `cost_estimation/cost_analysis.md`

## The pitch in one paragraph

Like every Dutch bank, Veldhaven must monitor transactions under the Wwft (the Dutch anti-money-laundering law). Rule-based monitoring creates many alerts, and most are false alarms: on the IBM data, **99.4% of the alerts our rules produced were not laundering**. For Veldhaven that is an estimated **932 analyst hours, 6.7 FTE and €42k per month** spent writing up false alarms. Raising thresholds doesn't fix it: it cut alerts by 43% but the share of laundering caught fell from 60% to 38%. The answer is less time per alert, not fewer alerts. The AI assistant gathers the facts of each alert (calculated in Python), drafts a structured, sourced write-up, and leaves the decision to the analyst. Every draft is traced and checked automatically in LangSmith, so Chleo can see exactly what went in, what came out, what it cost and where it went wrong.

## Repository structure

| Folder | Requirement | What's inside |
|---|---|---|
| `research/` | 1–3 | `sector_research.md`, `opportunities_risks.md`, `use_cases.md` |
| `data/` | 1 | Dataset description (`data/README.md`), processed CSVs, synthetic customer profiles. Raw Kaggle file not committed (too large) |
| `data_prep/` | 1, 4, 5 | `build_dashboard_data.py` (monitoring rules + false-positive analysis), `build_tableau_file.py` (dashboard file), `build_alert_cases.py` (alert cases + computed facts for the AI) |
| `dashboard/` | 4 | `dashboard.twbx`, `tableau_dashboard_data.csv`, `dashboard_documentation.md`, screenshot |
| `prompts/` | 5, 6 | Prompt versions v1–v4, each with a "what changed and why" log |
| `n8n/` | 5 | `workflow.json`, `workflow_documentation.md` (incl. iteration log), alert queue CSV, saved drafts |
| `langsmith/` | 6 | `run_eval.py` (tracing + 8 automatic checks), `README.md`, results |
| `cost_estimation/` | 7 | `cost_analysis.md`, `timeline_estimate.md` |
| `feedback/` | 8 | `round1_decision.md` |

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # add your own OpenAI and LangSmith keys

# 1. Dashboard data (needs data/raw/HI-Small_Trans.csv, see data/README.md)
python data_prep/build_dashboard_data.py
python data_prep/build_tableau_file.py

# 2. Alert cases for the AI (uses data/processed + data/synthetic)
python data/synthetic/generate_customer_profiles.py
python data_prep/build_alert_cases.py

# 3. LangSmith evaluation
python langsmith/run_eval.py --prompt v4 --limit 10
```

n8n: import `n8n/workflow.json`, create a Data table from `n8n/veldhaven_alert_queue.csv`, add an OpenAI credential. See `n8n/workflow_documentation.md`.

## Status (Round 1)

| Requirement | Status |
|---|---|
| 1. Sector research + data | Done |
| 2. Opportunities & risks | Done |
| 3. Use cases | Done |
| 4. Tableau dashboard | Done (published on Tableau Public) |
| 5. n8n POC | Done: working workflow, 4 prompt iterations documented |
| 6. LangSmith sample | Done: tracing + automatic checks (results in `langsmith/results/`) |
| 7. Cost & timeline | Done |
| 8. Submission + decision | Submitted; decision file completed after the review |

## Glossary

| Term | Meaning |
|---|---|
| **AML** | Anti-money laundering: everything a bank does to detect and prevent money laundering |
| **AFC** | Anti-financial crime: the bank team that handles AML, sanctions and fraud |
| **Alert** | A signal from the transaction monitoring system that a transaction or pattern needs a human review |
| **False positive / true positive** | An alert that turns out to be nothing / an alert that is real laundering (here: labelled as laundering in the IBM data) |
| **Level-1 analyst** | First reviewer of an alert; closes it with a written rationale or escalates it |
| **Second line** | The independent compliance function that checks the first line's work (e.g. by sampling files) |
| **MLRO** | Money laundering reporting officer: the person responsible for reporting unusual transactions to the authorities |
| **Wwft** | Wet ter voorkoming van witwassen en financieren van terrorisme: the Dutch anti-money-laundering and counter-terrorist-financing law |
| **DNB** | De Nederlandsche Bank: the Dutch central bank and supervisor of banks' AML compliance |
| **FIU-Nederland** | The Dutch financial intelligence unit that receives reports of unusual transactions |
| **KYC / CDD** | Know your customer / customer due diligence: identifying the customer, understanding their business and expected activity |
| **UBO** | Ultimate beneficial owner: the person who ultimately owns or controls a company |
| **Periodic review** | Re-checking an existing customer's file at set intervals (more often for high-risk customers) |
| **Fan-in / fan-out** | Money arriving from many accounts / sent to many accounts in a short time; classic laundering patterns |
| **Pass-through** | Money that comes in and quickly goes out again |
| **Tipping-off** | Telling a customer (directly or indirectly) that they are being investigated or reported; prohibited under the Wwft |
| **Sanctions screening** | Checking customers and payments against sanctions lists (Sanctiewet 1977); a separate process from transaction monitoring |
| **AMLR / AMLA** | The EU Anti-Money Laundering Regulation (applies from 10 July 2027) / the new EU Anti-Money Laundering Authority |
| **TMNL** | Transaction Monitoring Netherlands: the Dutch banks' joint monitoring utility, being wound down |
| **EU AI Act** | The EU regulation on artificial intelligence; classifies AI systems by risk. Annex III lists high-risk uses (e.g. credit scoring) |
| **AI literacy (AI Act art. 4)** | Obligation for organisations to make sure staff using AI understand it sufficiently |
| **GDPR / DPIA / DPA** | EU data protection law / data protection impact assessment / data processing agreement with a supplier |
| **Pseudonymisation** | Replacing names and account numbers with codes before data is sent to the AI |
| **Hallucination** | An AI stating something that is not in its input, e.g. an invented transaction |
| **Computed facts** | In this project: numbers and checks calculated in Python and given to the AI, so the AI doesn't calculate |
| **Zero-shot prompt** | A prompt with instructions but no worked examples |
| **Trace (LangSmith)** | A record of one AI call: input, output, time, tokens and cost |
