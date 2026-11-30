# Round 1 decision

*Section A was written at submission (30 Nov 2026). Sections B and C are completed after the review and chat with the instructor.*

## A. Self-assessment at submission

**What I believe is strong**
- A clear, quantified problem from my own analysis: 99.4% false positives on the IBM data; raising thresholds cuts alerts but loses laundering (60% → 38% caught).
- A use case that fits a medium bank and the regulator: the AI drafts, the analyst decides; no automatic closing or reporting.
- Honest iteration: four prompt versions, each with documented errors and fixes. The key design choice came out of that testing: Python calculates the facts, the AI only describes them, and automatic checks verify every draft.

**What I know is weak or unproven**
- The Veldhaven workload figures (1,500 alerts/month, 37.5 min per alert, 25% time saving) are estimates from practitioner experience, not measured.
- gpt-4o-mini still misread a negative fact in v2/v3 (currency inside/outside the profile); v4 changes the data presentation to fix it, which still needs to be confirmed on all 60 alerts.
- Customer profiles are synthetic; real KYC files are messier.

**Initial position:** KEEP. Same sector and use case, deepen in Round 2.

## B. Feedback received (to complete after the review)
-
-
-

## C. Decision after feedback: KEEP | CHANGE

*(to complete)*

## What I will deepen in Round 2
- **EU AI Act:** document why alert-drafting support is not high-risk under Annex III (it isn't credit scoring, and the decision stays human), the transparency and AI literacy obligations that still apply, and an outline of the technical documentation.
- **GDPR:** data flows, legal basis (Wwft legal obligation, art. 6(1)(c)), criminal-offence data (art. 10), DPIA, pseudonymisation before the AI call, international transfer to the model provider.
- **ROI:** 12- and 36-month view from `cost_estimation/cost_analysis.md`, with the conservative/base/optimistic scenarios.
- **Pilot design:** how to measure time saved per alert and draft error rate with real analysts.

## First idea for the MVP scope
A small Streamlit app for one analyst: pick an alert from the queue → see the computed facts and the AI draft side by side → the automatic checks flag any problem in the draft → the analyst edits, decides (close / escalate) and saves. Built on the same prompt, computed facts and checks as the POC, with error handling (missing key, provider down, empty queue).
