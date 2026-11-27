"""
Generate synthetic Veldhaven customer profiles for the 60-alert sample.

Input : data/processed/llm_alert_sample.csv, data/processed/llm_alert_transactions.csv
Output: data/synthetic/customer_profiles.csv

Design rules
- BLIND TO THE LABEL: the ground-truth columns (is_laundering, is_true_positive,
  outcome) are dropped before anything else happens. Profiles are based only on
  what a bank would know at onboarding plus the observed payment pattern, so the
  profile cannot leak the answer to the AI we test.
- Some profiles match the observed behaviour and some don't. Which ones is decided
  at random (fixed seed), not by the label, so mismatches occur in both true and
  false positives, as in real life.
- No names, no nationality, no protected attributes (see risk R6). Customers are
  referred to by a reference number only (pseudonymised, see risk R4).
- Every row is marked synthetic = True.

Usage
    python data/synthetic/generate_customer_profiles.py
"""

from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

SEED = 2026
ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "data/processed/llm_alert_sample.csv"
TXNS = ROOT / "data/processed/llm_alert_transactions.csv"
OUT = ROOT / "data/synthetic/customer_profiles.csv"

LABEL_COLUMNS = ["is_laundering", "is_true_positive", "outcome"]

FX_LABEL = {
    "Euro": "EUR", "US Dollar": "USD", "UK Pound": "GBP", "Swiss Franc": "CHF",
    "Yen": "JPY", "Yuan": "CNY", "Rupee": "INR", "Ruble": "RUB",
    "Australian Dollar": "AUD", "Canadian Dollar": "CAD", "Brazil Real": "BRL",
    "Mexican Peso": "MXN", "Saudi Riyal": "SAR", "Shekel": "ILS", "Bitcoin": "BTC",
}

# Business activities by observed pattern (what the customer told the bank)
ACTIVITIES = {
    "fan_in": [
        "Property management company collecting rent from tenants",
        "Online marketplace seller receiving payments from buyers",
        "Fitness studio chain collecting monthly memberships",
        "Event organiser receiving ticket payments",
        "Freight forwarder invoicing many small clients",
    ],
    "fan_out": [
        "Wholesale distributor paying multiple suppliers",
        "Construction company paying subcontractors",
        "Payroll bureau paying salaries on behalf of clients",
        "E-commerce retailer paying logistics and marketing providers",
        "Food import/export company paying growers and transporters",
    ],
    "cash": [
        "Restaurant operator with daily cash takings",
        "Second-hand car dealer",
        "Market trader in fresh produce",
        "Car wash and valeting business",
    ],
    "crypto": [
        "Retail customer who declared crypto-asset investments at onboarding",
        "Software consultancy that accepts payment in crypto-assets",
    ],
    "large_corporate": [
        "Commercial real estate holding company",
        "Industrial machinery trader",
        "Commodity trading company",
        "Shipping and chartering company",
    ],
    "large_retail": [
        "Retail customer, self-employed IT consultant",
        "Retail customer, recently sold a residential property",
        "Retail customer, medical specialist with private practice",
        "Retail customer, inherited funds from estate settlement",
    ],
}

SOURCE_OF_FUNDS = {
    "SME": ["revenue from business operations", "shareholder capital and revenue",
            "trade receivables", "bank financing and revenue"],
    "Retail": ["salary and savings", "proceeds of property sale",
               "self-employment income", "inheritance (documented)",
               "investment returns"],
}

EXTRA_NOTES = {
    "SME": [
        "UBO identified and verified.",
        "UBO identified; ID document of UBO expired, renewal requested.",
        "Adverse media screening: no hits.",
        "Previous alert in 2021 closed: activity explained by seasonal sales.",
        "Customer provided invoices for large payments during last review.",
        "Expected activity not updated since onboarding.",
        "Source-of-funds documentation incomplete at last review.",
        "Relationship manager notes customer is expanding into new markets.",
    ],
    "Retail": [
        "ID verified.",
        "ID document expired, renewal requested.",
        "Adverse media screening: no hits.",
        "Previous alert in 2020 closed: one-off payment explained with documents.",
        "Expected activity not updated since onboarding.",
        "Source-of-funds documentation incomplete at last review.",
        "Customer informed the bank in advance about a large expected transfer.",
    ],
}


def features(sample: pd.DataFrame, txns: pd.DataFrame) -> pd.DataFrame:
    t = txns.drop_duplicates(["alert_id", "txn_id"])
    f = (t.groupby("alert_id")
         .agg(n_txn=("txn_id", "nunique"),
              formats=("payment_format", lambda s: sorted(set(s))),
              currencies=("payment_currency", lambda s: sorted(set(s))),
              counterparties=("to_account", "nunique"))
         .reset_index())
    return sample.merge(f, on="alert_id")


def pattern(row) -> str:
    rules = row["rules_triggered"]
    if "R4" in rules:
        return "fan_in"
    if "R3" in rules:
        return "fan_out"
    if row["total_eur"] >= 250_000:
        return "large_corporate"
    if "Bitcoin" in row["formats"]:
        return "crypto"
    if "Cash" in row["formats"]:
        return "cash"
    return "large_retail"


def make_profile(i: int, row, rng: random.Random) -> dict:
    pat = pattern(row)
    activity = rng.choice(ACTIVITIES[pat])
    segment = "Retail" if activity.startswith("Retail") else "SME"

    # Expected activity: matches the observed behaviour or not, at random (not by label)
    matches = rng.random() < 0.6
    observed_month = row["total_eur"] * rng.uniform(3, 8)  # an alert day is busier than average
    expected_volume = observed_month * (rng.uniform(0.8, 1.5) if matches else rng.uniform(0.05, 0.3))
    expected_currencies = ([FX_LABEL.get(c, c) for c in row["currencies"]] if matches
                           else ["EUR"])
    expected_formats = row["formats"] if matches else rng.sample(
        ["ACH", "Wire", "Credit Card", "Cheque"], k=2)

    since = rng.randint(2012, 2021)
    risk = rng.choices(["Low", "Medium", "High"], weights=[0.5, 0.35, 0.15])[0]
    review_interval = {"Low": 5, "Medium": 3, "High": 1}[risk]
    last_review_year = rng.randint(max(since, 2017), 2022)
    overdue = (2022 - last_review_year) > review_interval

    notes = (f"{activity}. Source of funds: {rng.choice(SOURCE_OF_FUNDS[segment])}. "
             + " ".join(rng.sample(EXTRA_NOTES[segment], k=2)))
    if overdue:
        notes += f" Periodic review overdue (last review {last_review_year})."

    return {
        "customer_ref": f"VH-C{i:04d}",
        "alert_id": row["alert_id"],
        "account": row["account"],
        "segment": segment,
        "business_activity": activity,
        "customer_since": since,
        "risk_rating": risk,
        "expected_monthly_volume_eur": int(round(expected_volume, -2)),
        "expected_payment_formats": ", ".join(expected_formats),
        "expected_currencies": ", ".join(expected_currencies),
        "last_kyc_review": last_review_year,
        "kyc_review_overdue": overdue,
        "kyc_notes": notes,
        "synthetic": True,
    }


def main() -> None:
    rng = random.Random(SEED)
    sample = pd.read_csv(SAMPLE).drop(columns=LABEL_COLUMNS, errors="ignore")
    txns = pd.read_csv(TXNS).drop(columns=LABEL_COLUMNS, errors="ignore")
    feats = features(sample, txns)
    profiles = pd.DataFrame([make_profile(i, r, rng)
                             for i, r in enumerate(feats.to_dict("records"), start=1)])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    profiles.to_csv(OUT, index=False)
    print(f"Wrote {len(profiles)} synthetic profiles to {OUT}")
    print(profiles[["segment", "risk_rating"]].value_counts().to_string())


if __name__ == "__main__":
    main()
