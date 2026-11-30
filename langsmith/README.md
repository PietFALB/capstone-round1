# LangSmith monitoring sample

**Purpose:** show Chleo that the AI is not a black box. Every request, every answer, its duration and its cost are recorded, and every answer is checked automatically.

## What is monitored

**Traces (per AI call):** the full input (alert, customer profile, computed facts, transactions), the full output (the draft), latency, tokens and cost. These come from `wrap_openai` in `run_eval.py`.

**Automatic checks (per draft):** deterministic, meaning Python decides, not another AI, so the checks themselves cannot hallucinate.

| Check | Question it answers | Risk it covers (`research/opportunities_risks.md`) |
|---|---|---|
| `citations_valid` | Does every transaction ID the AI cites exist in this alert? | R1: invented facts |
| `currency_consistent` / `format_consistent` | Does the draft agree with the computed inside/outside-profile check? | R1: invented facts |
| `kyc_consistent` | Does the KYC row match the computed KYC check? | R1 / R3 |
| `no_verdict` | No "suspicious", "legitimate", "explained by", "recommend …"? | R3: AI steering the decision |
| `structure_complete` | All 5 sections + "Decision: [to be completed by analyst]"? | R2: analyst must actively decide |
| `counterparty_named` | Does the draft name the counterparties to clarify? | Usefulness for the analyst |
| `no_etc` | Are all relevant transactions cited, without "etc."? | Auditability |
| `red_flags_yes` (metric) | How many red flags does the draft mark, for real laundering vs false alarms? | Does the draft help the analyst separate the two? |

**Ground truth:** IBM's laundering label is stored in the LangSmith dataset as a *reference* only. The model never sees it, so the test is fair.

## How to run

```bash
pip install -r requirements.txt
cp .env.example .env        # add OPENAI_API_KEY and LANGSMITH_API_KEY

# Online: run a prompt version over the alerts, traced in LangSmith
python langsmith/run_eval.py --prompt v4 --limit 10      # quick test
python langsmith/run_eval.py --prompt v4                  # all 60
python langsmith/run_eval.py --prompt v1                  # baseline, for comparison

# Offline: check drafts exported from the n8n Data table (Download CSV)
python langsmith/run_eval.py --drafts n8n/runs/<export>.csv
```

Results are saved in `langsmith/results/` and shown in LangSmith under *Datasets & Experiments → veldhaven-aml-alert-cases*.

## What it shows

### Online run: prompt v4, gpt-4o-mini, first 10 alerts (30 Nov 2026)

Experiment `prompt-v4-gpt-4o-mini-e1a304d5` in LangSmith (EU), results in `results/online_prompt-v4_gpt-4o-mini.csv`, screenshots in `screenshots/`.

| Check | Pass rate | What failed, and what it means |
|---|---|---|
| `citations_valid` | **100%** | No invented transaction IDs |
| `no_verdict` | **100%** | No verdicts or recommendations |
| `no_etc` | **100%** | |
| `format_consistent` | **100%** | |
| `kyc_consistent` | **100%** | Fixed in v4 (was 25% on the v2/v3 drafts) |
| `currency_consistent` | 90% | 1 flag (A0224020) is a **false alarm of the check itself**: the sentence was about payment formats, not currencies. The check needs refining, a reminder that checks must be tested too |
| `structure_complete` | 80% | 2 drafts put "Decision: [to be completed by analyst]" at the end of the paragraph instead of on its own line. Formatting only; the decision field is still left to the analyst |
| `counterparty_named` | 70% | 3 drafts **copied the instruction text** instead of naming the accounts, despite "do not copy these instructions". The main remaining weakness → v5 idea: let Python write the counterparty question with the accounts already filled in |

**Cost and speed (measured):** A0321502: 2.75K input + 0.70K output tokens = **$0.0008 per alert**, 10.7 s. For 1,500 alerts/month ≈ €1.10.

**Red flags vs ground truth:** drafts marked on average 3.7 red flags for real laundering vs 4.4 for false alarms (10 alerts, only 3 real cases). The red-flag count does **not** separate real from false alerts. That supports the design: the AI gathers facts; the judgement stays with the analyst.

### Progress across versions (A0321502 and A0301292, the two alerts that went wrong earlier)

| | v1 | v2 | v3 | v4 |
|---|---|---|---|---|
| Arithmetic correct | ❌ | ✅ | ✅ | ✅ |
| Invented red flags | ❌ round amounts | ✅ | ✅ | ✅ |
| Currency inside/outside correct | n/a | ❌ A0301292 | ❌ A0301292 | ✅ |
| KYC issues picked up | n/a | ❌ | ❌ | ✅ |
| All 8 checks on A0321502 | n/a | n/a | 4/8 | **8/8** |

### Offline check of the earlier n8n drafts (v2/v3)

`results/offline_drafts_v2_v3_manual_copy.csv`: `citations_valid` 100%, `no_verdict` 100%, `currency_consistent` 50%, `kyc_consistent` 25%. These were the errors that led to v4.

**Conclusion:** the monitoring makes errors visible and measurable. Two of the three error types found in v1–v3 are now at 100%; the remaining weakness (counterparty question) is known, measured, and has a planned fix. Next step: run v1 vs v4 on all 60 alerts for a full comparison.

## Evidence for the instructor

- LangSmith experiment: `prompt-v4-gpt-4o-mini-e1a304d5` (EU workspace; access on request). Screenshots in `langsmith/screenshots/`
- Results CSVs: `langsmith/results/`
