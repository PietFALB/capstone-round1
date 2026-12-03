# Capstone: AI Consulting Pitch for Veldhaven Bank

**Client (fictional):** Veldhaven Bank N.V., a digital bank with about 180 employees, based in Amsterdam
**CEO:** Chleo, who says AI is "a black box" and doesn't trust it
**Use case in focus:** an AML alert triage assistant. The AI drafts the investigation write-up for each alert; the analyst decides.
**Author:** Pieter Albrecht, Ironhack AI Consulting & Integration bootcamp

> Veldhaven Bank is an invented company. All data in this repo is public synthetic data (IBM AML dataset) or generated synthetic data. There is no real customer or personal data.

**Dashboard (Tableau Public):** [Veldhaven Bank: AML alert review, where the analyst time goes](https://public.tableau.com/app/profile/pieter.albrecht/viz/VeldhavenAMLalertdashboard/VeldhavenBankAMLalertreviewwheretheanalysttimegoes)
**MVP demo video (2 min):** [https://youtu.be/uSnB4lCt83E](https://youtu.be/uSnB4lCt83E)

**Try the MVP live:** [https://capstone-round1-aoyypzoc6dz94aqvtvk5bu.streamlit.app](https://capstone-round1-aoyypzoc6dz94aqvtvk5bu.streamlit.app) (synthetic data; decisions reset when the app restarts)
**Short on time? Read in this order (Round 2):** this README → `presentation.pdf` → `use_case_definition.md` → `mvp/mvp_documentation.md` → `poc/poc_documentation.md` → `roi_risk_assessment.md` → `compliance/` → `strategic_plan.md`

## The pitch in one paragraph

Like every Dutch bank, Veldhaven must monitor transactions under the Wwft (the Dutch anti-money-laundering law). Rule-based monitoring creates many alerts, and most are false alarms: on the IBM data, **99.4% of the alerts our rules produced were not laundering**. For Veldhaven that is an estimated **932 analyst hours, 6.7 FTE and €42k per month** spent writing up false alarms. Raising thresholds doesn't fix it: it cut alerts by 43% but the share of laundering caught fell from 60% to 38%. The answer is less time per alert, not fewer alerts. The AI assistant gathers the facts of each alert (calculated in Python), drafts a structured, sourced write-up, and leaves the decision to the analyst. Every draft is traced and checked automatically (8 deterministic checks), so Chleo can see exactly what went in, what came out, what it cost and where it went wrong. In Round 2 this runs end to end: the n8n POC drafts and checks the alert queue, and the MVP, a LangGraph workflow with a Streamlit front end, pauses at every alert until the analyst has reviewed, decided and signed. The business case: €23.1k to build, break-even in month 8, ROI 83% after 12 months and 235% after 36. Under the EU AI Act the assistant is not high-risk.

## Repository structure

| Folder | Requirement | What's inside |
|---|---|---|
| `research/` | 1–3 | `sector_research.md`, `opportunities_risks.md`, `use_cases.md` |
| `data/` | 1 | Dataset description (`data/README.md`), processed CSVs, synthetic customer profiles. Raw Kaggle file not committed (too large) |
| `data_prep/` | 1, 4, 5 | `build_dashboard_data.py` (monitoring rules + false-positive analysis), `build_tableau_file.py` (dashboard file), `build_alert_cases.py` (alert cases + computed facts for the AI), `build_tableau_ai_file.py` (AI test results for the dashboard) |
| `dashboard/` | 4 | `dashboard.twbx`, `tableau_dashboard_data.csv`, `tableau_ai_results.csv`, `dashboard_documentation.md`, screenshot |
| `prompts/` | 5, 6 | Prompt versions v1–v4, each with a "what changed and why" log |
| `n8n/` | 5 | `workflow.json`, `workflow_documentation.md` (incl. iteration log), alert queue CSV, saved drafts |
| `langsmith/` | 6 | `run_eval.py` (tracing + 8 automatic checks), `README.md`, results |
| `cost_estimation/` | 7 | `cost_analysis.md`, `timeline_estimate.md`, `roi_model.py` (12/36-month ROI, reproducible) |
| `feedback/` | 8 | `round1_decision.md` (self-assessment, instructor feedback, KEEP decision) |
| **Round 2** | | |
| `use_case_definition.md` | R2 | Business problem, solution, stakeholders, success criteria, out of scope |
| `poc/` | R2 | n8n workflow on prompt v4 with automatic checks (`poc_workflow.json`), `poc_documentation.md` with run results, `demo/` (screenshots, exported run, demo script) |
| `mvp/` | R2 | LangGraph workflow (`graph.py`: facts → draft → checks → analyst decides → log), Streamlit front end (`app.py`), `mvp_documentation.md`, `.streamlit/config.toml` (theme) |
| `roi_risk_assessment.md` | R2 | Assumptions, ROI at 12 and 36 months, break-even, risk matrix (12 risks, scored 1–5) |
| `compliance/` | R2 | `eu_ai_act_compliance.md` (classification, requirements, self-assessment, technical documentation outline), `gdpr_documentation.md` (data flow, processing register, DPIA, rights, transfers) |
| `strategic_plan.md` | R2 | Phases and gates, KPIs per phase, communication plan, go-to-market, commercialisation model |
| `presentation.pdf` | R2 | Final presentation (10 min + 2 min demo), with speaker notes |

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

# 4. MVP: LangGraph workflow + Streamlit app (needs OPENAI_API_KEY in .env for live drafts; works without it for manual review)
streamlit run mvp/app.py

# 5. POC files for n8n, and scoring an exported n8n run with all 8 checks
python poc/build_poc_files.py
python langsmith/run_eval.py --drafts poc/demo/n8n_run_v4.csv

# 6. ROI model
python cost_estimation/roi_model.py
```

n8n (Round 2 POC): create a Data table from `poc/veldhaven_alert_queue_v4.csv`, import `poc/poc_workflow.json`, select the table in both Data table nodes and add an OpenAI credential. See `poc/poc_documentation.md`. The Round 1 workflow (`n8n/`) is kept as evidence of the v1–v3 iterations.

## Status

**Round 1** (submitted 30 Nov 2026; feedback 84/100, decision file and fixes completed 2 Dec):

| Requirement | Status |
|---|---|
| 1. Sector research + data | Done |
| 2. Opportunities & risks | Done |
| 3. Use cases | Done |
| 4. Tableau dashboard | Done, published; feedback fixes applied (labels, headers, threshold chart) |
| 5. n8n POC | Done: 4 prompt iterations documented; Round 2 version runs prompt v4 + checks |
| 6. LangSmith sample | Done: tracing + 8 automatic checks (results in `langsmith/results/`) |
| 7. Cost & timeline | Done |
| 8. Submission + decision | Done: `feedback/round1_decision.md` (KEEP) |

**Round 2:**

| Deliverable | Status |
|---|---|
| Use case definition | Done: `use_case_definition.md` |
| POC (export, documentation, demo) | Done: `poc/`; n8n run of 10 alerts scored with all 8 checks |
| MVP + documentation + demo | Done: LangGraph workflow `mvp/graph.py` + Streamlit `mvp/app.py`, `mvp/mvp_documentation.md`, [demo video](https://youtu.be/uSnB4lCt83E), [live app](https://capstone-round1-aoyypzoc6dz94aqvtvk5bu.streamlit.app) |
| ROI & risk assessment | Done: `roi_risk_assessment.md` |
| EU AI Act compliance | Done: `compliance/eu_ai_act_compliance.md` (not high-risk; self-assessment confirmed with instructor) |
| GDPR documentation | Done: `compliance/gdpr_documentation.md` |
| Strategic plan | Done: `strategic_plan.md` |
| Presentation | Done: `presentation.pdf` |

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
| **n8n** | A workflow automation tool; here it fetches alerts, calls the AI, runs the checks and writes the result back |
| **LangSmith** | A platform for tracing and evaluating AI calls (by LangChain); we use its EU endpoint |
| **Streamlit** | A Python library for building small web apps; the MVP's front end |
| **LangGraph** | A Python library for building AI workflows as graphs of steps; the MVP's workflow, including the pause for the human decision (an "interrupt") |
| **Deterministic check** | A check written in plain code: the same draft always gets the same result, no AI judging the AI |
| **Annex III / Art. 6(3)** | The AI Act's list of high-risk uses / the exception for narrow, preparatory tasks (not available when a system profiles people) |
| **Digital Omnibus on AI** | The 2026 amendment to the AI Act (Reg. (EU) 2026/1744) that moved high-risk deadlines to Dec 2027 |
| **DORA** | EU Digital Operational Resilience Act: banks must register and manage ICT third-party providers such as OpenAI |
| **Data residency / SCCs** | Processing data in a chosen region (here the EU) / standard contractual clauses for transfers outside the EU |
| **ROI / break-even** | (Net benefit ÷ total cost) × 100 / the month in which cumulative value exceeds cumulative cost |
| **Shadow pilot / gate** | A trial where analysts use the tool while still doing the work themselves / a go/no-go decision point with measurable criteria |
