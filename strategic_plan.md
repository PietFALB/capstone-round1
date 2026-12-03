# Strategic plan: AML alert triage assistant

*Veldhaven Bank N.V. and beyond · Round 2 · status 2 December 2026. Amounts in EUR, excl. VAT. Figures marked *estimate* are assumptions to be validated. Cost and ROI inputs are in `roi_risk_assessment.md`.*

**Bottom line:**
- **Veldhaven:** 16 weeks from kick-off to full use, with two go/no-go gates. If we start on 11 January 2027, the assistant is live in **May 2027**, two months before the EU AML Regulation (AMLR) applies on 10 July 2027.
- **Beyond Veldhaven:** the Veldhaven pilot becomes a **reference case and a repeatable package** for other mid-size Dutch banks and payment institutions. The model is a fixed implementation fee plus a monthly managed service. Target: **12 institutions by end of 2029**, about €216k annual recurring revenue (*estimate*).

---

## 1. Vision and objectives

**Vision:** AML analysts spend their time on judgement, not on writing up false positives. Every AI step is visible, checked and signed off by a person.

| Objective | Target | By |
|---|---|---|
| Free analyst capacity at Veldhaven | ≥ 15% time saved per level-1 alert (base case 25%) | Gate 2 (Apr 2027) |
| Better documented alert files | 100% of AI-assisted files pass the 8 checks and QA sampling | Rollout (May 2027) |
| Pay back the investment | Break-even by month 8 | Aug 2027 |
| AMLR-ready alert process | Consistent, logged reviews before AMLR applies | 10 Jul 2027 |
| Commercial: repeatable package | 3 institutions live | End 2027 |

## 2. Phases and timeline (Veldhaven)

Mapped to the standard POC → Pilot → Full deployment sequence: the POC is already done (Round 1–2: n8n POC and MVP); Discovery and Prototype harden it, phase 2 is the **Pilot**, phase 3 Rollout is **Full deployment**.

| Phase | Weeks | Dates (*if kick-off 11 Jan 2027*) | What happens | Gate at the end |
|---|---|---|---|---|
| **0. Discovery** | 1–2 | 11–22 Jan | Map the alert process with the Head of AFC and the MLRO. Confirm data access (read-only export from the monitoring system). Start the DPIA. Sign DPAs, set up EU projects | — |
| **1. Prototype on historical alerts** | 3–6 | 25 Jan – 19 Feb | Production versions of computed facts, pseudonymisation, prompt v5, checks. Test on ~200 closed historical alerts with known outcomes | **Gate 1:** checks ≥ 95% pass, no invented facts in a 50-alert manual review, DPIA approved, DORA register updated |
| **2. Pilot (shadow mode)** | 7–12 | 22 Feb – 2 Apr | 2 analysts use drafts on live alerts and still write and sign the final note. Second line samples 10%. Time per alert measured with and without a draft | **Gate 2:** ≥ 15% time saved, no draft error in a final file, analyst score ≥ 7/10, MLRO sign-off |
| **3. Rollout** | 13–16 | 5 Apr – 30 Apr | All level-1 analysts. AI literacy training (Art. 4 AI Act). Monitoring handed over. Runbook | Live in May 2027 |
| **4. Run and improve** | Month 5–12 | May – Dec 2027 | Monthly KPI review. Quarterly prompt and model review with re-test. Decide on n8n Community Edition vs Enterprise | Quarterly review |
| **5. Extend** | Year 2 | 2028 | Candidate extensions after a stable year: periodic KYC review drafts, then sanctions alert drafts (separate DPIA and assessment) | Business case per extension |

**Why 16 weeks and not 4:** the technical build is small (the POC took days). Most of the time goes into what a regulated bank needs before relying on it: data access, the DPIA, testing on real alerts, and a pilot that measures the benefit instead of assuming it.

## 3. KPIs per phase

| Phase | Quality | Efficiency | Adoption | Risk and compliance |
|---|---|---|---|---|
| **0. Discovery** | Success criteria signed off | Data export available | Analysts interviewed (≥ 3) | DPIA started, DPAs signed |
| **1. Prototype** | All 8 checks ≥ 95% on 200 alerts; invented IDs 0 | Cost per draft ≤ €0.01; latency ≤ 15 s | — | DPIA approved; bias test on paired profiles passed |
| **2. Pilot** | 0 draft errors in final files; QA findings ≤ baseline | **Time saved ≥ 15%** (measured) | Analyst score ≥ 7/10; drafts used on ≥ 80% of alerts | MLRO sign-off; rubber-stamp check: ≥ 50% of notes edited |
| **3. Rollout** | Check pass rate ≥ 95% | Backlog stable or falling | 100% of level-1 analysts trained | AI literacy records complete |
| **4. Run** | Monthly pass rate, QA findings, escalation rate vs. baseline | Hours freed per month (target 234 h) | Edit rate, usage rate | Incidents 0; quarterly review done; model version pinned |

**Two KPIs to watch most closely:**
- **Time saved:** the business case depends on it.
- **Edit rate:** a falling edit rate can mean better drafts *or* rubber-stamping, so it is always read together with the QA findings.

## 4. Communication plan

| Audience | What they need to hear | Channel | When | Owner |
|---|---|---|---|---|
| **Chleo (CEO)** | It is not a black box: facts in code, checks on every draft, a human decides, everything is logged. Cost, payback and the stop-loss | 1-page brief, gate decision meetings | Kick-off, Gate 1, Gate 2, quarterly | Consultant / Head of AFC |
| **Level-1 analysts** | The AI drafts and you decide. It takes over the writing, not your job. What the checks mean, known weak spots | Workshop, AI literacy training, pilot feedback sessions | Discovery, before pilot, weekly in pilot | Head of AFC |
| **MLRO** | Reporting stays fully human. Full audit trail per alert. Sign-off at Gate 2 | Working sessions, pilot results | Discovery, each gate | Consultant |
| **DPO / Legal** | DPIA, pseudonymisation, transfers, data subject rights | DPIA review meetings | Discovery, Gate 1 | Consultant / DPO |
| **Second line / internal audit** | QA sampling, logging, change control, AI Act self-assessment | Documentation pack, walkthrough | Gate 1, Gate 2 | Compliance |
| **IT / security** | Architecture, keys, EU endpoints, DORA register, outage fallback | Technical design review | Discovery, Gate 1 | Consultant / IT |
| **Works council (OR)** | Purpose limitation: the decision log is not used to evaluate analysts | Information letter, meeting if requested | Before pilot | HR / Head of AFC |
| **DNB** | Proactive: how AI is used in the Wwft process and how it is controlled | Regular supervisory contact | After Gate 2 | Compliance / MLRO |

## 5. Go-to-market beyond Veldhaven

**The problem is shared.** In 2025, DNB supervised **88 banks and 174 payment and e-money institutions** ([DNB, *Toezicht in beeld 2025–2026*](https://www.dnb.nl/media/24pdf2pu/toezicht-in-beeld-2025-2026.pdf)). All of them are Wwft obliged entities with transaction monitoring and alert reviews, and from 10 July 2027 all face the same EU AML Regulation.

**Target customer (beachhead):** Dutch mid-size and smaller banks, payment institutions and e-money institutions:
- 50 to 500 employees
- their own transaction monitoring system and a small AFC team
- recent supervisory pressure on alert follow-up

The large banks build their own tools or buy large platforms, so they are not the target. *Estimate:* about 60–80 institutions fit, depending on alert volume.

**Competition and positioning.** Several vendors offer AI agents for AML investigations:
- Hawk's agent, which works as an overlay on existing systems ([Hawk](https://hawk.ai/agentic-ai-aml))
- SymphonyAI's Sensa Copilot ([SymphonyAI](https://www.symphonyai.com/resources/blog/financial-services/generative-ai-investigations/))
- Lucinity's Luci ([Lucinity](https://lucinity.com/blog/author/lucinity))

These are mostly part of larger platforms. Our position:

| | Our package | Platform vendors |
|---|---|---|
| Fit | Works on top of the institution's **existing** monitoring system (CSV/API export) | Often tied to the vendor's own platform |
| Transparency | Facts in code + 8 deterministic checks, all open to the client and auditor | Varies; often proprietary |
| Model | Model-agnostic (OpenAI EU, Azure EU, or EU open-weight) | Vendor's choice |
| Compliance pack | AI Act self-assessment, DPIA template, DORA entries included | Usually the client's job |
| Size | Built and priced for 50–500 employees | Built for large institutions |

**Channels:**
1. **Reference case:** Veldhaven results (time saved, QA results), shared with Chleo's consent.
2. **Compliance networks:** Dutch compliance and AML professional networks, NVB working groups on transaction monitoring, and speaking slots on AMLR readiness.
3. **Partners:** small compliance consultancies and transaction monitoring system resellers who lack a GenAI offering.
4. **Content:** LinkedIn posts and short write-ups on "AI in AML without the black box", with my compliance background as the credibility anchor.

**Expansion:** Netherlands (2027–2028) → Belgium and other EU markets (2029), using the AMLR's single rulebook. The same AML rules mean one compliance pack can serve several countries.

## 6. Commercialisation model

**Offer:** a fixed-price **implementation package** (the 16-week plan above), followed by a **managed service** subscription.

| Revenue line | Price (*estimate*) | What the client gets | Our cost to deliver (*estimate*) |
|---|---|---|---|
| Implementation fee | €25,000 one-off | Discovery, integration, prompt and checks, DPIA and AI Act pack, pilot, training | ~€19,500 (30 consultant days) |
| Managed service | €1,500 per month | Hosting and monitoring, quarterly model and prompt re-tests, regulatory updates to the compliance pack, analyst training refresh | ~€820 per month (1 day maintenance, tooling, hosting) |
| LLM usage | Pass-through at cost | API usage (about €1–25 per month) | — |

**Why the client buys:** in the Veldhaven base case the client frees about €10,500 of analyst capacity a month. The service costs €1,500, so the client keeps most of the value, and the package costs less than the €2,270 a month of running Veldhaven's own stack with an n8n Enterprise licence.

**Three-year projection** (*estimates*; the first client is Veldhaven):

| | 2027 | 2028 | 2029 |
|---|---|---|---|
| New clients | 3 | 4 | 5 |
| Clients live at year end | 3 | 7 | 12 |
| Revenue (fees + subscriptions) | €102,000 | €190,000 | €296,000 |
| Delivery cost | €73,300 | €127,300 | €191,200 |
| Productisation investment (multi-client setup, connectors for 2–3 common monitoring systems) | €40,000 | — | — |
| **Net** | **−€11,300** | **€62,700** | **€104,800** |
| Annual recurring revenue at year end | €54,000 | €126,000 | €216,000 |

**Alternative models considered:**
- **Per-alert pricing** (e.g. €0.50 per drafted alert): fits the value, but makes the client's cost unpredictable and rewards more alerts. Rejected.
- **Licence per analyst seat:** simple, but small teams of 3–8 analysts make it a weak revenue base. Possible as an add-on.
- **One-off consulting only:** no recurring revenue, and no one owns the quarterly re-tests that keep the system safe. Rejected.

**Main commercial risks:**
- Large vendors moving down-market.
- Institutions waiting until after the AMLR applies.
- Each client's DPO and second line slowing down sales cycles.

The mitigations are a strong reference case, the ready-made compliance pack (which shortens the DPIA and AI Act work), and the pilot gate that lets clients stop at a capped cost.

## 7. Decisions needed from Veldhaven

1. Approve the **discovery phase and pilot** (budget €23,100 one-off, see `roi_risk_assessment.md`).
2. Appoint a **sponsor** (Head of AFC) and **pilot analysts** (2).
3. Agree that the Veldhaven results may be used as an **anonymised reference case** for other institutions.
4. Choose **n8n Community Edition** for the pilot, with the Enterprise decision at Gate 2.
