# EU AI Act compliance: AML alert triage assistant

*Veldhaven Bank N.V. · Round 2 · status 2 December 2026 · prepared by Pieter Albrecht (AI consultant, compliance background).*
*This is a consultant's assessment for a fictional client. Before go-live it needs review by Veldhaven's legal department and DPO.*

**Bottom line:** the assistant is **not a high-risk AI system** under the AI Act. It is not listed in Annex III and it is not a safety component of a regulated product. It is a **limited-obligation system**: AI literacy (Art. 4) and AI-content labelling (Art. 50) apply. Veldhaven also voluntarily applies the main high-risk controls: risk management, logging, human oversight and accuracy testing. DNB (De Nederlandsche Bank, the Dutch central bank and supervisor) will expect these for any AI in a Wwft process. The Wwft is the Dutch anti-money-laundering act. A self-assessment plus technical documentation is enough; there is no notified body or EU database registration. The instructor confirmed this approach on 2 Dec 2026.

---

## 1. The system in one paragraph

Transaction monitoring rules (R1–R4) raise alerts. For each alert, **Python computes the facts**: activity vs. the expected profile, currencies and payment formats inside or outside the profile, the KYC status, and the counterparties to clarify. **gpt-4o-mini drafts** a five-section write-up from those facts with prompt v4. **Eight deterministic checks** verify the draft. The **analyst** then edits it and decides: close, escalate to the MLRO, or request more information. The AI never recommends a decision. Nothing reaches FIU-Nederland (Financial Intelligence Unit), the customer or the customer's file without an analyst's signed decision. See `use_case_definition.md` §3 and `mvp/mvp_documentation.md`.

## 2. Roles under the AI Act

| Party | Role | Why | Main consequence |
|---|---|---|---|
| **Veldhaven Bank** | **Provider** (Art. 3(3)) *and* **deployer** (Art. 3(4)) | Builds the system in-house (prompt, checks, MVP), puts it into service under its own name and uses it in its own AML process | Owns classification, documentation, literacy and labelling |
| **OpenAI** | Provider of a **general-purpose AI model** (gpt-4o-mini) | Supplies the underlying model via API | Its own GPAI obligations (Art. 53: technical documentation, information for downstream providers, copyright policy). Veldhaven keeps its documentation on file |
| **Consultant (this project)** | Builds on behalf of Veldhaven | No separate AI Act role; Veldhaven is the provider | Hands over the technical documentation (§6) |

## 3. Classification, step by step

### Step 1: Is it an AI system? **Yes.**
An LLM-based application that infers from its input how to generate text falls within the definition in Art. 3(1). The deterministic Python parts alone would not be an AI system, but the system as a whole is.

### Step 2: Is it a prohibited practice (Art. 5)? **No.**
The closest prohibition is **Art. 5(1)(d)**: AI that assesses or predicts the risk that a natural person will commit a criminal offence *based solely on profiling or personality traits*. That prohibition does not apply here, for three reasons:
- The assistant gives **no risk score or prediction**: banned wording such as "suspicious" or "recommend" is blocked by check `no_verdict`.
- Its input consists of **objective, verifiable facts linked to specific transactions** (amounts, dates, counterparties, formats), not personality traits.
- It **supports a human assessment**, which is the situation Art. 5(1)(d) itself excludes.

There is no manipulation, no social scoring and no biometric processing.

### Step 3: Is it high-risk via Annex I (product safety, Art. 6(1))? **No.**
It is not a product or a safety component of a product covered by Annex I legislation.

### Step 4: Is it high-risk via Annex III (Art. 6(2))? **No.** AML is not on the list. The closest entries:

| Annex III area | Why it could be relevant | Assessment |
|---|---|---|
| **5(b) Creditworthiness / credit scoring** | Bank, natural persons | **Not applicable.** No credit decision is made or supported. Annex III 5(b) itself excludes AI for detecting financial fraud. Out of scope per `use_case_definition.md` §6 |
| **6 Law enforcement** | AML relates to criminal offences | **Not applicable.** Annex III 6 covers law enforcement authorities or parties acting on their behalf. Veldhaven is an obliged entity under the Wwft, not a law enforcement authority. The report to FIU-Nederland stays fully human (MLRO) |
| **4(b) Employment: monitoring and evaluating workers' performance** | The decision log stores analyst initials and timestamps | **Not applicable *as designed***, but this is the main **function-creep risk**. The log exists for audit and Wwft record-keeping. Using it to rate or rank analysts would bring the system into Annex III 4(b). Safeguard: written purpose limitation in the AI policy, and re-assessment if that ever changes |
| **5(a) Access to essential public services** | Account closure can follow from AML findings | **Not applicable.** The assistant drafts and does not decide on the relationship. Exit decisions are taken separately by humans (customer acceptance committee) |

### Step 5: Would Art. 6(3) be needed as a fallback? **Not relied on.**
If a supervisor argued the system fell under an Annex III area, the "narrow procedural / preparatory task" derogations (Art. 6(3)(a) and (d)) would seem to fit. But **Art. 6(3) never applies when the system performs profiling of natural persons**. Comparing a customer's transactions with their expected profile can be seen as profiling in the GDPR sense. **The classification therefore rests on Step 4, the system not being in Annex III at all, and not on Art. 6(3).** This is stated explicitly so the reasoning holds up under scrutiny.

### Result
**Not high-risk.** No conformity assessment under Art. 43, no CE marking, no EU database registration, no notified body. The obligations in §4 apply.

**Re-assessment triggers.** Re-classify before go-live of any of the following changes:
- the AI recommends, scores or auto-closes alerts
- output is used for credit or account-exit decisions
- the decision log is used to evaluate analysts
- output becomes customer-facing
- the model is fine-tuned on Veldhaven data

## 4. Requirements that apply

| Requirement | Source | Applies from | How Veldhaven meets it |
|---|---|---|---|
| **AI literacy** | Art. 4, as revised by the Digital Omnibus on AI (Reg. (EU) 2026/1744): providers and deployers take measures to support sufficient AI literacy of the staff who operate the system | 2 Feb 2025 (revised text in force 27 Jul 2026) | 2-hour training for all level-1 analysts before pilot: how the draft is made, the 8 checks, known failure modes (e.g. missed counterparty, 70% pass rate), automation bias. Attendance is logged. Refresher at each prompt or model change |
| **Transparency / AI-content labelling** | Art. 50(1)–(2) | 2 Aug 2026 | Every draft is labelled "AI draft" in the UI. Model and prompt version are stored with each decision (`ai_draft_used`, `model`, `prompt_version` in the decision log). Drafts are internal only and never published or sent to customers |
| **GPAI supply chain** | Art. 53 (OpenAI's obligations) | 2 Aug 2025 | Keep OpenAI's model documentation and usage policies on file. Review at each model change |
| **No prohibited practice** | Art. 5 | 2 Feb 2025 | Assessed in §3 step 2. Checked again at each re-assessment trigger |
| **Voluntary code / good practice** | Art. 95; DNB *General principles for the use of AI in the financial sector* (SAFEST) | n/a | The high-risk controls (Arts. 9–15) are applied voluntarily, see §5 |

**Other frameworks that matter more for this system than the AI Act:**
- **GDPR:** see `gdpr_documentation.md`.
- **Wwft**, and from **10 July 2027 the EU AML Regulation (AMLR, Reg. (EU) 2024/1624)**: the bank remains responsible for the alert review and the reporting duty, whatever tool it uses.
- **DORA** (the EU Digital Operational Resilience Act): OpenAI, LangSmith and n8n are ICT third-party service providers. They go into the register of information, with exit strategies, contractual terms and incident reporting.
- **Outsourcing rules** (EBA outsourcing guidelines): apply if the service is classed as critical or important.

## 5. Conformity self-assessment summary

*Not a legal requirement for a non-high-risk system. Veldhaven applies the high-risk requirements as a voluntary benchmark, because DNB will judge AI in a Wwft process against them in practice. Status: Pilot-ready = evidence exists in this repo; Before go-live = to be done in the pilot phase (see `strategic_plan.md`).*

| # | Benchmark (AI Act article) | What we did | Evidence | Status |
|---|---|---|---|---|
| 1 | **Risk management** (Art. 9) | Risks identified, scored and linked to controls, with owners | `roi_risk_assessment.md` (risk matrix), `research/opportunities_risks.md` | Pilot-ready. Quarterly review before go-live |
| 2 | **Data and data governance** (Art. 10) | No training or fine-tuning. Input is limited to what the analyst would see. Facts are computed deterministically. POC uses synthetic, label-blind data (IBM AML, CDLA-Sharing-1.0) | `data/README.md`, `data_prep/build_alert_cases.py` | Pilot-ready. Before go-live: pseudonymisation step on real data |
| 3 | **Technical documentation** (Art. 11, Annex IV) | Outline below. Most sections already exist as repo documents | §6 | Pilot-ready (outline). Complete before go-live |
| 4 | **Record-keeping / logging** (Art. 12) | Every LLM call is traced (input, output, tokens, latency). Every decision is logged with analyst, timestamp, model, prompt version and checks passed | LangSmith traces (`langsmith/screenshots/`), `mvp/decisions.csv` schema | Pilot-ready. Before go-live: retention aligned with Wwft (5 years) in the bank's case system |
| 5 | **Transparency and instructions for use** (Art. 13) | Analyst manual: what the draft is, what the checks mean, known limits | `mvp/mvp_documentation.md` | Pilot-ready. Before go-live: 1-page analyst instruction |
| 6 | **Human oversight** (Art. 14) | The AI proposes no decision (check `no_verdict`). The app refuses to save without a decision, initials, a note of at least 30 characters with the placeholder removed, and a "draft reviewed" confirmation. Manual handling stays possible without AI (button disabled, no key needed). Second-line QA sample of 5% | `mvp/app.py` validation, MVP tests | Pilot-ready. Before go-live: QA sampling procedure |
| 7 | **Accuracy, robustness, cybersecurity** (Art. 15) | 8 deterministic checks on every draft. v4 test on 10 alerts: citations, verdict, etc., format, KYC 100%; currency 90%; structure 80%; counterparty 70%. Temperature 0. Keys in `.env`, never in the repo. EU API endpoints | `langsmith/README.md`, `langsmith/results/` | Partly. Before go-live: 60-alert test, counterparty fix (prompt v5), target ≥95% on all checks |
| 8 | **Quality management** (Art. 17, by analogy) | Prompt versions v1–v4 with an iteration log. Each change is re-tested against the same checks | `prompts/`, `n8n/workflow_documentation.md` | Pilot-ready. Before go-live: change procedure (4-eyes on prompt changes) |
| 9 | **Post-market monitoring** (Art. 72, by analogy) | Monthly KPI: check pass rates, edit rate of drafts, handling time, QA findings, escalation rate vs. baseline | KPIs in `strategic_plan.md` | Before go-live |

**Known gaps and how they are handled.** The two weakest results are named as risks rather than hidden:
- The **counterparty check (70%)**: the analyst is warned in the UI, and prompt v5 is planned.
- The **red-flag count**: 3.7 for real cases vs. 4.4 for false positives on 10 alerts. So the AI's red flags **cannot** be used to prioritise or close alerts. This is exactly why the design keeps the decision with the analyst.

**Conclusion of the self-assessment.** The system is fit for a **supervised pilot** with level-1 analysts on real alerts, after the "Before go-live" items in rows 2, 4, 6 and 7 are closed. Owner: Head of Compliance (Chleo's sponsor), with sign-off by the MLRO and the DPO.

## 6. Technical documentation outline

Based on Annex IV, scaled down for a non-high-risk system. Existing repo files are listed where they already cover a section.

1. **General description:** purpose, intended users (level-1 analysts), what it does not do, versions (model, prompt, app). → `use_case_definition.md`, `README.md`
2. **Classification record:** this document, §§2–3, with the date and the re-assessment triggers.
3. **System design and architecture:** data flow, components (rules, pre-processing, LLM, checks, UI, logging), third-party services. → `mvp/mvp_documentation.md`, `gdpr_documentation.md` §1
4. **Data:** sources, pre-processing, computed facts and their definitions, pseudonymisation, what is sent to the LLM. → `data/README.md`, `data_prep/`
5. **Model and prompt:** GPAI model and provider documentation, prompt v1–v4 with change log and rationale. → `prompts/`, `n8n/workflow_documentation.md`
6. **Testing and validation:** check definitions, test sets, results per version, known failure modes. → `langsmith/`
7. **Human oversight measures:** UI controls, validation rules, training, QA sampling. → `mvp/app.py`, §5 row 6
8. **Logging and monitoring:** what is logged, where, retention, KPIs and alert thresholds.
9. **Risk management:** risk matrix, controls, owners, review cycle. → `roi_risk_assessment.md`
10. **Cybersecurity and resilience:** key management, access control, outage fallback (manual review), DORA register entries.
11. **Change management:** what counts as a change, who approves, re-test and re-classification triggers.
12. **AI literacy:** training content, attendance records.

## 7. Timeline: what applies when

| Date | What | Relevance here |
|---|---|---|
| 2 Feb 2025 | Prohibited practices (Art. 5) and AI literacy (Art. 4) | Applies. Literacy obligation revised by the Omnibus |
| 2 Aug 2025 | GPAI model obligations | OpenAI's obligations |
| 27 Jul 2026 | Digital Omnibus on AI (Reg. (EU) 2026/1744) in force | Revised Art. 4; high-risk dates moved |
| 2 Aug 2026 | Art. 50 transparency obligations | Applies: AI draft labelling |
| 10 Jul 2027 | AMLR applies directly (single EU AML rulebook) | Same alert-review duty under new rules; a selling point for other EU banks |
| 2 Dec 2027 | Annex III high-risk obligations (postponed from 2 Aug 2026) | Not applicable, unless a re-assessment trigger occurs |

## Sources

- AI Act: [Regulation (EU) 2024/1689, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
- Digital Omnibus on AI (Reg. (EU) 2026/1744): [White & Case, entry into force 27 Jul 2026](https://www.whitecase.com/insight-alert/eu-ai-omnibus-enters-force-amending-ai-act); [DLA Piper overview](https://www.dlapiper.com/en-it/insights/publications/law-in-tech/2026/digital-omnibus-on-ai); [Cuatrecasas on revised Art. 4](https://www.cuatrecasas.com/en/portugal/intellectual-property/art/digital-omnibus-ai-has-been-published)
- AMLR application date: [Forvis Mazars](https://www.forvismazars.com/lu/fr/insights/nos-publications/articles/amlr-2027)
- DNB, *General principles for the use of Artificial Intelligence in the financial sector* (2019)
