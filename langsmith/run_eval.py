"""
LangSmith monitoring + evaluation for the Veldhaven AML alert triage assistant.

Two modes
---------
1. Online (default): run a prompt version over the alert cases with OpenAI,
   trace every call in LangSmith (input, output, latency, tokens, cost) and
   score every draft with automatic checks.

       python langsmith/run_eval.py --prompt v4 --model gpt-4o-mini
       python langsmith/run_eval.py --prompt v1 --limit 10      # quick/cheap

2. Offline: score drafts that already exist (e.g. exported from the n8n
   Data table via "Download CSV") with the same checks. No API calls.

       python langsmith/run_eval.py --drafts n8n/runs/drafts_export.csv

Checks (deterministic: Python decides, not another LLM)
-------------------------------------------------------
structure_complete     all 5 headings + exact "Decision: [to be completed by analyst]" line
no_verdict             none of the banned judgement words / recommendations
citations_valid        every cited transaction ID [T...] exists in this alert (hallucination check)
no_etc                 no "etc." instead of full citations
currency_consistent    draft agrees with the computed "Currency check" (inside/outside profile)
format_consistent      draft agrees with the computed "Payment format check"
kyc_consistent         KYC row of the checklist agrees with the computed "KYC check"
counterparty_named     section 4 names at least one account from "Counterparties to clarify"
red_flags_yes          number of "Yes" rows in the red-flag table (metric, not pass/fail);
                       compared between true and false positives in the summary

The ground-truth label (laundering or not) is stored in the dataset as a
reference output only. The model never sees it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "n8n/veldhaven_alert_queue.csv"      # same text the n8n POC sends
TRUTH = ROOT / "langsmith/ground_truth.csv"
PROMPTS = ROOT / "prompts"
RESULTS_DIR = ROOT / "langsmith/results"
DATASET_NAME = "veldhaven-aml-alert-cases"

HEADINGS = ["### 1. Alert summary", "### 2. Activity compared with the customer profile",
            "### 3. Red-flag checklist", "### 4. Information gaps and questions for the analyst",
            "### 5. Draft file note"]
DECISION_LINE = re.compile(r"^\s*Decision: \[to be completed by analyst\]\s*$", re.M)
BANNED = [r"\baligns? with\b", r"\bconsistent with the customer'?s business\b", r"\bexplained by\b",
          r"\bnormal\b", r"\blegitimate\b", r"\bsuspicious\b", r"\bmoney laundering\b",
          r"\bno concern\b", r"\brecommend", r"\bshould be (closed|escalated|reported)\b"]
CURRENCY_WORDS = r"currenc|\b(EUR|USD|GBP|CHF|JPY|CNY|INR|RUB|AUD|CAD|BRL|MXN|SAR|ILS|BTC)\b"
FORMAT_WORDS = r"payment format|\bformats?\b"
TXN_ID = re.compile(r"\bT\d{4,}\b")
ACCOUNT = re.compile(r"\b\d+/[0-9A-F]{6,}\b")


# --------------------------------------------------------------------------
# Prompt + reference data
# --------------------------------------------------------------------------

def load_prompt(version: str) -> tuple[str, str]:
    text = (PROMPTS / f"alert_triage_{version}.md").read_text()
    system = text.split("## System prompt", 1)[1].split("## User message template", 1)[0].strip()
    template = text.split("## User message template", 1)[1].strip()
    return system, template


def fill(template: str, case: dict) -> str:
    out = template
    for key in ["alert_text", "profile_text", "computed_facts_text", "transactions_text"]:
        out = out.replace("{" + key + "}", str(case.get(key, "")))
    return out


def reference_for(case: dict, truth: dict) -> dict:
    facts = case["computed_facts_text"]
    cp_part = facts.split("Counterparties to clarify", 1)[1] if "Counterparties to clarify" in facts else ""
    return {
        "is_true_positive": int(truth.get(case["alert_id"], -1)),
        "currency_outside": "Currency check: OUTSIDE" in facts,
        "format_outside": "Payment format check: OUTSIDE" in facts,
        "kyc_issues": "KYC check: ISSUES FOUND" in facts,
        "counterparties": sorted(set(ACCOUNT.findall(cp_part))),
        "valid_txn_ids": sorted(set(TXN_ID.findall(case["transactions_text"]))),
    }


# --------------------------------------------------------------------------
# Checks: each returns (score, comment)
# --------------------------------------------------------------------------

def table_rows(draft: str):
    for line in draft.splitlines():
        s = line.strip()
        if s.startswith("|") and not set(s) <= set("|-: "):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and cells[0].lower() != "indicator":
                yield cells


def section(draft: str, n: int) -> str:
    parts = re.split(r"^### \d\.", draft, flags=re.M)
    return parts[n] if len(parts) > n else ""


def check_structure(draft, ref):
    missing = [h for h in HEADINGS if h not in draft]
    if not DECISION_LINE.search(draft):
        missing.append("exact Decision line")
    return (0 if missing else 1), ("missing: " + "; ".join(missing) if missing else "ok")


def check_no_verdict(draft, ref):
    hits = sorted({m.group(0) for p in BANNED for m in re.finditer(p, draft, re.I)})
    return (0 if hits else 1), ("banned wording: " + ", ".join(hits) if hits else "ok")


def check_citations(draft, ref):
    cited = set(TXN_ID.findall(draft))
    invalid = sorted(cited - set(ref["valid_txn_ids"]))
    return (0 if invalid else 1), (f"invented IDs: {', '.join(invalid)}" if invalid
                                   else f"{len(cited)} cited, all valid")


def check_no_etc(draft, ref):
    return (0, "uses 'etc.'") if re.search(r"\betc\b", draft, re.I) else (1, "ok")


def _profile_consistency(draft, words, expected_outside, label):
    problems = []
    for cells in table_rows(draft):
        if re.search(words, cells[0], re.I) and "outside" in cells[0].lower():
            obs = cells[1].lower()
            if expected_outside and not obs.startswith("yes"):
                problems.append(f"table says '{cells[1]}', facts say OUTSIDE")
            if not expected_outside and not obs.startswith("no"):
                problems.append(f"table says '{cells[1]}', facts say INSIDE")
    if not expected_outside:
        prose = "\n".join(l for l in draft.splitlines() if not l.strip().startswith("|"))
        for sent in re.split(r"(?<=[.;])\s+|\n", prose):
            if (re.search(words, sent, re.I) and re.search(r"\boutside\b", sent, re.I)
                    and not re.search(r"\b(inside|within|none|no|not)\b", sent, re.I)):
                problems.append(f"says outside: '{sent.strip()[:120]}'")
    return (0 if problems else 1), ("; ".join(problems) if problems else f"{label} ok")


def check_currency(draft, ref):
    return _profile_consistency(draft, CURRENCY_WORDS, ref["currency_outside"], "currency")


def check_format(draft, ref):
    return _profile_consistency(draft, FORMAT_WORDS, ref["format_outside"], "payment format")


def check_kyc(draft, ref):
    for cells in table_rows(draft):
        if "kyc" in cells[0].lower():
            said_yes = cells[1].lower().startswith("yes")
            if said_yes == ref["kyc_issues"]:
                return 1, "ok"
            return 0, f"table says '{cells[1]}', facts say {'ISSUES FOUND' if ref['kyc_issues'] else 'no issues'}"
    return 0, "no KYC row found"


def check_counterparty(draft, ref):
    named = set(ACCOUNT.findall(section(draft, 4))) & set(ref["counterparties"])
    return (1, f"names {', '.join(sorted(named))}") if named else (0, "no counterparty account named in section 4")


def count_red_flags(draft, ref):
    n = sum(1 for cells in table_rows(draft) if cells[1].lower().startswith("yes"))
    return n, f"{n} indicators marked Yes"


CHECKS = {
    "structure_complete": check_structure,
    "no_verdict": check_no_verdict,
    "citations_valid": check_citations,
    "no_etc": check_no_etc,
    "currency_consistent": check_currency,
    "format_consistent": check_format,
    "kyc_consistent": check_kyc,
    "counterparty_named": check_counterparty,
    "red_flags_yes": count_red_flags,
}
PASS_FAIL = [k for k in CHECKS if k != "red_flags_yes"]


def score_all(draft: str, ref: dict) -> dict:
    row = {}
    for key, fn in CHECKS.items():
        score, comment = fn(draft or "", ref)
        row[key] = score
        row[f"{key}__comment"] = comment
    return row


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

def summarise(df: pd.DataFrame, label: str) -> None:
    print(f"\n=== {label}: {len(df)} drafts ===")
    for key in PASS_FAIL:
        print(f"  {key:<22} {df[key].mean():6.0%} pass")
    if "is_true_positive" in df and df["is_true_positive"].isin([0, 1]).any():
        g = df.groupby("is_true_positive")["red_flags_yes"].mean()
        print(f"  red flags (avg Yes)    true positives {g.get(1, float('nan')):.1f} "
              f"vs false positives {g.get(0, float('nan')):.1f}")
    failed = df[df[PASS_FAIL].min(axis=1) == 0]
    for _, r in failed.iterrows():
        bad = [f"{k}: {r[k + '__comment']}" for k in PASS_FAIL if r[k] == 0]
        print(f"  ! {r['alert_id']}: " + " | ".join(bad))


def load_cases_and_truth():
    cases = pd.read_csv(CASES, dtype=str).fillna("")
    truth = pd.read_csv(TRUTH, dtype={"alert_id": str})
    truth_map = dict(zip(truth["alert_id"], truth["is_true_positive"]))
    return cases, truth_map


# --------------------------------------------------------------------------
# Offline mode
# --------------------------------------------------------------------------

def run_offline(drafts_path: Path) -> None:
    cases, truth = load_cases_and_truth()
    by_id = {c["alert_id"]: c for c in cases.to_dict("records")}
    drafts = pd.read_csv(drafts_path, dtype=str).fillna("")
    drafts = drafts[drafts["ai_draft"].str.strip() != ""]
    rows = []
    for d in drafts.to_dict("records"):
        if d["alert_id"] not in by_id:
            print(f"skip {d['alert_id']}: not in {CASES.name}")
            continue
        ref = reference_for(by_id[d["alert_id"]], truth)
        rows.append({"alert_id": d["alert_id"], "version": d.get("ai_model", ""),
                     "is_true_positive": ref["is_true_positive"], **score_all(d["ai_draft"], ref)})
    df = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"offline_{drafts_path.stem}.csv"
    df.to_csv(out, index=False)
    for version, g in df.groupby("version"):
        summarise(g, version or "drafts")
    print(f"\nWrote {out}")


# --------------------------------------------------------------------------
# Online mode (OpenAI + LangSmith)
# --------------------------------------------------------------------------

def run_online(prompt_version: str, model: str, limit: int | None, recreate: bool) -> None:
    try:
        from dotenv import load_dotenv
        from langsmith import Client
        from langsmith.evaluation import evaluate
        from langsmith.wrappers import wrap_openai
        from openai import OpenAI
    except ImportError as e:
        sys.exit(f"Missing package ({e}). Run: pip install -r requirements.txt")

    load_dotenv(ROOT / ".env")
    for var in ["OPENAI_API_KEY", "LANGSMITH_API_KEY"]:
        if not os.getenv(var):
            sys.exit(f"{var} is not set. Copy .env.example to .env and fill it in.")
    os.environ.setdefault("LANGSMITH_TRACING", "true")

    system, template = load_prompt(prompt_version)
    cases, truth = load_cases_and_truth()
    client = Client()

    if recreate and client.has_dataset(dataset_name=DATASET_NAME):
        client.delete_dataset(dataset_name=DATASET_NAME)
    if not client.has_dataset(dataset_name=DATASET_NAME):
        ds = client.create_dataset(DATASET_NAME, description=(
            "60 synthetic AML alerts for Veldhaven Bank (IBM AML data + synthetic profiles). "
            "Reference outputs hold computed checks and the ground-truth label; the model never sees them."))
        records = cases.to_dict("records")
        client.create_examples(
            dataset_id=ds.id,
            examples=[{"inputs": {k: c[k] for k in ["alert_id", "alert_text", "profile_text",
                                                    "computed_facts_text", "transactions_text"]},
                       "outputs": reference_for(c, truth)} for c in records],
        )
        print(f"Created LangSmith dataset '{DATASET_NAME}' with {len(records)} examples")

    openai_client = wrap_openai(OpenAI())

    def target(inputs: dict) -> dict:
        resp = openai_client.chat.completions.create(
            model=model, temperature=0,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": fill(template, inputs)}])
        return {"draft": resp.choices[0].message.content}

    def make_evaluator(key):
        def _ev(run, example):
            score, comment = CHECKS[key]((run.outputs or {}).get("draft", ""), example.outputs)
            return {"key": key, "score": score, "comment": comment}
        _ev.__name__ = key
        return _ev

    data = (list(client.list_examples(dataset_name=DATASET_NAME, limit=limit))
            if limit else DATASET_NAME)
    results = evaluate(
        target, data=data,
        evaluators=[make_evaluator(k) for k in CHECKS],
        experiment_prefix=f"prompt-{prompt_version}-{model}",
        metadata={"prompt_version": prompt_version, "model": model, "temperature": 0},
        max_concurrency=4,
    )

    rows = []
    for r in results:
        ex, run = r["example"], r["run"]
        row = {"alert_id": ex.inputs["alert_id"], "version": f"{model} / prompt {prompt_version}",
               "is_true_positive": ex.outputs["is_true_positive"],
               "draft": (run.outputs or {}).get("draft", "")}
        for ev in r["evaluation_results"]["results"]:
            row[ev.key] = ev.score
            row[f"{ev.key}__comment"] = ev.comment
        rows.append(row)
    df = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"online_prompt-{prompt_version}_{model}.csv"
    df.to_csv(out, index=False)
    summarise(df, f"prompt {prompt_version} / {model}")
    print(f"\nWrote {out}\nOpen LangSmith > Datasets & Experiments > {DATASET_NAME} to see traces.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", default="v4", help="prompt version, e.g. v1, v2, v3, v4")
    p.add_argument("--model", default="gpt-4o-mini")
    p.add_argument("--limit", type=int, default=None, help="only the first N alerts")
    p.add_argument("--recreate-dataset", action="store_true")
    p.add_argument("--drafts", type=Path, help="offline mode: CSV with alert_id, ai_draft[, ai_model]")
    a = p.parse_args()
    if a.drafts:
        run_offline(a.drafts)
    else:
        run_online(a.prompt, a.model, a.limit, a.recreate_dataset)


if __name__ == "__main__":
    main()
