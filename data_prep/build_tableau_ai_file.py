"""
Build the data file for dashboard 2 ("What the AI draft can and cannot do").

Input : langsmith/results/offline_n8n_run_v4.csv  (10 n8n drafts, prompt v4, scored with all 8 checks)
Output: dashboard/tableau_ai_results.csv

Same long format as tableau_dashboard_data.csv (chart, category, series, value, label, sort, note).
Charts:
  "Check pass rate"      one row per check: share of the 10 drafts that passed
  "Red flags per alert"  one row per alert: number of red-flag indicators the draft marked Yes,
                         split by the hidden ground truth (real laundering vs false positive)

Usage
    python data_prep/build_tableau_ai_file.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "langsmith/results/offline_n8n_run_v4.csv"
OUT = ROOT / "dashboard/tableau_ai_results.csv"

CHECKS = [
    ("citations_valid", "No invented transactions"),
    ("no_verdict", "No verdict or recommendation"),
    ("structure_complete", "Complete structure + decision line"),
    ("format_consistent", "Payment formats match the facts"),
    ("kyc_consistent", "KYC status matches the facts"),
    ("currency_consistent", "Currencies match the facts"),
    ("no_etc", "All evidence listed (no 'etc.')"),
    ("counterparty_named", "Counterparty to clarify is named"),
]


def main() -> None:
    r = pd.read_csv(SRC)
    n = len(r)
    rows = []
    for i, (col, name) in enumerate(CHECKS, 1):
        rate = r[col].mean()
        rows.append({"chart": "Check pass rate", "category": name, "series": "Pass rate", "value": rate,
                     "label": f"{rate:.0%}", "sort": i,
                     "note": f"{int(r[col].sum())} of {n} drafts passed (check: {col})"})
    for x in r.itertuples():
        outcome = "Real laundering" if x.is_true_positive == 1 else "False positive"
        rows.append({"chart": "Red flags per alert", "category": x.alert_id, "series": outcome,
                     "value": x.red_flags_yes, "label": str(x.red_flags_yes),
                     "sort": 1 if x.is_true_positive == 1 else 2,
                     "note": f"{x.red_flags_yes} of 9 red-flag indicators marked Yes"})
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    avg = r.groupby("is_true_positive")["red_flags_yes"].mean()
    print(f"Wrote {len(out)} rows to {OUT}")
    print(f"avg red flags: real laundering {avg.get(1, 0):.1f} vs false positives {avg.get(0, 0):.1f}")


if __name__ == "__main__":
    main()
