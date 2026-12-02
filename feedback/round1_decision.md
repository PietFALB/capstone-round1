# Round 1 decision

*Section A was written at submission (30 Nov 2026). Sections B and C were completed on 2 Dec 2026 after the instructor feedback.*

## A. Self-assessment at submission

**What I believe is strong**
- A clear, quantified problem from my own analysis: 99.4% false positives on the IBM data; raising thresholds cuts alerts but loses laundering (60% → 38% caught).
- A use case that fits a medium bank and the regulator: the AI drafts, the analyst decides; no automatic closing or reporting.
- Honest iteration: four prompt versions, each with documented errors and fixes. The key design choice came out of that testing: Python calculates the facts, the AI only describes them, and automatic checks verify every draft.

**What I know is weak or unproven**
- The Veldhaven workload figures (1,500 alerts/month, 37.5 min per alert, 25% time saving) are estimates from practitioner experience, not measured.
- gpt-4o-mini still misread a negative fact in v2/v3 (currency inside/outside the profile); v4 changes the data presentation to fix it, which still needs to be confirmed on all 60 alerts.
- Customer profiles are synthetic; real KYC files are messier.

**Initial position:** KEEP. Same sector and use case, deepen in Round 2. (Confirmed in C.)

## B. Feedback received (2 Dec 2026, provisional score 84/100 + up to 7)

- **Research (19/20):** real Dutch sources and own analysis; risks linked to checks. Fix: licence TODO in `data/README.md` → **done** (CDLA-Sharing-1.0).
- **Dashboard (21/25):** clear story, conclusion-style titles, honest about the false-positive rate. To improve: leftover "Category" headers, cut-off date labels, squashed threshold chart; link reported as TODO (the link is in `README.md` and `dashboard/dashboard_documentation.md` as of the final push; to be re-checked).
- **POC + LangSmith (21/25):** testing rated among the best in the group (deterministic checks, hidden labels, explained failures, measured cost). To improve: the n8n workflow is simple, there is no screenshot of a run, and prompt v4 ran only in Python, not in n8n.
- **Cost/timeline (15/15)** and **submission (8 + pending)**: complete; finish this decision file.
- **Suggestions:** use "number of rules fired" for queue priority and as a computed fact; show the red-flag result (3.7 real vs 4.4 false) on the dashboard; consider free self-hosted n8n Community Edition for the pilot; question whether rule R2 (cash/crypto, 0.4 per 1,000 alerts) is needed or deserves a shorter template.

## C. Decision after feedback: **KEEP**

Same sector (mid-size Dutch bank, AML compliance) and same use case (AI drafting assistant for level-1 alert review, analyst decides). The feedback confirms the direction and the testing approach; nothing in it argues for a change of industry or use case.

**What changes because of the feedback**

| Feedback point | Action in Round 2 |
|---|---|
| Prompt v4 only ran in Python | Switch the n8n POC to v4 and the v4 alert queue; add run screenshots and a 2–5 minute demo recording (`poc/`) |
| n8n workflow is simple | Document it as one step in a larger flow: n8n for orchestration, the MVP for the analyst, LangSmith for monitoring |
| Dashboard polish | Remove "Category" headers, fix date labels, widen the threshold chart; add the red-flag chart (3.7 vs 4.4) |
| Queue priority idea | **Already built** into the MVP: fan-in and multi-rule alerts are sorted to the top of the queue |
| "Number of rules fired" as a computed fact | Add to the computed facts (prompt v5) |
| n8n Community Edition for the pilot | Add as a cheaper pilot option in `roi_risk_assessment.md` |
| Rule R2 finds almost nothing | Raise as a client question in the strategic plan (rule review with the MLRO; shorter template for R2-only alerts) |

## What I will deepen in Round 2
- **EU AI Act:** document why alert-drafting support is not high-risk under Annex III (it isn't credit scoring, and the decision stays human), the transparency and AI literacy obligations that still apply, and an outline of the technical documentation.
- **GDPR:** data flows, legal basis (Wwft legal obligation, art. 6(1)(c)), criminal-offence data (art. 10), DPIA, pseudonymisation before the AI call, international transfer to the model provider.
- **ROI:** 12- and 36-month view from `cost_estimation/cost_analysis.md`, with the conservative/base/optimistic scenarios.
- **Pilot design:** how to measure time saved per alert and draft error rate with real analysts.

## MVP scope (built: `mvp/`)
A small Streamlit app for one analyst: pick an alert from the queue → see the computed facts and the AI draft side by side → the automatic checks flag any problem in the draft → the analyst edits, decides (close / escalate) and saves. Built on the same prompt, computed facts and checks as the POC, with error handling (missing key, provider down, empty queue).
