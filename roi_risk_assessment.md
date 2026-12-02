# ROI and risk assessment: AML alert triage assistant

*Veldhaven Bank N.V. · Round 2 · status 2 December 2026. All amounts in EUR, excl. VAT. Inputs come from `cost_estimation/cost_analysis.md`, where every number is sourced or marked as an estimate. The calculation is in `cost_estimation/roi_model.py`, so every figure here can be reproduced.*

**Bottom line (base case):**

| | 12 months | 36 months |
|---|---|---|
| Total cost | €45,831 | €100,385 |
| Value | €84,000 | €336,000 |
| **ROI** | **83%** | **235%** |

- **Break-even** comes in **month 8** after kick-off, which is 3 months after go-live.
- **Self-hosting n8n Community Edition** lifts the 12-month ROI to **104%**.
- The project breaks even within 12 months **as long as the AI draft saves at least 14% of review time**. That is close to the 15% threshold we already set as the pilot's go/no-go gate.

---

## 1. Formula and assumptions

**ROI = (Net benefit ÷ Total cost) × 100**, where Net benefit = Value − Total cost.

| # | Assumption | Value | Source / basis |
|---|---|---|---|
| A1 | One-off build and pilot | €23,100 (30 consultant days at €650, plus 10 internal days at €360) | `cost_analysis.md` §1 |
| A2 | Running cost | €2,273/month: API €1.10 (measured in LangSmith), LangSmith €72, n8n €800, hosting €100, maintenance €1,300 | `cost_analysis.md` §2 |
| A3 | When costs start | One-off in month 1. Running costs from month 3 (tooling is needed for the pilot) | `timeline_estimate.md` |
| A4 | When value starts | Month 5, after rollout (weeks 13–16). The pilot in months 3–4 is counted at **zero value**, which is conservative | `timeline_estimate.md` |
| A5 | Alert volume | 1,500 level-1 alerts a month, 37.5 minutes each, so 937.5 analyst hours | `cost_analysis.md` §3, *estimate* |
| A6 | Loaded analyst cost | €45/hour | *estimate*, `sector_research.md` §2.6 |
| A7 | **Time saved per alert** (the key assumption) | Conservative 15%, **base 25%**, optimistic 35% of review time | *estimate*. Measured in the pilot (Gate 2) |
| A8 | Value per month | €6,300 / **€10,500** / €14,800 | A5 × A6 × A7 |
| A9 | No inflation, discounting or price changes | n/a | Keeps the model readable; the effect over 3 years is small compared to A7 |

**What "value" means.** The value is **freed analyst capacity**, about 1.7 FTE in the base case, not a cash saving. It becomes cash only if Veldhaven avoids hiring or reduces contractor or overtime spend. Otherwise it buys backlog reduction and deeper investigation of the alerts that matter.

**Not counted (upside):**
- lower supervisory risk (DNB fines for weak alert follow-up: CCV, bunq, ABN AMRO €8.5M, see `sector_research.md`)
- better-documented files
- faster onboarding of new analysts

## 2. ROI at 12 and 36 months

### Base case (25% time saved, n8n Enterprise)

| | 12 months | 36 months |
|---|---|---|
| One-off cost | €23,100 | €23,100 |
| Running cost | €22,731 (10 months) | €77,285 (34 months) |
| **Total cost** | **€45,831** | **€100,385** |
| Value | €84,000 (8 months) | €336,000 (32 months) |
| **Net benefit** | **€38,169** | **€235,615** |
| **ROI** | **83%** | **235%** |

### All scenarios

| Scenario | Time saved | ROI 12 m | ROI 36 m | Break-even (month after kick-off) |
|---|---|---|---|---|
| Conservative | 15% | 10% | 101% | 11 |
| **Base** | **25%** | **83%** | **235%** | **8** |
| Optimistic | 35% | 158% | 372% | 7 |
| *Base + n8n Community Edition* | *25%* | *104%* | *299%* | *8* |
| *Conservative + n8n Community Edition* | *15%* | *23%* | *139%* | *10* |

**n8n Community Edition (the instructor's suggestion).** The free, self-hosted edition removes the €800/month licence. We add half a consultant day a month (€325) for updates and security patches that Veldhaven's IT then owns. Running cost drops from €2,273 to €1,798/month. The 36-month saving is about **€16,000**. The trade-off is fewer enterprise features (SSO, audit log streaming, support), which the second line may require. **Recommendation:** run the pilot on Community Edition, and decide on Enterprise at Gate 2 based on what audit and IT security ask for.

## 3. Break-even

Cumulative cost vs. cumulative value, base case:

| Month | 1 | 3 | 4 | 5 | 6 | 7 | **8** | 12 | 24 | 36 |
|---|---|---|---|---|---|---|---|---|---|---|
| Cumulative cost | 23,100 | 25,373 | 27,646 | 29,919 | 32,192 | 34,465 | **36,739** | 45,831 | 73,108 | 100,385 |
| Cumulative value | 0 | 0 | 0 | 10,500 | 21,000 | 31,500 | **42,000** | 84,000 | 210,000 | 336,000 |
| Cumulative net | −23,100 | −25,373 | −27,646 | −19,419 | −11,192 | −2,965 | **+5,261** | +38,169 | +136,892 | +235,615 |

- **Break-even in month 8**, 3 months after go-live, consistent with the Round 1 estimate.
- **Break-even time saving:** to recover all costs within 12 months, the draft needs to save **13.6%** of review time, about 5 minutes per alert. Within 36 months, **7.5%** is enough.
- This is why the pilot gate is set at ≥15% measured time saving: if the pilot passes Gate 2, the 12-month business case is positive.

**Largest exposure:** €27,646 (month 4), if the project stops after the pilot. Most of this is one-off build cost, and the computed-facts layer and checks still have value as a standalone tool.

## 4. Risk matrix

Likelihood (L) and impact (I) are scored 1–5, and the score is L × I. **Red ≥ 15, amber 8–14, green ≤ 7.** "After" means after the listed controls. Risks D1–D8 in `compliance/gdpr_documentation.md` cover the data subject's perspective; this matrix covers the bank's.

| # | Risk | Category | L | I | Score before | Controls | L | I | **Score after** | Owner |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | **AI invents or misstates facts** (transaction, amount, profile) | Technical / regulatory | 4 | 4 | 🔴 16 | Facts computed in Python. Citation check (100% in v4 test). 8 checks per draft. Analyst review | 2 | 3 | 🟢 6 | AFC lead |
| R2 | **Rubber-stamping:** analysts accept drafts unread (automation bias) | Operational | 4 | 4 | 🔴 16 | No verdict in the draft. App refuses to save without edited note, initials and review tick. 5% QA sample. Edit-rate KPI. AI literacy training | 2 | 4 | 🟡 8 | Head of AFC |
| R3 | **A real laundering case gets a reassuring draft and is closed** | Regulatory | 2 | 5 | 🟡 10 | No "close" advice. Red flags listed found and not found. Fan-in and multi-rule alerts at the top of the queue. High-risk customers always get full manual review | 1 | 5 | 🟢 5 | MLRO |
| R4 | **Personal or criminal-offence data exposed via the LLM provider** (breach, transfer) | Legal (GDPR) | 3 | 5 | 🔴 15 | Pseudonymisation before the call. OpenAI EU data residency with zero retention. DPA and SCCs. DPIA. Fallback to an EU-hosted model | 1 | 4 | 🟢 4 | DPO |
| R5 | **Time saving below 15%:** the business case fails | Financial | 3 | 3 | 🟡 9 | Measured in the pilot (Gate 2) before rollout. Break-even needs only 13.6%. Stop-loss at €27.6k | 2 | 3 | 🟢 6 | Project sponsor (Chleo) |
| R6 | **Analysts don't adopt it** (distrust, extra clicks) | Adoption | 3 | 3 | 🟡 9 | Analysts in the pilot design. Manual path always available. Feedback loop into prompt versions. Show their own time data | 2 | 2 | 🟢 4 | Head of AFC |
| R7 | **Model deprecated or behaviour changes** (gpt-4o-mini retired, silent update) | Technical / vendor | 4 | 3 | 🟡 12 | Pinned model version. Regression test on the fixed alert set (same 8 checks) before any switch. Prompt is model-agnostic. Manual fallback | 2 | 2 | 🟢 4 | IT / consultant |
| R8 | **DNB challenges reliance on a vendor LLM** (outsourcing, explainability) | Regulatory | 3 | 4 | 🟡 12 | Human decision stays with the analyst. AI Act self-assessment and technical documentation. DORA register. Full trace per draft | 2 | 3 | 🟢 6 | Compliance / MLRO |
| R9 | **Tipping-off:** investigation revealed through output or a data subject request | Legal | 2 | 5 | 🟡 10 | No customer-facing output. Access requests routed to DPO and MLRO. Access restricted to AFC | 1 | 5 | 🟢 5 | MLRO |
| R10 | **Bias:** drafts differ by nationality or name | Ethical | 2 | 4 | 🟡 8 | No names or protected attributes sent. Paired-profile bias test before go-live. Periodic QA review | 1 | 3 | 🟢 3 | Compliance |
| R11 | **Integration with the monitoring system takes longer or costs more** | Delivery | 3 | 3 | 🟡 9 | Read-only export first, no deep integration. 8 days budgeted. Discovery phase confirms data access before build | 2 | 2 | 🟢 4 | IT |
| R12 | **Function creep:** outputs used for credit, exits or analyst ranking | Legal (AI Act / GDPR) | 2 | 4 | 🟡 8 | Purpose limitation in policy and register. Re-assessment triggers (`eu_ai_act_compliance.md` §3) | 1 | 4 | 🟢 4 | DPO |

**Heat map after controls** (each cell lists the risks at that likelihood and impact):

| Likelihood ↓ / Impact → | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | | | | | |
| **4** | | | | | |
| **3** | | | | | |
| **2** | | R6, R7, R11 | R1, R5, R8 | R2 | |
| **1** | | | R10 | R4, R12 | R3, R9 |

**Reading the matrix:**
- Before controls, three risks are red (invented facts, rubber-stamping, data exposure) and model change is a high amber. All drop to green, or amber for rubber-stamping, after controls, mostly because of design choices already built and tested in the POC and MVP (computed facts, checks, no-verdict rule, save validation).
- The highest remaining risk is **R2, rubber-stamping (score 8)**. It is human, not technical, so it is managed through training, QA sampling and the edit-rate KPI, and reviewed at every gate.
- R3 and R9 keep **impact 5**: a missed laundering case or a tipping-off is always severe. The controls reduce the likelihood, not the consequence.

## 5. Recommendation

The investment is small (€23k one-off), break-even is early (month 8), and the downside is capped (€27.6k if stopped after the pilot). Every red risk has a tested control. **Recommendation: proceed to discovery and the pilot**, on n8n Community Edition, with Gate 2 (≥15% measured time saving, no draft error in a final file, MLRO sign-off) as the decision point for full rollout. See `strategic_plan.md` for phases and KPIs.
