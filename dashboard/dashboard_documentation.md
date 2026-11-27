# Dashboard documentation

**Workbook:** `dashboard.twbx` (Tableau)
**Tableau Public link:** TODO
**Audience:** Chleo (CEO), Head of AFC / MLRO
**The message in one line:** *"Most of our analysts' time goes into writing up alerts that turn out to be nothing, and that's exactly the part AI can help with, under human control."*

## Data

All files come from `data_prep/build_dashboard_data.py`, run on the IBM AML synthetic dataset (HI-Small). See `data/README.md`.

| File | One row per | Used for |
|---|---|---|
| `kpi_summary.csv` | metric | KPI tiles |
| `rule_summary.csv` | monitoring rule | false-positive rate per rule |
| `alerts.csv` | alert (account-day) | alert volume, outcome, amounts |
| `alert_rule_hits.csv` | alert × rule | which rules trigger together |
| `daily_volume.csv` | day × payment format | transaction context |
| `llm_alert_sample.csv` / `llm_alert_transactions.csv` | sample alert / its transactions | n8n POC + LangSmith test set (not in the dashboard) |

## How "alerts" are created

The IBM data contains transactions, not alerts, so we simulate a simple rule-based monitoring system like a mid-size bank would run:

| Rule | Logic | Typical real-world equivalent |
|---|---|---|
| R1 Large transaction | single payment ≥ €10,000 | threshold scenario |
| R2 Cash/crypto | Cash or Bitcoin payment ≥ €3,000 | high-risk channel scenario |
| R3 Fan-out | one account pays ≥ 5 different accounts in a day | layering / structuring |
| R4 Fan-in | one account receives from ≥ 5 different accounts in a day | collection / money-mule |

There is deliberately **no sanctions rule**: sanctions screening is a separate process (name and country matching against sanctions lists), and the dataset has no names or countries. See `research/sector_research.md` §2.5.

Hits are grouped into **one alert per account per day**. An alert counts as a **true positive** if at least one of its triggering transactions carries the label `Is Laundering = 1`.

**Why our false-positive rate is higher than the industry's 90–95%:** in the IBM data, a "true positive" means *proven* laundering. At a real bank, an alert also counts as productive when it is rightly escalated as *unusual*, even if laundering is never proven. Our definition is stricter, so our rate comes out higher.

**Honest limits:** the rules are deliberately simple, currency conversion uses approximate fixed rates, and the data is a simulation of many banks, not of one mid-size bank. The *absolute* numbers are illustrative; the *pattern* (most alerts are false positives) is the point. The industry estimate of 90–95% is in `research/sector_research.md`.

## Tuning experiment: can we fix this by raising thresholds?

A bank's first reaction to too many alerts is to raise the thresholds. We tested that on the full dataset (5,078,345 transactions, 5,177 laundering):

| | Baseline (R1 ≥ €10k, R2 ≥ €3k) | Tuned (R1 ≥ €100k, R2 ≥ €10k) |
|---|---|---|
| Alerts | 363,685 | 207,147 (−43%) |
| False-positive rate | 99.42% | 99.57% |
| Detection rate | 59.8% | 38.0% |

**Finding:** higher thresholds cut the workload by 43% but made detection much worse, and the false-positive rate didn't improve. Laundering in this data mostly isn't one large payment; it's many ordinary-looking ones. Cutting alerts this way trades workload for regulatory risk.

**Implication for the use case:** the lever is not *fewer alerts* but *less time per alert*. AI drafts the rationale, and the analyst still reviews every alert. File: `data/processed/scenario_comparison.csv`.

**The dashboard uses the baseline run** (default thresholds) because it detects the most laundering.

## Metrics (6)

| # | Metric | Chart | Why Chleo cares |
|---|---|---|---|
| 1 | **False-positive rate** (headline) | Large KPI tile + donut true vs false | Shows the problem: most alerts lead nowhere |
| 2 | **Veldhaven: hours, FTE and € per month spent on false positives** | KPI tiles: measured false-positive rate × 1,500 alerts/month × 37.5 min × €45/h (*estimates*) | Turns the rate into time and money for *this* bank; links to the cost analysis |
| 3 | **False-positive rate per rule** | Horizontal bar | Shows the rules are blunt; no single rule fixes it |
| 4 | **Alerts per day** split by outcome | Stacked bar over time | Workload is constant; the backlog builds every day |
| 5 | **Detection rate, baseline vs tuned** | KPI tile + small side-by-side bar from `scenario_comparison.csv` | The dilemma: raising thresholds cuts alerts by 43% but detection drops from 60% to 38%. So the answer is less time per alert, not fewer alerts |
| 6 | **Alerts by number of rules triggered** | Bar (1, 2, 3, 4 rules) | Multi-rule alerts are more often real, which is useful context for analysts and a possible prioritisation idea |

Optional context sheet: transaction volume by payment format (`daily_volume.csv`).

**Story order (Tableau Story or one dashboard, top to bottom):** 1 → 2 → 3 → 4 → 5, then one text box saying what the AI does (drafts the rationale), what it does not do (decide), and that every call is traced in LangSmith.

## How to navigate

TODO after building: filters (rule, date, outcome), tooltips, what to click first.

## Screenshots

TODO
