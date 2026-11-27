"""
Build Tableau-ready files from the IBM AML synthetic dataset (HI-Small).

What it does
1. Loads HI-Small_Trans.csv (about 5M synthetic transactions with an "Is Laundering" label).
2. Converts amounts to EUR (approximate fixed rates, see FX_TO_EUR).
3. Runs 4 simple, rule-based monitoring scenarios, similar to what a
   mid-size bank's transaction monitoring system does.
4. Groups rule hits into alerts per account per day (one alert = one account-day).
5. Uses the ground-truth label to measure how many alerts are false positives
   and how much laundering the rules miss.
6. Writes CSVs to data/processed/ for Tableau, plus a small alert sample
   for the n8n POC and LangSmith.

Usage
    python data_prep/build_dashboard_data.py --input data/raw/HI-Small_Trans.csv

All data is synthetic (IBM multi-agent simulation). No real persons.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------
# Assumptions (documented in dashboard/dashboard_documentation.md)
# --------------------------------------------------------------------------

# Approximate EUR rates, around September 2022 (the period the data simulates).
# Used only to apply one threshold across currencies; precision is not needed.
FX_TO_EUR = {
    "Euro": 1.0,
    "US Dollar": 1.0,
    "UK Pound": 1.15,
    "Swiss Franc": 1.03,
    "Yen": 0.0070,
    "Yuan": 0.14,
    "Rupee": 0.0125,
    "Ruble": 0.017,
    "Australian Dollar": 0.67,
    "Canadian Dollar": 0.75,
    "Brazil Real": 0.19,
    "Mexican Peso": 0.050,
    "Saudi Riyal": 0.27,
    "Shekel": 0.29,
    "Bitcoin": 19500.0,
}

# Monitoring rule thresholds (deliberately simple; tune with CLI flags)
LARGE_AMOUNT_EUR = 10_000          # R1: single large transaction
HIGH_RISK_FORMATS = ["Cash", "Bitcoin"]
HIGH_RISK_MIN_EUR = 3_000          # R2: cash/crypto above this amount
FAN_OUT_MIN_RECEIVERS = 5          # R3: one sender pays >= N different accounts in one day
FAN_IN_MIN_SENDERS = 5             # R4: one account receives from >= N different accounts in one day

# Workload assumptions for the dashboard (estimates, validated in pilot).
# The IBM data simulates thousands of banks, so absolute alert counts are not
# Veldhaven's. We apply the measured false-positive rate to Veldhaven's
# estimated alert volume instead (see research/sector_research.md, 2.7).
MINUTES_PER_ALERT = 37.5           # midpoint of 30-45 min level-1 review
VELDHAVEN_ALERTS_PER_MONTH = 1_500 # estimate
ANALYST_COST_PER_HOUR_EUR = 45     # estimate, loaded cost

RULE_LABELS = {
    "R1": "R1 Large transaction (>= EUR {:,.0f})",
    "R2": "R2 Cash/crypto (>= EUR {:,.0f})",
    "R3": "R3 Fan-out (>= {} receivers/day)",
    "R4": "R4 Fan-in (>= {} senders/day)",
}

EXPECTED_COLUMNS = [
    "Timestamp", "From Bank", "Account", "To Bank", "Account.1",
    "Amount Received", "Receiving Currency", "Amount Paid",
    "Payment Currency", "Payment Format", "Is Laundering",
]


def load(path: Path, nrows: int | None = None) -> pd.DataFrame:
    print(f"Loading {path} ..." + (f" (first {nrows:,} rows)" if nrows else ""))
    df = pd.read_csv(path, nrows=nrows, dtype={"From Bank": "string", "To Bank": "string",
                                   "Account": "string", "Account.1": "string",
                                   "Receiving Currency": "category",
                                   "Payment Currency": "category",
                                   "Payment Format": "category",
                                   "Is Laundering": "int8"})
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing:
        sys.exit(f"Unexpected file layout, missing columns: {missing}\n"
                 f"Found: {list(df.columns)}")

    df = df.rename(columns={
        "From Bank": "from_bank", "Account": "from_account",
        "To Bank": "to_bank", "Account.1": "to_account",
        "Amount Received": "amount_received", "Receiving Currency": "receiving_currency",
        "Amount Paid": "amount_paid", "Payment Currency": "payment_currency",
        "Payment Format": "payment_format", "Is Laundering": "is_laundering",
    })
    df["timestamp"] = pd.to_datetime(df["Timestamp"], format="%Y/%m/%d %H:%M")
    df = df.drop(columns="Timestamp")
    df["date"] = df["timestamp"].dt.normalize()

    # Unique account keys (account IDs are only unique within a bank)
    df["sender"] = df["from_bank"] + "|" + df["from_account"]
    df["receiver"] = df["to_bank"] + "|" + df["to_account"]

    rate = df["payment_currency"].astype("string").map(FX_TO_EUR)
    unknown = df.loc[rate.isna(), "payment_currency"].unique().tolist()
    if unknown:
        print(f"WARNING: no FX rate for {unknown}; those rows get amount_eur = NaN")
    df["amount_eur"] = (df["amount_paid"] * rate).round(2)
    df["txn_id"] = range(1, len(df) + 1)
    print(f"Loaded {len(df):,} transactions, "
          f"{int(df['is_laundering'].sum()):,} labelled as laundering "
          f"({df['is_laundering'].mean():.3%}).")
    return df


def apply_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Return long table: one row per (rule, alerted account, date, transaction)."""
    external = df[df["sender"] != df["receiver"]]  # skip own-account transfers
    hits = []

    r1 = external[external["amount_eur"] >= LARGE_AMOUNT_EUR]
    hits.append(r1.assign(rule="R1", account=r1["sender"]))

    r2 = external[external["payment_format"].isin(HIGH_RISK_FORMATS)
                  & (external["amount_eur"] >= HIGH_RISK_MIN_EUR)]
    hits.append(r2.assign(rule="R2", account=r2["sender"]))

    n_recv = external.groupby(["sender", "date"])["receiver"].transform("nunique")
    r3 = external[n_recv >= FAN_OUT_MIN_RECEIVERS]
    hits.append(r3.assign(rule="R3", account=r3["sender"]))

    n_send = external.groupby(["receiver", "date"])["sender"].transform("nunique")
    r4 = external[n_send >= FAN_IN_MIN_SENDERS]
    hits.append(r4.assign(rule="R4", account=r4["receiver"]))

    cols = ["rule", "account", "date", "txn_id", "amount_eur", "is_laundering"]
    return pd.concat([h[cols] for h in hits], ignore_index=True)


def build_alerts(hits: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One alert per account per day. True positive = any triggering txn is laundering."""
    alert_keys = hits[["account", "date"]].drop_duplicates().sort_values(["date", "account"])
    alert_keys["alert_id"] = [f"A{i:07d}" for i in range(1, len(alert_keys) + 1)]
    hits = hits.merge(alert_keys, on=["account", "date"])

    alerts = (hits.groupby(["alert_id", "account", "date"])
              .agg(rules_triggered=("rule", lambda s: ", ".join(sorted(s.unique()))),
                   n_rules=("rule", "nunique"),
                   n_transactions=("txn_id", "nunique"),
                   is_true_positive=("is_laundering", "max"))
              .reset_index())
    # amount without double counting transactions hit by several rules
    amt = (hits.drop_duplicates(["alert_id", "txn_id"])
           .groupby("alert_id")["amount_eur"].sum().round(2).rename("total_eur"))
    alerts = alerts.merge(amt, on="alert_id")
    alerts["bank"] = alerts["account"].str.split("|").str[0]
    alerts["outcome"] = alerts["is_true_positive"].map({1: "True positive", 0: "False positive"})
    return alerts, hits


def rule_summary(hits: pd.DataFrame) -> pd.DataFrame:
    per_rule_alert = (hits.groupby(["rule", "alert_id"])["is_laundering"].max().reset_index())
    s = (per_rule_alert.groupby("rule")
         .agg(alerts=("alert_id", "count"), true_positives=("is_laundering", "sum"))
         .reset_index())
    s["false_positives"] = s["alerts"] - s["true_positives"]
    s["false_positive_rate"] = (s["false_positives"] / s["alerts"]).round(4)
    s["rule_label"] = s["rule"].map(_rule_labels())
    return s


def _rule_labels() -> dict:
    return {
        "R1": RULE_LABELS["R1"].format(LARGE_AMOUNT_EUR),
        "R2": RULE_LABELS["R2"].format(HIGH_RISK_MIN_EUR),
        "R3": RULE_LABELS["R3"].format(FAN_OUT_MIN_RECEIVERS),
        "R4": RULE_LABELS["R4"].format(FAN_IN_MIN_SENDERS),
    }


def kpis(df: pd.DataFrame, alerts: pd.DataFrame, hits: pd.DataFrame) -> pd.DataFrame:
    laundering_ids = set(df.loc[df["is_laundering"] == 1, "txn_id"])
    covered = laundering_ids & set(hits["txn_id"])
    n_alerts = len(alerts)
    fp = int((alerts["is_true_positive"] == 0).sum())
    fp_rate = fp / n_alerts if n_alerts else 0.0
    vh_hours = VELDHAVEN_ALERTS_PER_MONTH * MINUTES_PER_ALERT / 60
    vh_fp_hours = vh_hours * fp_rate
    rows = [
        ("Transactions analysed", len(df)),
        ("Laundering transactions (ground truth)", len(laundering_ids)),
        ("Alerts generated (account-days)", n_alerts),
        ("False-positive alerts", fp),
        ("False-positive rate", round(fp / n_alerts, 4) if n_alerts else None),
        ("Laundering transactions caught by any rule", len(covered)),
        ("Detection rate (share of laundering caught)",
         round(len(covered) / len(laundering_ids), 4) if laundering_ids else None),
        ("Assumed minutes per alert (estimate)", MINUTES_PER_ALERT),
        ("Veldhaven: alerts per month (estimate)", VELDHAVEN_ALERTS_PER_MONTH),
        ("Veldhaven: analyst hours per month on alerts", round(vh_hours, 1)),
        ("Veldhaven: analyst hours per month on false positives", round(vh_fp_hours, 1)),
        ("Veldhaven: FTE on false positives (140 h/month per FTE)", round(vh_fp_hours / 140, 1)),
        ("Veldhaven: monthly cost of false-positive review (EUR)",
         round(vh_fp_hours * ANALYST_COST_PER_HOUR_EUR)),
    ]
    return pd.DataFrame(rows, columns=["metric", "value"])


def daily_volume(df: pd.DataFrame) -> pd.DataFrame:
    return (df.groupby(["date", "payment_format"], observed=True)
            .agg(transactions=("txn_id", "count"),
                 total_eur=("amount_eur", "sum"),
                 laundering_transactions=("is_laundering", "sum"))
            .reset_index()
            .assign(total_eur=lambda d: d["total_eur"].round(2)))


def llm_sample(df: pd.DataFrame, alerts: pd.DataFrame, hits: pd.DataFrame,
               n: int, seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Small mixed sample of alerts (about 25% true positives) for n8n / LangSmith."""
    n_tp = max(1, n // 4)
    tp = alerts[alerts["is_true_positive"] == 1]
    fp = alerts[alerts["is_true_positive"] == 0]
    sample = pd.concat([
        tp.sample(min(n_tp, len(tp)), random_state=seed),
        fp.sample(min(n - min(n_tp, len(tp)), len(fp)), random_state=seed),
    ]).sample(frac=1, random_state=seed)

    ids = hits[hits["alert_id"].isin(sample["alert_id"])][["alert_id", "rule", "txn_id"]]
    txns = ids.merge(df, on="txn_id")
    txns = txns[["alert_id", "rule", "txn_id", "timestamp", "from_bank", "from_account",
                 "to_bank", "to_account", "amount_paid", "payment_currency", "amount_eur",
                 "payment_format", "is_laundering"]].sort_values(["alert_id", "timestamp"])
    return sample, txns


def main() -> None:
    global LARGE_AMOUNT_EUR, HIGH_RISK_MIN_EUR, FAN_OUT_MIN_RECEIVERS, FAN_IN_MIN_SENDERS

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", type=Path, default=Path("data/raw/HI-Small_Trans.csv"))
    p.add_argument("--output", type=Path, default=Path("data/processed"))
    p.add_argument("--sample-alerts", type=int, default=60, help="alerts in the LLM sample")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--nrows", type=int, default=None,
                   help="only read the first N rows (quick test, e.g. 500000)")
    p.add_argument("--large-amount", type=float, default=LARGE_AMOUNT_EUR)
    p.add_argument("--high-risk-min", type=float, default=HIGH_RISK_MIN_EUR)
    p.add_argument("--fan-out", type=int, default=FAN_OUT_MIN_RECEIVERS)
    p.add_argument("--fan-in", type=int, default=FAN_IN_MIN_SENDERS)
    a = p.parse_args()

    if not a.input.exists():
        sys.exit(f"Input not found: {a.input}\nDownload HI-Small_Trans.csv from Kaggle "
                 "into data/raw/ (see data/README.md).")

    LARGE_AMOUNT_EUR, HIGH_RISK_MIN_EUR = a.large_amount, a.high_risk_min
    FAN_OUT_MIN_RECEIVERS, FAN_IN_MIN_SENDERS = a.fan_out, a.fan_in

    df = load(a.input, a.nrows)
    hits = apply_rules(df)
    if hits.empty:
        sys.exit("No rule hits: check thresholds.")
    alerts, hits = build_alerts(hits)

    a.output.mkdir(parents=True, exist_ok=True)
    outputs = {
        "kpi_summary.csv": kpis(df, alerts, hits),
        "rule_summary.csv": rule_summary(hits),
        "alerts.csv": alerts,
        "alert_rule_hits.csv": hits[["alert_id", "rule"]].drop_duplicates()
                                 .assign(rule_label=lambda d: d["rule"].map(_rule_labels())),
        "daily_volume.csv": daily_volume(df),
    }
    sample, sample_txns = llm_sample(df, alerts, hits, a.sample_alerts, a.seed)
    outputs["llm_alert_sample.csv"] = sample
    outputs["llm_alert_transactions.csv"] = sample_txns

    for name, frame in outputs.items():
        frame.to_csv(a.output / name, index=False)
        print(f"  wrote {a.output / name}  ({len(frame):,} rows)")

    print("\nKPI summary")
    print(outputs["kpi_summary.csv"].to_string(index=False))
    print("\nPer rule")
    print(outputs["rule_summary.csv"][["rule_label", "alerts", "true_positives",
                                       "false_positive_rate"]].to_string(index=False))


if __name__ == "__main__":
    main()
