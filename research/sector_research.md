# Sector research: anti-money laundering at a mid-size Dutch bank

> Compliance terms (Wwft, DNB, MLRO, KYC, UBO, AFC and others) are explained in the glossary at the end of the main `README.md`.

## 1. Sector and company size

| | |
|---|---|
| **Sector** | Banking, specifically the anti-financial-crime (AFC) / AML compliance function |
| **Company** | Veldhaven Bank N.V. (fictional): a licensed digital bank in Amsterdam serving retail customers and SMEs |
| **Size** | About 180 employees, which makes it **medium** (50–250) |
| **Compliance team** | *Estimate:* about 15 FTE in AFC, including 6–8 first-line alert analysts, 2–3 KYC analysts, an MLRO and a small second-line team |
| **CEO** | Chleo: wants growth, fears AI as "a black box", and also fears the regulator |

### Why the size matters

- **Small (<50):** too small to justify building anything; it buys an off-the-shelf monitoring tool and accepts the false positives.
- **Medium (Veldhaven):** carries the *same* Wwft obligations as ING or ABN AMRO but has a fraction of their compliance staff. One analyst more or less makes a visible difference to the backlog. There is budget for a focused tool, but not for a multi-year in-house AI programme.
- **Large (>250):** large data science teams, vendor contracts and model risk departments. They build their own ML models; an LLM assistant would be one small part of a bigger programme.

> In short: Veldhaven has a big bank's obligations and a small bank's team. That gap is where a small, well-governed AI assistant pays off.

## 2. The problem: research findings

### 2.1 Most alerts are false positives
- Industry estimates put the false-positive rate of rule-based transaction monitoring at roughly **90–95%** ([Columbia SIPA white paper](https://www.sipa.columbia.edu/detecting-financial-crimes-evaluating-efficacy-automated-transaction-monitoring); McKinsey as cited by [Sanction Scanner](https://www.sanctionscanner.com/blog/ai-powered-transaction-monitoring-how-to-reduce-false-positives-by-7080-1334)). Some vendor sources quote 95–99%. We use the more conservative 90–95%.
- **Consequence:** analysts spend most of their time documenting why something is *not* suspicious. Every closed alert still needs a written rationale.

### 2.2 The Dutch regulator punishes weak alert handling, not only missed laundering
- **CCV (2026):** DNB found that alerts were closed without adequate rationale, in some cases in bulk ([DNB](https://www.dnb.nl/en/general-news/enforcement-measures-2026/administrative-fine-imposed-on-ccv-for-inadequate-customer-due-diligence/)).
- **bunq (2025):** DNB found deficient follow-up of transaction monitoring alerts in high-risk files ([DNB](https://www.dnb.nl/en/general-news/enforcement-measures-2025/fine-for-bunq-b-v-for-insufficient-customer-due-diligence)).
- **ABN AMRO (2026):** €8.5M administrative fine; ongoing monitoring of higher-risk customers was not critical or thorough enough ([DNB](https://www.dnb.nl/en/general-news/enforcement-measures-2026/fine-for-abn-amro-bank-n-v-for-inadequate-customer-due-diligence-for-high-risk-customers/)).
- **Background:** ING's €775M settlement triggered a sector-wide review in which DNB concluded that Dutch banks did too little against money laundering ([NOS](https://nos.nl/l/2252041)).

**The link to our use case:** the problem isn't only volume. It is the **quality and consistency of the written rationale** behind each alert decision, and that is exactly what an LLM can help draft.

### 2.3 The regulator is open to technology, with safeguards
- DNB has said machine learning can support transaction monitoring and customer risk classification *provided* there are safeguards for privacy, bias and explainability ([DNB, 2022](https://dnb.nl/en/general-news/press-release-2022/fight-against-money-laundering-must-be-more-focused)).
- DNB has been discussing with banks and the NVB how to make transaction monitoring more effective ([DNB Integrity Supervision in Focus 2025](https://dnb.nl/media/ogoly0dm/integrity-supervision-in-focus-2025.pdf)).

### 2.4 More change is coming: the EU AML package
- The EU Anti-Money Laundering Regulation (Regulation (EU) 2024/1624, AMLR) applies directly from **10 July 2027** and replaces national rulebooks with one EU rulebook ([Norton Rose Fulbright](https://nortonrosefulbright.com/de-de/wissen/publications/644c5392/the-new-eu-amlcft-regime-has-arrived-are-you-ready)).
- The Dutch banks' joint monitoring utility TMNL is being wound down because it conflicts with the new EU rules ([NOS](https://nos.nl/l/2526940)). **Each bank, including mid-size ones, is back to monitoring on its own.**

### 2.5 Scope note: sanctions screening is related but separate
- Sanctions screening (Sanctiewet 1977 and the EU sanctions regulations) checks customers and payment counterparties against sanctions lists: by **name, country and entity**, in real time, before a payment goes out. Transaction monitoring under the Wwft looks for **behavioural patterns** after the fact. Banks run them as separate processes and systems.
- **Out of scope for Round 1:** the IBM dataset has no names, countries or addresses, so sanctions screening can't be simulated honestly. Using currency as a stand-in (e.g. flagging every rouble payment) would not be sanctions screening, and it would create the kind of bias described in R6.
- **Candidate for later:** name-match hits from sanctions screening are also mostly false positives (a similar name, not the same person). Dismissing them with a documented reason follows the same "AI drafts, human decides" pattern as use case 1, so it's a natural extension after the pilot.

### 2.6 What it costs in people
- KYC/CDD analyst roles in Amsterdam advertise roughly **€3,500–4,500 gross per month** (e.g. [banken.nl vacancy](https://www.banken.nl/vacatures/45421/dpa/kyc-analist-medior)); contract KYC analysts in Amsterdam list **€350–500 per day** ([Jobserve](https://jobserve.com/nl/en/W27AC746C9BDB0769DC.jsap)).
- These numbers feed the value calculation in `cost_estimation/cost_analysis.md`.

### 2.7 Working assumptions (to validate)

| Assumption | Value | Basis |
|---|---|---|
| Alerts per month at Veldhaven | 1,500 | **Estimate.** Medium retail/SME bank; to be reality-checked |
| False-positive share | 90–95% | Industry sources above; also **measured** on synthetic data in the dashboard |
| Analyst time per level-1 alert | 30–45 min, of which about half is writing up | **Estimate** from practitioner experience; to be validated in the pilot |
| Analyst loaded cost | about €45/hour | Salary range above + employer costs; **estimate** |

> I worked in compliance at a bank and at a law firm. The time estimates come from that experience and are marked as estimates. The pilot is where they would be measured properly.

## 3. Data

### Primary dataset: IBM Transactions for AML (Kaggle)
- **Link:** https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml
- **What:** synthetic transactions between individuals, companies and banks, generated by a multi-agent simulation. Each transaction carries an `Is Laundering` label; laundering patterns such as fan-out and cycles are documented ([IBM/AML-Data](https://github.com/IBM/AML-Data)). We use the `HI-Small` file (about 5 million transactions, about 0.1% laundering).
- **Why it fits Veldhaven:** it is the kind of payment flow a bank's monitoring system sees. Because it has true labels, we can run simple monitoring rules over it, generate alerts, and **measure the false-positive rate ourselves**. That turns the industry number into a number Chleo can see.

### Four checks

| Check | Result |
|---|---|
| Fits the company? | Yes: bank transactions, several payment formats and currencies |
| Big and clean enough? | Yes: millions of rows; we work on a sample for Tableau |
| Has the columns we need? | Amount, format, sender/receiver, time, label. **No customer text**, see below |
| Allowed to use it? | Fully synthetic, no real persons; **licence to confirm on Kaggle** |

### Synthetic customer profiles
There is no public dataset of bank customer files. We generate about **50 synthetic customer profiles** with an LLM (business type, expected activity, risk rating, KYC notes), linked to accounts that trigger alerts, and label them `synthetic`. This is the text the assistant reads, just as the instructor's example used synthetic enquiry emails.

### Considered and not chosen
- **PaySim** (6.3M mobile-money transactions, fraud label): about fraud in a mobile-money service, not laundering in a bank.
