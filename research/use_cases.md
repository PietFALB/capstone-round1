# Use cases for Veldhaven Bank

> Compliance terms (Wwft, DNB, MLRO, KYC, UBO, AFC and others) are explained in the glossary at the end of the main `README.md`.

All three follow one pattern: **the AI does one well-defined drafting job, and a qualified person makes the decision.**

## Use case 1: AML alert triage assistant (core, built in the POC)

| | |
|---|---|
| **Problem** | About 1,500 alerts a month (estimate), roughly 90–95% false positives, and each one needs a written rationale |
| **What the AI does** | It takes the alert, the customer profile and the related transactions, and drafts a structured note: summary of activity, comparison with expected behaviour, red flags checked (found / not found), open questions. Every statement points to a transaction ID |
| **What the human does** | The analyst reviews, edits and **decides** whether to close or escalate. The AI does not propose a decision |
| **AI type** | LLM summarisation and structured generation (no prediction of guilt) |
| **Value** | Less write-up time per alert, more consistent rationales, a full audit trail |
| **Data** | IBM AML transactions plus synthetic customer profiles |
| **Why it fits a medium bank** | No new core systems: it sits next to the existing monitoring tool, can start as an n8n workflow, has a small budget, and the analyst stays in control |

## Use case 2: KYC periodic review checker

| | |
|---|---|
| **Problem** | Periodic reviews of higher-risk customers pile up; files are incomplete |
| **What the AI does** | It checks a customer file against the bank's CDD checklist (UBO identified, source of funds, purpose of the relationship, screening date) and lists the gaps |
| **What the human does** | The KYC analyst requests the missing documents and completes the review |
| **Why it fits** | Same team, same data, same review-first pattern; reuses the use case 1 setup |

## Use case 3: regulatory change digest

| | |
|---|---|
| **Problem** | AMLR applies from July 2027, AMLA keeps publishing guidance, and a small team can't read it all |
| **What the AI does** | It summarises new publications (AMLA, EBA, DNB) into a one-page brief: what changed, who is affected, and the action required |
| **What the human does** | The compliance officer validates and decides on actions |
| **Why it fits** | Very low risk (public documents, no personal data); a quick win to build trust in AI |

## Prioritisation

| Use case | Value | Feasibility in this project | Risk | Priority |
|---|---|---|---|---|
| 1. Alert triage assistant | High | Medium (needs synthetic profiles) | Medium, manageable | **Build first** |
| 2. KYC review checker | Medium–high | Medium | Medium | Round 2 / pilot extension |
| 3. Regulatory digest | Medium | High | Low | Optional quick win |

**Round 1 focus:** use case 1 for the dashboard, the n8n POC and LangSmith. Use cases 2 and 3 show how the approach scales across the AFC team.
