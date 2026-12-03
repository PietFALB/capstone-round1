# Use case definition: AML alert triage assistant for Veldhaven Bank

> Veldhaven Bank is a fictional company. All data used is synthetic (IBM AML dataset, generated customer profiles). Compliance terms are explained in the glossary in `README.md`.

## 1. Business problem

Veldhaven's analysts spend most of their alert time writing up false alarms, and the regulator punishes weak write-ups.

- Rule-based transaction monitoring produces many alerts, and almost all are false positives. On 5.08M synthetic transactions, our four rules produced 363,685 alerts, of which **99.4% were not laundering** (`dashboard/`).
- Every alert, including a false one, needs a written rationale before it can be closed. DNB has fined institutions for closing alerts without adequate rationale (CCV 2026) and for weak follow-up of alerts (bunq 2025) (`research/sector_research.md` §2.2).
- Raising thresholds is not the answer: in our experiment it cut alerts by 43%, but the share of laundering caught fell from 60% to 38%.
- For Veldhaven this means an estimated **932 analyst hours, 6.7 FTE and €41,941 per month** spent on false alarms (*estimate*: 1,500 alerts/month × 37.5 min × €45/h).

**The problem to solve:** cut the time per alert while making every write-up more consistent and auditable, without reducing detection and without letting a machine decide.

## 2. Company profile

| | |
|---|---|
| Company | Veldhaven Bank N.V. (fictional), licensed digital bank, Amsterdam |
| Industry | Banking: retail customers and SMEs |
| Size | About 180 employees (medium, 50–250) |
| Regulation | Wwft (Dutch anti-money-laundering law), supervised by DNB; EU AMLR applies from 10 July 2027 |
| Compliance team | About 15 FTE in anti-financial crime, incl. 6–8 level-1 alert analysts (*estimate*) |
| Current state | Rule-based transaction monitoring; about 1,500 alerts/month (*estimate*); analysts gather context by hand and write each rationale from scratch; no AI in use; CEO (Chleo) sees AI as "a black box" |

## 3. Proposed AI solution

**An AI drafting assistant for level-1 alert review.** For each alert it prepares a structured, sourced draft; the analyst reviews, edits and decides.

How it works (see the diagram in the study guide and `poc/poc_documentation.md`):

1. **Python computes the facts**: alert-day total vs. expected activity, currencies and payment formats inside or outside the customer's profile, payments to the same counterparty within an hour, round amounts, KYC issues, counterparties to clarify.
2. **An LLM (gpt-4o-mini) drafts the write-up** in five fixed sections: summary, activity vs. profile, red-flag checklist, questions for the analyst, draft file note. Every statement cites a transaction ID or the computed facts.
3. **Automatic checks verify every draft**: valid transaction IDs, agreement with the computed facts, no verdict words, complete structure (`langsmith/run_eval.py`).
4. **The analyst decides**: close or escalate. The AI never recommends a decision.

**System type:** generative AI used as **decision support** (drafting and summarisation), with deterministic pre-processing and post-checks; human in the loop by design. It is not a classifier that scores customers, and it takes no automated decisions.

## 4. Stakeholders and interests

| Stakeholder | Role | Interest | What they need from us |
|---|---|---|---|
| Chleo, CEO | Sponsor | Cost control, no regulatory surprises; distrusts AI as a black box | Transparent audit trail; clear business case |
| Head of AFC | Business owner | Clear the backlog, keep the team stable | Measured time saved per alert |
| MLRO | Legally responsible for reporting | Decisions stay human; quality of rationales | No verdicts from the AI; second-line sampling |
| Level-1 analysts | Users | Less repetitive writing, more real investigation | Drafts they can trust and edit quickly |
| Second line / compliance monitoring | Oversight | Consistent, checkable files | Fixed structure; access to traces |
| Data protection officer | GDPR | Lawful processing of personal and criminal-offence data | DPIA, pseudonymisation, EU data residency |
| IT / security | Operations | Safe integration, vendor control | Read-only access, outsourcing and DORA register entry |
| Internal audit | Assurance | Evidence the process works | Logs, test results, change history |
| DNB (external) | Supervisor | Effective, explainable monitoring | Documented governance; human accountability |
| Customers (external) | Data subjects | Fair treatment, privacy | No protected attributes in the input; no customer-facing output |

## 5. Success criteria

Measured in the pilot (`strategic_plan.md`), against the current process:

| # | Criterion | Target | How measured |
|---|---|---|---|
| 1 | Average level-1 handling time per alert | **−25%** (go/no-go gate: at least −15%) | Time logged per alert, with vs. without draft |
| 2 | Invented facts reaching a final alert file | **0** | Second-line sample of 10% of files |
| 3 | Drafts passing all automatic checks | **≥ 95%** | `run_eval.py` checks on every draft |
| 4 | Detection quality | No drop in escalation rate or in second-line findings | Compared with the 3 months before the pilot |
| 5 | Analyst satisfaction | ≥ 4 out of 5 | Survey after 4 and 8 weeks |
| 6 | AI cost per alert | < €0.01 | LangSmith cost per trace (measured now: $0.0008) |

## 6. Out of scope

- **Deciding, recommending or scoring:** the AI does not close, escalate or rate alerts or customers.
- **Reporting to FIU-Nederland:** stays fully human (MLRO).
- **Customer-facing output:** none (tipping-off risk).
- **Credit scoring or creditworthiness decisions:** high-risk under the EU AI Act; not touched.
- **Sanctions screening:** a separate process under the Sanctiewet; a candidate for later (`research/sector_research.md` §2.5).
- **Changing the monitoring rules themselves:** the rule analysis (e.g. fan-in finds 10× more laundering per alert) is offered as advice for queue prioritisation, not built into the AI.
- **Use of real customer data in this project:** all data is synthetic.

## 7. How this evolved from Round 1

| Round 1 | Round 2 |
|---|---|
| Use case chosen: AML alert triage assistant (`research/use_cases.md`) | **Kept** (decision KEEP, `feedback/round1_decision.md`; Round 1 scored 84/100; feedback points fixed) |
| Industry figure: 90–95% false positives | Own measurement: 99.4%, plus the threshold experiment showing why fewer alerts is not the answer |
| Prompt v1: the AI read raw transactions and reasoned itself | Prompt v4: Python computes all facts; the AI only describes; automatic checks verify. Errors found in v1–v3 are documented in `n8n/workflow_documentation.md` |
| POC in n8n with one prompt | POC on prompt v4 + LangSmith monitoring with 8 checks + a working MVP for analysts (`mvp/`) |
| — | New insight from the dashboard: fan-in alerts and alerts where all four rules fire are far more often real; offered as a prioritisation idea alongside the assistant |
