# Capstone: AI Consulting Pitch for Veldhaven Bank

**Client (fictional):** Veldhaven Bank N.V., a digital bank with about 180 employees, based in Amsterdam
**CEO:** Chleo, who says AI is "a black box" and doesn't trust it
**Use case in focus:** an AML alert triage assistant. The AI drafts the investigation summary and the analyst decides.
**Author:** Pieter Albrecht, Ironhack AI Consulting & Integration bootcamp

> Veldhaven Bank is an invented company. All data in this repo is public synthetic data or LLM-generated synthetic data. There is no real customer or personal data.

## The pitch in one paragraph

Like every Dutch bank, Veldhaven must monitor transactions under the Wwft. Rule-based monitoring produces a large number of alerts, and industry sources put the share of false positives at around 90–95%. Analysts spend most of their day writing up why an alert is *not* suspicious. DNB has fined institutions for closing alerts without enough rationale. The AI assistant gathers the context of each alert and drafts a structured, sourced rationale. The analyst reviews and edits it, and only the analyst decides whether to close or escalate. Every AI call is traced in LangSmith, so Chleo can see exactly what went in, what came out and what it cost.

## Repository structure

| Folder | Requirement | What's inside |
|---|---|---|
| `research/` | 1–3 | `sector_research.md`, `opportunities_risks.md`, `use_cases.md` |
| `data/` | 1 | Dataset description, processed CSVs for Tableau, synthetic customer profiles (raw Kaggle files are not committed, see `data/README.md`) |
| `data_prep/` | 1, 4 | `build_dashboard_data.py`: simulates rule-based monitoring on the IBM data and measures false positives |
| `dashboard/` | 4 | `dashboard.twbx` (Tableau), `dashboard_documentation.md` with the Tableau Public link |
| `n8n/` | 5 | `workflow.json`, `workflow_documentation.md` |
| `langsmith/` | 6 | Test set, setup notes, trace screenshots |
| `cost_estimation/` | 7 | `cost_analysis.md`, `timeline_estimate.md` |
| `feedback/` | 8 | `round1_decision.md` (KEEP / CHANGE after the review with the instructor) |

## How to view and run

- **Dashboard:** open `dashboard/dashboard.twbx` in Tableau Desktop / Tableau Public, or use the Tableau Public link in `dashboard/dashboard_documentation.md`.
- **n8n POC:** import `n8n/workflow.json` into n8n (cloud or self-hosted), add your OpenAI credential and run it. See `n8n/workflow_documentation.md`.
- **Python (data prep / LangSmith):**
  ```bash
  python -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  cp .env.example .env   # add your own keys
  ```
- **Data:** download instructions are in `data/README.md`. Then build the dashboard files:
  ```bash
  python data_prep/build_dashboard_data.py --input data/raw/HI-Small_Trans.csv
  # quick test on part of the file:
  python data_prep/build_dashboard_data.py --nrows 500000
  ```
  The output goes to `data/processed/`.

## Status

| Requirement | Status |
|---|---|
| 1. Sector research + data | Draft |
| 2. Opportunities & risks | Draft |
| 3. Use cases | Draft |
| 4. Tableau dashboard | To do |
| 5. n8n POC | To do |
| 6. LangSmith sample | To do |
| 7. Cost & timeline | To do |
| 8. Submission + decision | To do (deadline: Monday 30 Nov 2026, 18:00) |
