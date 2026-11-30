# Timeline: AML alert triage assistant (use case 1)

**Total: about 16 weeks from kick-off to full use**, with two go/no-go gates. *Estimate*, based on the work packages in `cost_analysis.md`.

| Phase | Weeks | What happens | Output | Gate |
|---|---|---|---|---|
| 0. Discovery | 1–2 | Map the alert process with the Head of AFC and MLRO; agree success criteria; arrange data access; start DPIA (data protection impact assessment) | Process map, success criteria, DPIA draft | |
| 1. Prototype on historical alerts | 3–6 | Connect to the monitoring system (read-only); build the computed-facts layer, prompt and automatic checks; test on ~200 closed historical alerts with known outcomes | Working prototype, LangSmith evaluation report | **Gate 1:** checks pass ≥ 95%, no invented facts in sample review, DPIA approved, outsourcing register updated |
| 2. Pilot (shadow mode) | 7–12 | 2 analysts use drafts on live alerts; the analyst still decides and writes the final note; second line samples 10% of files | Measured time saved per alert, error rate, analyst feedback | **Gate 2:** time saved ≥ 15%, no draft error reaching a final file, MLRO sign-off |
| 3. Rollout | 13–16 | All level-1 analysts; training (AI literacy, AI Act art. 4); monitoring dashboard handed over; quarterly review cycle | Live service, runbook, monitoring | |

**Why it takes 16 weeks, not 4:** the technical build is small (the POC was built in days). Most of the time goes into what a regulated bank needs before it can rely on it: data access, the DPIA, testing on real historical alerts, and a pilot that measures the benefit instead of assuming it.

**Fastest safe shortcut:** start phases 0 and 1 in parallel with the DPIA. Real customer data is only used after the DPIA is approved; until then, the prototype runs on historical alerts that are pseudonymised.
