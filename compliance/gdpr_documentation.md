# GDPR documentation: AML alert triage assistant

*Veldhaven Bank N.V. · Round 2 · status 2 December 2026 · prepared by Pieter Albrecht.*
*This is a consultant's draft for a fictional client. Before processing real data, the DPO must review it and the bank must formally adopt the DPIA.*

**Bottom line:**
- **The processing itself is not new.** Veldhaven already reviews alerts under the Wwft (the Dutch anti-money-laundering act). What is new is that **an external LLM reads alert data to draft the write-up**.
- **Lawfulness is therefore not the main risk.** The legal basis is the same Wwft legal obligation.
- **The main risks are:**
  - data minimisation (what goes to the LLM)
  - third-country transfers (US providers)
  - inaccurate drafts leading to wrong escalations
  - drafts being rubber-stamped, which would turn "human review" into de facto automated decision-making
- **A DPIA is required.** It is in §4, and its residual risk is **acceptable** once the measures below are in place.
- **In this POC no real personal data is processed.** All customers, accounts and transactions are synthetic.

---

## 1. Data flow map

```mermaid
flowchart LR
  A[Transaction monitoring<br/>rules R1–R4] -->|alert: account, day,<br/>rules fired| B[Alert queue]
  K[KYC / customer file] -->|profile, risk rating,<br/>KYC status| C
  B --> C[Python pre-processing<br/>computed facts +<br/>pseudonymisation]
  C -->|pseudonymised case:<br/>refs, amounts, dates,<br/>formats, facts| D[(LLM API<br/>OpenAI, EU endpoint,<br/>zero data retention)]
  D -->|draft| E[8 deterministic checks]
  E --> F[Analyst UI<br/>Streamlit]
  C -. re-identification<br/>stays inside bank .-> F
  F -->|decision, note,<br/>analyst initials| G[(Decision log /<br/>case management)]
  G -->|escalation| H[MLRO]
  H -->|report, human only| I[FIU-Nederland]
  D -. trace: prompt, output,<br/>tokens .-> L[(LangSmith<br/>EU endpoint)]
  N[n8n orchestration<br/>pilot only] -.-> B
```

| # | Step | Personal data | Where | Leaves the bank? |
|---|---|---|---|---|
| 1 | Monitoring rules raise an alert | Account number, transactions (amount, date, currency, format, counterparty account) | Core banking / TM system | No |
| 2 | Pre-processing | The above plus the KYC profile (segment, activity, expected volume and formats, risk rating, KYC status and notes). **Names, IBANs and free-text notes are replaced by references** (`VH-C0001`, account tokens) | Bank environment | No |
| 3 | LLM drafting | **Pseudonymised** case only: references, amounts, dates, formats, computed facts | OpenAI API, EU data residency project (`eu.api.openai.com`), zero data retention | **Yes**, to a processor (see §5) |
| 4 | Tracing | Same pseudonymised prompt and draft, plus token counts | LangSmith, EU endpoint | **Yes**, to a processor |
| 5 | Analyst review | Re-identified case and draft. Analyst initials | Bank environment | No |
| 6 | Decision log | Decision, file note, analyst initials, timestamp, model and prompt version | Bank case management | No |
| 7 | Reporting | Unusual-transaction report | MLRO → FIU-Nederland (existing human process) | Yes (legal obligation, unchanged) |

**POC vs. production.** In this repo, steps 1–6 run on **synthetic data**: the IBM AML dataset and generated customer profiles (`data/synthetic/`, column `synthetic = True`). There are no names, and the account numbers are fictional. The pseudonymisation in step 2 is therefore a **production requirement**, not yet built.

## 2. Record of processing activities (Art. 30 GDPR)

| Field | Entry |
|---|---|
| **Processing activity** | AI-assisted drafting of level-1 transaction monitoring alert reviews |
| **Controller** | Veldhaven Bank N.V. (Amsterdam). DPO: [name, contact] |
| **Purpose** | Meeting the Wwft obligation to monitor transactions and investigate unusual activity (ongoing monitoring, Art. 3 Wwft; reporting, Art. 16 Wwft) **more consistently and faster**. **Not for:** model training, marketing, credit decisions, or analyst performance evaluation |
| **Legal basis (Art. 6)** | **Art. 6(1)(c): legal obligation** (Wwft; from 10 July 2027, AMLR (EU) 2024/1624). For analyst data in the decision log: Art. 6(1)(c) (Wwft record-keeping and audit trail) |
| **Criminal-offence data (Art. 10)** | Alerts and file notes may concern suspected money laundering. Basis: **Art. 10 GDPR, processing authorised by Member State law, namely the Wwft (Dutch anti money laundering law) itself**, which obliges the bank to monitor transactions and report unusual ones. The general UAVG grounds (Art. 32–33) do not name the Wwft. Art. 33(2) UAVG (protecting the bank's own interests against offences) is a supporting ground only. Dutch legislators have recognised this gap: the *Wet plan van aanpak witwassen* bill proposed to clarify the use of criminal-offence data under the Wwft. *DPO to confirm the position at go-live.* |
| **Special categories (Art. 9)** | **Not intended.** Transaction descriptions can reveal health, religion or political views (e.g. payments to a clinic, church or party). Mitigation: transaction descriptions and free-text notes are **not** sent to the LLM; only structured fields are |
| **Data subjects** | (1) Customers (retail and SME, including UBOs and representatives of SMEs); (2) **counterparties, who may not be Veldhaven customers**; (3) Veldhaven analysts |
| **Data categories** | Identification references, account numbers, transaction data, KYC profile data, risk rating, alert and investigation data; for analysts, initials and timestamps |
| **Recipients** | Internal: level-1 analysts, MLRO, second-line QA, internal audit. Processors: LLM provider, LangSmith, n8n host (pilot). External: FIU-Nederland, DNB (on request) |
| **Third-country transfers** | Possible via US-headquartered processors. See §5 |
| **Retention** | Alert, draft and decision: **5 years** after the end of the business relationship or transaction (Art. 33 Wwft). LLM provider: **none** (zero data retention). LangSmith traces: shortest available retention; anything needed for audit is copied into the bank's case file |
| **Security measures** | Pseudonymisation before the LLM. EU endpoints. TLS in transit. Role-based access to the app. API keys in a secrets vault (`.env` in POC, never in git). Logging of every call. DPA with every processor. DORA register entries for ICT third parties |

## 3. Why a DPIA is required

Art. 35 GDPR requires a DPIA where processing is likely to result in a high risk. Under the EDPB/WP29 guidelines (WP248 rev.01), two or more of the following criteria usually mean a DPIA is needed. This processing meets five:

| WP248 criterion | Met? | Why |
|---|---|---|
| Evaluation or scoring, including profiling | Yes | Customer activity is compared with an expected profile |
| Sensitive or highly personal data | Yes | Criminal-offence related data (suspicions) |
| Large scale | Yes | All customers are monitored; about 1,500 alerts a month |
| Innovative use of new technology | Yes | Generative AI (LLM) in a legal-obligation process |
| Data subjects unable to exercise rights | Yes | Tipping-off prohibition; counterparties are not informed |

## 4. DPIA

### 4.1 Description
See §1 and §2. The change compared to today: an LLM drafts the review text, and the analyst still decides.

### 4.2 Necessity and proportionality
- **Necessity.** In this POC, 99.4% of alerts are false positives. The estimate for Veldhaven is about 932 analyst hours a month (6.7 FTE) spent on them, and the backlog has been a recurring theme in DNB enforcement. Faster, more consistent reviews **help** data subjects: wrongly flagged customers are cleared sooner and documented better.
- **Less intrusive alternatives considered:**
  - Raising thresholds: it cut alerts by 43% but also cut detection from 60% to 38%, so it was rejected.
  - An on-premise model: kept as a fallback, see §5.
  - Templates without AI: they help the structure, but don't remove the drafting time.
- **Minimisation.** Only structured fields go to the LLM: no names, no IBANs, no transaction descriptions, no free-text KYC notes. The model is **not** trained on Veldhaven data.
- **Purpose limitation.** It is written down that the outputs are not reused for credit decisions, marketing or analyst evaluation.

### 4.3 Risks to data subjects and measures

Likelihood (L) and impact (I) are scored 1–5, before and after the measures.

| # | Risk to data subjects | L×I before | Measures | L×I after |
|---|---|---|---|---|
| D1 | **Confidentiality:** alert data exposed at or via the LLM provider (breach, foreign government access) | 3×5 = 15 | Pseudonymisation before the call. EU data residency with zero data retention. DPA and SCCs. No names, IBANs or descriptions sent | 1×4 = 4 |
| D2 | **Inaccurate draft** (wrong fact, invented transaction) leads to a wrong escalation and, eventually, account exit | 3×4 = 12 | Facts computed in Python, not by the LLM. 8 checks per draft (invented-ID check 100% in test). Analyst reviews. MLRO decides on reports | 1×4 = 4 |
| D3 | **Rubber-stamping:** analysts sign drafts without real review, so it becomes de facto **solely automated decision-making (Art. 22)** | 3×4 = 12 | The draft has no verdict. The app requires decision, initials, an edited note and review confirmation. 5% QA sample. Edit-rate KPI. AI literacy training | 2×3 = 6 |
| D4 | **Excessive data** sent to the LLM, e.g. special categories via descriptions | 3×4 = 12 | Whitelist of fields in pre-processing. Descriptions and free text excluded. Tested on a sample before go-live | 1×3 = 3 |
| D5 | **Function creep:** outputs reused for credit scoring, marketing or analyst ranking | 2×4 = 8 | Purpose limitation in policy and register. Access rights. Re-assessment trigger (AI Act doc §3) | 1×3 = 3 |
| D6 | **Counterparties** (non-customers) profiled without knowing | 4×2 = 8 | Only account references and amounts are processed. Same basis as current monitoring. No separate profile of counterparties is created | 3×2 = 6 |
| D7 | **Over-retention** of prompts and drafts in logs and traces | 3×3 = 9 | Zero data retention at the LLM. Short LangSmith retention. Single retention schedule in the case system (5 years, Wwft) | 1×2 = 2 |
| D8 | **Tipping-off via a data subject request:** an access request reveals an ongoing investigation | 2×5 = 10 | Restriction under Art. 23 GDPR, via the Wwft secrecy duty and the UAVG restriction grounds. Requests are routed to the DPO and MLRO, never handled by front office | 1×4 = 4 |

### 4.4 Residual risk and conclusion
After the measures, every risk scores **6 or lower** out of 25. The highest are D3 (rubber-stamping) and D6 (counterparties), which are inherent to AML monitoring. **Prior consultation with the Autoriteit Persoonsgegevens (Art. 36) is not needed.** Conditions for go-live:
1. Pseudonymisation is built and tested.
2. DPAs are signed and the EU projects configured.
3. The QA sampling procedure is live.
4. The DPO gives written advice.
5. The DPIA is reviewed after 3 months of pilot, or at any model or prompt change.

## 5. International transfers and processors

| Processor | Service | Where data is processed | Transfer safeguard | Fallback |
|---|---|---|---|---|
| **OpenAI** | gpt-4o-mini via API | **EU data residency project**: requests handled in-region with zero data retention (`eu.api.openai.com`). US parent company | DPA. For EEA customers the contracting party and processor is **OpenAI Ireland Ltd**. Onward transfers outside the EEA (e.g. to the US parent) are covered by **SCCs** in OpenAI's DPA. EU data residency. Transfer impact assessment | **Azure OpenAI (EU data zone)** or an **EU-hosted open-weight model** (e.g. Mistral) on the bank's infrastructure. The prompt and checks are model-agnostic |
| **LangSmith (LangChain)** | Tracing and evaluation | **EU endpoint** (`eu.api.smith.langchain.com`, already used in this POC) | DPA + SCCs/DPF as above. Only pseudonymised traces | Self-hosted LangSmith, or log only metrics and IDs, not text |
| **n8n** | Workflow orchestration (pilot) | Hosted instance (POC: Ironhack) | DPA if hosted by n8n | **n8n Community Edition self-hosted** at Veldhaven: no processor, no transfer, lower cost |
| **Streamlit app** | Analyst UI | Bank environment (internal hosting) | Not a processor | n/a |

**Note on US providers.** Even with EU data residency, a US parent may face US government access requests. That is why **pseudonymisation (D1) is the key measure**: the LLM provider never sees who the customer is.

## 6. Data subject rights

| Right | Applies? | How it works here |
|---|---|---|
| **Information** (Art. 13/14) | Yes, generally | The privacy statement already covers Wwft monitoring. Add: "we use AI to help draft internal reviews of alerts; an employee always decides." Counterparties: Art. 14(5)(c), since obtaining the data is laid down in law (Wwft) |
| **Access** (Art. 15) | Yes, but **restricted** for alerts and investigations | Art. 23 GDPR restriction (Wwft secrecy duty on reports, UAVG restriction grounds for preventing and detecting criminal offences). Requests on alert data go to the DPO and MLRO. The decision and reasoning are documented |
| **Rectification** (Art. 16) | Yes | Wrong KYC data is corrected in the customer file, so the computed facts update automatically |
| **Erasure** (Art. 17) | **No**, during the retention period | Art. 17(3)(b): legal obligation (5-year Wwft retention) |
| **Objection** (Art. 21) | **No** | Art. 21 covers processing under Art. 6(1)(e)/(f). This processing is based on 6(1)(c) |
| **Automated decision-making** (Art. 22) | **Not applicable** by design | No decision is taken by the system. Meaningful human involvement is ensured (D3 measures). Keeping this so is the core design principle |
| **Analysts' rights** | Yes | The decision log contains analyst initials. Analysts are informed. The log is not used for performance evaluation (D5) |

## Sources
- GDPR: [Regulation (EU) 2016/679, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- EDPB/WP29, *Guidelines on DPIA* (WP248 rev.01)
- Wwft: [wetten.overheid.nl](https://wetten.overheid.nl/BWBR0024282/)
- Wwft legal basis and retention in practice: [Kifid 2024-1128](https://kifid.nl/wp-content/uploads/2024/12/Uitspraak-2024-1128-Bindend.pdf)
- OpenAI Data Processing Addendum (OpenAI Ireland Ltd, SCCs): [openai.com/policies/data-processing-addendum](https://openai.com/policies/data-processing-addendum/)
- UAVG Art. 32–33: [wetten.overheid.nl](https://wetten.overheid.nl/BWBR0040940/); Raad van State advice on *Wet plan van aanpak witwassen*: [raadvanstate.nl](https://www.raadvanstate.nl/adviezen/@122774/w06-20-0354-iii/)
- OpenAI EU data residency: [OpenAI announcement](https://openai.com/index/introducing-data-residency-in-europe/); [API docs](https://developers.openai.com/api/docs/guides/data-residency.md)
