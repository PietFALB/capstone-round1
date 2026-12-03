# Dashboard documentation

**Tableau Public link:** [Veldhaven Bank: AML alert review, where the analyst time goes](https://public.tableau.com/app/profile/pieter.albrecht/viz/VeldhavenAMLalertdashboard/VeldhavenBankAMLalertreviewwheretheanalysttimegoes)
**Workbook:** `dashboard.twbx` (if download was blocked: the workbook is available via the public link)
**Screenshot:** `dashboard_screenshot.png`
**Audience:** Chleo (CEO), Head of AFC (anti-financial crime) / MLRO
**The message in one line:** *Most of our analysts' alert time goes into writing up false alarms, and raising thresholds is not the fix. That write-up is exactly the part AI can draft, under human control.*

## Data

One small file feeds the whole dashboard: `dashboard/tableau_dashboard_data.csv` (50 rows), built by `data_prep/build_tableau_file.py` from the outputs of `data_prep/build_dashboard_data.py`, which runs on the IBM AML synthetic dataset (HI-Small, 5,078,345 transactions, 5,177 labelled as laundering). See `data/README.md`.

The file is in long format: column `chart` says which visual a row belongs to; each sheet filters on one value. Column `note` holds the explanation shown in tooltips; column `label` holds pre-formatted numbers.

## How "alerts" are created

The IBM data contains transactions, not alerts, so we simulate the simple rule-based monitoring a mid-size bank would run:

| Rule | Logic | Typical real-world equivalent |
|---|---|---|
| R1 Large transaction | single payment ≥ €10,000 | threshold scenario |
| R2 Cash/crypto | Cash or Bitcoin payment ≥ €3,000 | high-risk channel scenario |
| R3 Fan-out | one account pays ≥ 5 different accounts in a day | layering / structuring |
| R4 Fan-in | one account receives from ≥ 5 different accounts in a day | collection / money mule |

There is deliberately **no sanctions rule**: sanctions screening is a separate process (name and country matching against sanctions lists), and the dataset has no names or countries. See `research/sector_research.md` §2.5.

Hits are grouped into **one alert per account per day** (363,685 alerts). An alert counts as a **true positive** if at least one of its triggering transactions is labelled `Is Laundering = 1`.

**Why our false-positive rate (99.4%) is higher than the industry's 90–95%:** in the IBM data, a "true positive" means *proven* laundering. At a real bank, an alert also counts as productive when it is rightly escalated as *unusual*, even if laundering is never proven. Our definition is stricter, so our rate comes out higher.

**Honest limits:** the rules are deliberately simple; currency conversion uses approximate fixed rates; the data simulates many banks, not one mid-size bank. The *absolute* alert counts are illustrative; the *pattern* is the point. The Veldhaven workload figures apply the measured false-positive rate to Veldhaven's estimated volume (1,500 alerts/month).

## Tuning experiment: can we fix this by raising thresholds?

| | Baseline (R1 ≥ €10k, R2 ≥ €3k) | Tuned (R1 ≥ €100k, R2 ≥ €10k) |
|---|---|---|
| Alerts | 363,685 | 207,147 (−43%) |
| False-positive rate | 99.42% | 99.57% |
| Laundering caught | 59.8% | 38.0% |

**Finding:** higher thresholds cut the workload by 43% but made detection much worse, and the false-positive rate didn't improve. Laundering in this data is mostly not one large payment but many ordinary-looking ones. **Implication:** the lever is *less time per alert*, not *fewer alerts*. The dashboard uses the baseline run.

## What's on the dashboard

| # | Sheet | What it shows | Why Chleo cares |
|---|---|---|---|
| 1 | **KPIs** | False positives 99.4% · Laundering caught 59.8% · Alerts analysed 363,685 · Analyst hours/month on false alarms 932 · FTE on false alarms 6.7 · Cost/month of false alarms €41,941 | The problem in time and money, for *this* bank. Hours/FTE/cost = 1,500 alerts × 37.5 min × €45/h × measured false-positive rate (*estimates*, see tooltips) |
| 2 | **Per rule** | Real laundering per 1,000 alerts, per rule: R1 4.7 · R2 0.4 · R3 6.6 · **R4 66.4**. Calculated field `(1 − false-positive rate) × 1,000` | Fan-in (R4) finds 10× more laundering per alert than any other rule; cash/crypto (R2) finds almost none. Shown per 1,000 alerts instead of as a false-positive rate (93–99.96%), because near-identical bars hid the difference |
| 3 | **Per day** | Alerts per day, 1–10 Sept 2022 (axis shows the day number), false (grey) vs true (orange) positives | The workload is daily and the real cases are a thin sliver. Low bars on 3, 4 and 10 Sept are weekends: workload follows transaction volume |
| 4 | **Rules combined** | Share of alerts that are real laundering by number of rules fired: 1 rule 0.8%, 2 rules 0.1%, 3 rules 1.0%, **4 rules 55%** (33 of 60) | Prioritisation idea: alerts where several rules fire deserve attention first. A cheap win alongside the AI assistant |
| 5 | **Tuning** | Laundering caught, baseline (grey) vs higher thresholds (orange), horizontal bars: 59.8% → 38.0% | Why "just raise the thresholds" is not the answer |

Daily view is limited to 1–10 Sept: after 10 Sept the IBM simulation contains almost only laundering transactions, which would suggest a drop in alerts that isn't real.


## Changes after Round 1 feedback (2 Dec 2026)

| Feedback | Change |
|---|---|
| Leftover "Category" headers | Field labels hidden on all chart sheets |
| Cut-off date labels | Calculated field `Day` = day number (1–10), month named in the title |
| Squashed threshold chart | Horizontal bars, one-line title, labels allowed to overlap so both values show |
| Link reported as TODO | Link added at the top of this file and in the README |
| Suggestion: show the red-flag result | **Second dashboard added** (see below), built on `tableau_ai_results.csv` (check pass rates + red flags per alert from the n8n run, made by `data_prep/build_tableau_ai_file.py`) |

## Dashboard 2: What the AI draft can and cannot do (added 3 Dec 2026)

Second tab in the same Tableau Public workbook (same link). Data: `dashboard/tableau_ai_results.csv`, from the n8n POC run of 10 synthetic alerts (prompt v4, gpt-4o-mini), scored with the 8 deterministic checks of `langsmith/run_eval.py`.

| Sheet | What it shows | Why Chleo cares |
|---|---|---|
| **AI Checks** | Share of drafts passing each check: no invented transactions, no verdict, complete structure, formats and KYC consistent 100%; currencies and all evidence listed 90%; counterparty named **60%**. Grey = 100%, orange = below 100% (calculated field `Result`) | The AI is reliable at drafting from the facts; the one weak spot is known and flagged to the analyst |
| **Red Flags** | Average number of red-flag indicators the AI marked Yes: **4.4** on false positives vs **3.7** on real laundering | The AI's own judgement cannot rank or close alerts. The human decision is not a formality but necessary |

Small sample (10 alerts): an indication, not proof. Stated on the dashboard.

## How to navigate

Read top to bottom: the KPI row states the problem, the four charts explain it. Hover over any mark for the explanation and source (tooltips).
