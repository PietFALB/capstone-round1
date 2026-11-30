# Cost analysis: AML alert triage assistant (use case 1)

All amounts in EUR, excl. VAT. **Every number is either sourced (link) or marked *estimate*.** USD prices are converted at roughly 1 USD = 0.92 EUR (*estimate*). Round 2 turns this into a full 12/36-month ROI; this is the Round 1 first pass.

## 1. One-off build and pilot cost

Day rate: AI/data consultants based in the Netherlands list roughly **€350–€900 per day** on Malt (examples: [€350](https://www.malt.fr/profile/zakariaelbahhari1), [€425](https://www.malt.com/profile/jenspalsma1), [€440](https://www.malt.com/profile/elskehartwig), [€900](https://www.malt.fr/profile/majidlotfiandelouee2)). We use **€650/day** as a mid-market rate for an experienced consultant (*estimate*).

| Work package | Days | Cost |
|---|---|---|
| Discovery: alert process, data access, success criteria with Head of AFC/MLRO (AFC = anti-financial crime; MLRO = money laundering reporting officer, the person legally responsible for reporting) | 3 | €1,950 |
| Integration with the bank's transaction monitoring system and customer file (replacing the CSV queue of the POC) | 8 | €5,200 |
| Computed-facts layer + prompt (production version of `build_alert_cases.py` and prompt v4) | 5 | €3,250 |
| Guardrails: automatic checks inside the workflow (production version of `langsmith/run_eval.py`), pseudonymisation of names/IBANs | 4 | €2,600 |
| Compliance documentation: DPIA input, model governance file, outsourcing register entry, AI Act (EU AI regulation) assessment | 5 | €3,250 |
| Pilot support, analyst training (also covers AI literacy, AI Act art. 4) | 5 | €3,250 |
| **Consultant total** | **30** | **€19,500** |
| Internal time: 2 analysts + MLRO for testing and sign-off, ~10 days × €360/day (8 h × €45, *estimate*) | 10 | €3,600 |
| **Total one-off** | | **≈ €23,100** |

## 2. Running cost per month

| Item | Basis | Per month |
|---|---|---|
| OpenAI API (gpt-4o-mini) | $0.15 per 1M input / $0.60 per 1M output tokens ([OpenAI pricing via Vercel AI Gateway](https://vercel.com/ai-gateway/models/gpt-4o-mini/similar)). **Measured in LangSmith** (prompt v4, alert A0321502): 2.75K input + 0.70K output tokens = **$0.0008 per alert**. × 1,500 alerts | **≈ €1.10** |
| LangSmith Plus (monitoring) | $39 per seat/month, 10k base traces/month included ([LangChain pricing](https://www.langchain.com/langsmith-pricing)). 2 seats (consultant/IT + AFC lead); 1,500 traces/month fits the allowance | **≈ €72** |
| n8n (workflow engine) | Business plan €667/month billed annually, self-hosted ([n8n pricing](https://n8n.io/pricing/)). Self-hosting is needed for bank data. The Business plan is aimed at companies under 100 employees; Veldhaven (180) may need Enterprise (custom pricing), so we budget **€800** (*estimate*) | **≈ €800** |
| Hosting of n8n in the bank's own cloud environment | *estimate* | **≈ €100** |
| Maintenance: prompt/model updates, monitoring review, regression tests | 2 consultant days × €650 (*estimate*) | **≈ €1,300** |
| **Total running** | | **≈ €2,270 / month (≈ €27,250 / year)** |

**Observation for Chleo:** the AI itself costs about €1.10 per month (measured). The real costs are the tooling, governance and maintenance around it, which is also what makes it safe.

*Model choice:* the same volume on gpt-4o (a larger model) would cost about €23/month ($2.50 / $10 per 1M tokens, *estimate*): still small. If the LangSmith comparison shows clearly fewer errors with the larger model, switching is affordable.

## 3. Value: analyst time freed

| Assumption | Value | Basis |
|---|---|---|
| Alerts per month | 1,500 | *estimate*, `research/sector_research.md` §2.7 |
| Minutes per level-1 alert | 37.5 | *estimate* (30–45 min) |
| Share of that time spent writing up | ~50% | *estimate*, practitioner experience |
| Loaded analyst cost | €45/hour | *estimate*, salary range in `sector_research.md` §2.6 |
| Analyst hours on alerts today | 937.5 h/month | 1,500 × 37.5 min |

Scenarios: how much of the **total** review time the AI draft saves (the analyst still reviews and decides on every alert):

| Scenario | Time saved per alert | Hours freed / month | Value / month | Net of running cost | Payback of €23,100 |
|---|---|---|---|---|---|
| Conservative | 15% (≈ 6 min) | 141 h | €6,300 | €4,000 | ≈ 6 months |
| **Base** | **25% (≈ 9 min)** | **234 h** | **€10,500** | **€8,300** | **≈ 3 months** |
| Optimistic | 35% (≈ 13 min) | 328 h | €14,800 | €12,500 | ≈ 2 months |

**How to read "value":** this is **capacity**, not automatically a headcount cut. In the base case, about 1.7 FTE (234 h ÷ 140 h) can move from writing up false positives to backlog reduction and deeper investigation of real red flags (opportunity O3).

**Not counted (upside):** lower regulatory risk. DNB fined CCV, bunq and ABN AMRO (€8.5M) partly for weak alert follow-up and documentation (`sector_research.md` §2.2). Consistent, sourced write-ups reduce that risk, but we don't put a number on it.

**Must be validated in the pilot:** the 25% time saving is the key assumption. The pilot measures it directly (time per alert with vs. without draft), together with the error rate from the automatic checks.

## 4. Summary

| | Amount |
|---|---|
| One-off build + pilot | ≈ €23,100 |
| Running cost | ≈ €2,270 / month |
| Value (base case) | ≈ €10,500 / month in freed analyst capacity |
| Payback (base case) | ≈ 3 months after go-live |
