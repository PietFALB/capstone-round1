"""
Package each sample alert as one readable "case" for the AI (n8n POC + LangSmith).

Input : data/processed/llm_alert_sample.csv
        data/processed/llm_alert_transactions.csv
        data/synthetic/customer_profiles.csv
Output: data/processed/alert_cases.csv        one row per alert, label-free
        n8n/veldhaven_alert_queue.csv          same, flattened for n8n Data table import
        langsmith/ground_truth.csv             labels, kept apart for evaluation only

The ground-truth label (is_laundering / is_true_positive) is NEVER written into
the case text, so the AI cannot see it.

Usage
    python data_prep/build_alert_cases.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data/processed/llm_alert_sample.csv"
TXNS = ROOT / "data/processed/llm_alert_transactions.csv"
PROFILES = ROOT / "data/synthetic/customer_profiles.csv"
OUT_CSV = ROOT / "data/processed/alert_cases.csv"
OUT_N8N = ROOT / "n8n/veldhaven_alert_queue.csv"
OUT_TRUTH = ROOT / "langsmith/ground_truth.csv"

MAX_TXNS_IN_TEXT = 40

RULES = {
    "R1": "R1 Large transaction (>= EUR 10,000)",
    "R2": "R2 Cash/crypto payment (>= EUR 3,000)",
    "R3": "R3 Fan-out (pays >= 5 different accounts in one day)",
    "R4": "R4 Fan-in (receives from >= 5 different accounts in one day)",
}


def alert_text(a: pd.Series) -> str:
    rules = "; ".join(RULES[r.strip()] for r in a["rules_triggered"].split(","))
    return (f"Alert ID: {a['alert_id']}\n"
            f"Alert date: {a['date']}\n"
            f"Customer reference: {a['customer_ref']}\n"
            f"Rules triggered: {rules}\n"
            f"Number of transactions in alert: {a['n_transactions']}\n"
            f"Total amount in alert (EUR, approx.): {a['total_eur']:,.2f}")


def profile_text(p: pd.Series) -> str:
    return (f"Segment: {p['segment']}\n"
            f"Business activity / occupation: {p['business_activity']}\n"
            f"Customer since: {p['customer_since']}\n"
            f"Risk rating: {p['risk_rating']}\n"
            f"Expected monthly volume (EUR): {p['expected_monthly_volume_eur']:,}\n"
            f"Expected payment formats: {p['expected_payment_formats']}\n"
            f"Expected currencies: {p['expected_currencies']}\n"
            f"Last KYC review: {p['last_kyc_review']} "
            f"(overdue: {'yes' if p['kyc_review_overdue'] else 'no'})\n"
            f"KYC notes: {p['kyc_notes']}")


def dedupe(alert_account: str, t: pd.DataFrame) -> pd.DataFrame:
    """One row per transaction (a transaction can be hit by several rules),
    with direction and counterparty seen from the alerted account."""
    t = (t.groupby("txn_id", as_index=False)
         .agg(timestamp=("timestamp", "first"), from_key=("from_key", "first"),
              to_key=("to_key", "first"), amount_paid=("amount_paid", "first"),
              payment_currency=("payment_currency", "first"),
              amount_eur=("amount_eur", "first"), payment_format=("payment_format", "first"),
              rules=("rule", lambda s: ",".join(sorted(set(s)))))
         .sort_values("timestamp"))
    t["timestamp"] = pd.to_datetime(t["timestamp"])
    t["direction"] = (t["from_key"] == alert_account).map({True: "OUT", False: "IN"})
    t["counterparty"] = t["to_key"].where(t["direction"] == "OUT", t["from_key"]).str.replace("|", "/")
    return t


def transactions_text(alert_account: str, t: pd.DataFrame) -> str:
    t = dedupe(alert_account, t)
    lines = ["ID | Time | Direction | Counterparty account | Amount | Currency | Approx. EUR | Format | Rule(s)"]
    for r in t.head(MAX_TXNS_IN_TEXT).itertuples():
        lines.append(f"T{r.txn_id} | {r.timestamp:%Y-%m-%d %H:%M} | {r.direction} | {r.counterparty} | "
                     f"{r.amount_paid:,.2f} | {r.payment_currency} | {r.amount_eur:,.2f} | "
                     f"{r.payment_format} | {r.rules}")
    if len(t) > MAX_TXNS_IN_TEXT:
        lines.append(f"... {len(t) - MAX_TXNS_IN_TEXT} more transactions not shown")
    return "\n".join(lines)


CURRENCY_CODE = {
    "Euro": "EUR", "US Dollar": "USD", "UK Pound": "GBP", "Swiss Franc": "CHF",
    "Yen": "JPY", "Yuan": "CNY", "Rupee": "INR", "Ruble": "RUB",
    "Australian Dollar": "AUD", "Canadian Dollar": "CAD", "Brazil Real": "BRL",
    "Mexican Peso": "MXN", "Saudi Riyal": "SAR", "Shekel": "ILS", "Bitcoin": "BTC",
}
BUSINESS_DAYS_PER_MONTH = 21
CLUSTER_WINDOW = pd.Timedelta(hours=1)
ROUND_UNIT = 1_000


def ids(frame: pd.DataFrame) -> str:
    return ", ".join(f"T{i}" for i in frame["txn_id"])


def computed_facts_text(alert_account: str, t: pd.DataFrame, p: pd.Series) -> str:
    """Facts calculated in Python so the LLM never has to do arithmetic."""
    t = dedupe(alert_account, t)
    total = t["amount_eur"].sum()
    daily_expected = p["expected_monthly_volume_eur"] / BUSINESS_DAYS_PER_MONTH
    ratio = total / daily_expected if daily_expected else float("nan")
    out_t, in_t = t[t["direction"] == "OUT"], t[t["direction"] == "IN"]

    exp_cur = {c.strip() for c in str(p["expected_currencies"]).split(",")}
    exp_fmt = {f.strip() for f in str(p["expected_payment_formats"]).split(",")}
    t_code = t["payment_currency"].map(CURRENCY_CODE).fillna(t["payment_currency"])
    off_cur = t[~t_code.isin(exp_cur)]
    off_fmt = t[~t["payment_format"].isin(exp_fmt)]

    by_cur = (t.assign(code=t_code).groupby("code")["amount_eur"].agg(["count", "sum"])
              .sort_values("sum", ascending=False))
    by_fmt = t.groupby("payment_format")["amount_eur"].agg(["count", "sum"]).sort_values("sum", ascending=False)

    # Several payments to/from the same counterparty within one hour
    clusters = []
    for cp, g in t.groupby("counterparty"):
        g = g.sort_values("timestamp")
        if len(g) >= 2 and (g["timestamp"].max() - g["timestamp"].min()) <= CLUSTER_WINDOW:
            minutes = int((g["timestamp"].max() - g["timestamp"].min()).total_seconds() // 60)
            clusters.append(f"{cp}: {len(g)} payments within {minutes} min, "
                            f"formats {', '.join(sorted(set(g['payment_format'])))} "
                            f"[{ids(g)}]")

    rnd = t[(t["amount_paid"] >= ROUND_UNIT) & ((t["amount_paid"] % ROUND_UNIT).abs() < 0.005)]
    largest = t.loc[t["amount_eur"].idxmax()]

    if len(out_t) and len(in_t):
        first_in, last_out = in_t["timestamp"].min(), out_t["timestamp"].max()
        passthrough = (f"incoming EUR {in_t['amount_eur'].sum():,.0f} and outgoing "
                       f"EUR {out_t['amount_eur'].sum():,.0f} on the same day; "
                       f"outgoing payments after first incoming payment: "
                       f"{'yes' if last_out > first_in else 'no'}")
    else:
        passthrough = (f"cannot be assessed from this alert: only "
                       f"{'outgoing' if len(out_t) else 'incoming'} transactions included")

    # Unambiguous, positively worded checks (v1-v3 showed the model misreads
    # negations such as "outside expected profile: none")
    cur_used = sorted(set(t_code))
    if len(off_cur):
        off = sorted(set(t_code[off_cur.index]))
        inside = [c for c in cur_used if c not in off]
        currency_check = (f"Currency check: OUTSIDE the expected profile: {', '.join(off)} [{ids(off_cur)}]; "
                          f"inside: {', '.join(inside) or 'none'} (expected: {p['expected_currencies']})")
    else:
        currency_check = (f"Currency check: all currencies used ({', '.join(cur_used)}) are INSIDE "
                          f"the expected profile (expected: {p['expected_currencies']})")
    fmt_used = sorted(set(t["payment_format"]))
    if len(off_fmt):
        off = sorted(set(off_fmt["payment_format"]))
        inside = [f for f in fmt_used if f not in off]
        format_check = (f"Payment format check: OUTSIDE the expected profile: {', '.join(off)} [{ids(off_fmt)}]; "
                        f"inside: {', '.join(inside) or 'none'} (expected: {p['expected_payment_formats']})")
    else:
        format_check = (f"Payment format check: all payment formats used ({', '.join(fmt_used)}) are INSIDE "
                        f"the expected profile (expected: {p['expected_payment_formats']})")

    issue_words = ("incomplete", "expired", "not updated", "overdue", "pending")
    issues = [x.strip() + "." for x in str(p["kyc_notes"]).split(".")
              if any(w in x.lower() for w in issue_words)]
    kyc_flag = bool(p["kyc_review_overdue"]) or bool(issues)
    kyc_check = (f"KYC check: {'ISSUES FOUND' if kyc_flag else 'no issues found'}; "
                 f"review overdue: {'yes' if p['kyc_review_overdue'] else 'no'}; "
                 f"issues noted in KYC file: {' '.join(issues) if issues else 'none'}")

    per_cp = (t.groupby("counterparty")
              .agg(n=("txn_id", "count"), eur=("amount_eur", "sum"),
                   txn_ids=("txn_id", lambda s: ", ".join(f"T{i}" for i in s)))
              .sort_values("eur", ascending=False).head(3))
    counterparties_check = "Counterparties to clarify (largest amounts first): " + "; ".join(
        f"{cp} EUR {r['eur']:,.0f} in {r['n']} txn(s) [{r['txn_ids']}]" for cp, r in per_cp.iterrows())

    lines = [
        f"Transactions in alert: {len(t)} ({len(out_t)} outgoing, {len(in_t)} incoming)",
        f"Total amount in alert: EUR {total:,.0f}",
        f"Expected monthly volume: EUR {p['expected_monthly_volume_eur']:,.0f} "
        f"= about EUR {daily_expected:,.0f} per business day ({BUSINESS_DAYS_PER_MONTH} days)",
        f"Alert-day total compared with an average expected business day: {ratio:.1f}x",
        f"Distinct counterparties: {t['counterparty'].nunique()}",
        "Amount by currency (EUR approx.): " + "; ".join(
            f"{c} {int(r['count'])} txns EUR {r['sum']:,.0f}" for c, r in by_cur.iterrows()),
        "Amount by payment format (EUR approx.): " + "; ".join(
            f"{f} {int(r['count'])} txns EUR {r['sum']:,.0f}" for f, r in by_fmt.iterrows()),
        currency_check,
        format_check,
        "Several payments with the same counterparty within one hour: " + (
            " | ".join(clusters) if clusters else "none"),
        f"Round amounts (exact multiples of {ROUND_UNIT:,} in original currency): " + (
            f"{len(rnd)} [{ids(rnd)}]" if len(rnd) else "none"),
        f"Largest transaction: T{largest['txn_id']} EUR {largest['amount_eur']:,.0f} "
        f"({largest['payment_format']}, {largest['payment_currency']})",
        f"Pass-through (in and out on the same day): {passthrough}",
        kyc_check,
        counterparties_check,
    ]
    return "\n".join(lines)


def main() -> None:
    str_cols = {"account": "string", "bank": "string"}
    sample = pd.read_csv(SAMPLE, dtype=str_cols)
    txns = pd.read_csv(TXNS, dtype={"from_bank": "string", "to_bank": "string",
                                    "from_account": "string", "to_account": "string"})
    profiles = pd.read_csv(PROFILES, dtype={"account": "string"})

    truth = sample[["alert_id", "is_true_positive", "outcome"]]
    sample = sample.drop(columns=["is_true_positive", "outcome"])
    txns = txns.drop(columns=["is_laundering"])

    txns["from_key"] = txns["from_bank"] + "|" + txns["from_account"]
    txns["to_key"] = txns["to_bank"] + "|" + txns["to_account"]

    cases = sample.merge(profiles.drop(columns=["account"]), on="alert_id", validate="1:1")
    rows = []
    for _, a in cases.iterrows():
        t = txns[txns["alert_id"] == a["alert_id"]]
        rows.append({
            "alert_id": a["alert_id"],
            "customer_ref": a["customer_ref"],
            "alert_date": a["date"],
            "rules_triggered": a["rules_triggered"],
            "alert_text": alert_text(a),
            "profile_text": profile_text(a),
            "computed_facts_text": computed_facts_text(a["account"], t, a),
            "transactions_text": transactions_text(a["account"], t),
            "status": "New",
            "ai_draft": "",
            "ai_model": "",
            "drafted_at": "",
            "analyst_decision": "",
        })
    out = pd.DataFrame(rows)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    OUT_N8N.parent.mkdir(parents=True, exist_ok=True)
    OUT_TRUTH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False)
    flat = out.copy()
    # n8n's CSV import is safest without line breaks inside cells:
    # profile/alert lines become "; ", transaction rows become " || "
    for col, sep in [("alert_text", "; "), ("profile_text", "; "),
                     ("computed_facts_text", "; "), ("transactions_text", " || ")]:
        flat[col] = flat[col].str.replace("\n", sep, regex=False)
    flat.to_csv(OUT_N8N, index=False)
    truth.to_csv(OUT_TRUTH, index=False)
    print(f"Wrote {len(out)} cases to {OUT_CSV} and {OUT_N8N}")
    print(f"Wrote ground truth (for evaluation only) to {OUT_TRUTH}")


if __name__ == "__main__":
    main()
