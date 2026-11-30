# Opportunities and risks: AI in Veldhaven's AML function

> Compliance terms (Wwft, DNB, MLRO, KYC, UBO, AFC and others) are explained in the glossary at the end of the main `README.md`.

## Opportunities

| # | Opportunity | Who benefits | Why it matters at a medium bank |
|---|---|---|---|
| O1 | **Faster level-1 alert review:** the AI gathers context and drafts the rationale | Analysts, Head of AFC | Same Wwft workload with a small team; the backlog is the main operational risk |
| O2 | **Consistent, auditable rationales:** every alert gets the same structure (facts, red flags checked, conclusion, open questions) | MLRO, DNB, internal audit | DNB fines cite closures that weren't properly justified (CCV, bunq) |
| O3 | **Analysts spend time on the alerts that matter:** less writing on clear false positives, more investigation of real red flags | Analysts, MLRO | Better detection, not just faster closure |
| O4 | **Faster periodic KYC reviews:** the AI checks a file against the checklist and flags gaps | KYC team | Periodic reviews pile up just like alerts |
| O5 | **Readiness for regulatory change:** summaries of AMLR / AMLA guidance for the team | Compliance, Chleo | AMLR applies from July 2027 |
| O6 | **Transparency as a selling point:** every AI step logged (LangSmith), so the "black box" becomes an audit trail | Chleo, DNB | Answers the CEO's fear and the regulator's explainability expectation |

## Risks

| # | Risk | Area | Likelihood | Impact | Mitigation |
|---|---|---|---|---|---|
| R1 | **AI invents facts** (a transaction or counterparty that isn't in the data) | Technical / regulatory | Medium | High | The prompt allows only the data provided; every claim cites a transaction ID; the analyst checks; test set with ground truth |
| R2 | **Analysts rubber-stamp the AI draft** (automation bias) | Operational | High | High | The analyst must edit or confirm each section; random second-line QA sampling; training (AI Act Art. 4 AI literacy) |
| R3 | **A true laundering alert gets a convincing "not suspicious" draft** | Regulatory | Low–medium | Very high | The AI never proposes "close"; it lists red flags found and not found; high-risk customers always go to full manual review |
| R4 | **Personal and criminal-offence data sent to a US LLM provider** | Legal (GDPR) | High if unmanaged | High | DPA with the provider, EU data region, pseudonymise names and IBANs before the call, data minimisation; DPIA |
| R5 | **Tipping-off / confidentiality breach** (Wwft prohibits disclosing that a report is being considered) | Legal | Low | Very high | No customer-facing output; access restricted to AFC; logs protected |
| R6 | **Bias:** drafts treat customers differently by nationality or name | Ethical | Medium | High | No protected attributes in the input; bias test on paired profiles; monitoring |
| R7 | **Provider outage or model change** | Technical | Medium | Medium | Manual process stays as fallback; pinned model version; regression tests before upgrades |
| R8 | **DNB questions reliance on a vendor LLM** (outsourcing, explainability) | Regulatory | Medium | Medium | Human decision stays with the analyst; documented model governance; outsourcing register |

## Deliberately out of scope

- **Credit scoring or creditworthiness decisions:** listed as high-risk in Annex III of the EU AI Act.
- **AI deciding to close, escalate or report an alert:** the analyst and MLRO decide; the AI only drafts.
- **AI filing reports with the FIU (FIU-Nederland):** stays fully human.
- **Customer-facing chat about investigations:** tipping-off risk.
- **Sanctions screening (for now):** a separate process under the Sanctiewet with its own systems; our dataset has no names or countries to screen. It's a candidate extension after the pilot (see `sector_research.md` §2.5).

> Saying clearly what the AI must *not* do is what makes it acceptable to a CEO who fears a black box and to a regulator who expects human judgement.
