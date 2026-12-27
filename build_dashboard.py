"""Pack the loans and the SQL results into template.html and write dashboard.html."""
import base64
import json
from pathlib import Path

import pandas as pd

TYPES = {"u8": "u1", "u16": "<u2", "u32": "<u4", "f32": "<f4", "f64": "<f8"}


def pack(series, kind):
    numbers = series.round() if kind.startswith("u") else series
    return [kind, base64.b64encode(numbers.to_numpy().astype(TYPES[kind]).tobytes()).decode()]


loans = pd.read_csv("data/loans_clean.csv").query("in_policy == 1")
purpose, home = loans["purpose"].astype("category"), loans["home"].astype("category")
month = loans["issue_month"].str[-2:].astype(int)
flags = pd.read_csv("results/flag_count.csv")
data = {
    "columns": {
        "quarter": pack((loans["issue_year"] - 2007) * 4 + (month - 1) // 3, "u8"),
        "long": pack(loans["term_months"] == 60, "u8"),
        "bad": pack(loans["defaulted"], "u8"),
        "grade": pack(loans["grade"].map("ABCDEFG".index), "u8"),
        "purpose": pack(purpose.cat.codes, "u8"),
        "home": pack(home.cat.codes, "u8"),
        "inquiries": pack(loans["inquiries_6m"], "u8"),
        "records": pack(loans["public_records"], "u8"),
        "months": pack(loans["months_paid"], "u8"),
        "util": pack(loans["card_utilisation"].fillna(0) * 10, "u16"),
        "dti": pack(loans["dti"] * 100, "u16"),
        "amount": pack(loans["amount"], "u16"),
        "payment": pack(loans["monthly_payment"] * 100, "u32"),
        "income": pack(loans["annual_income"], "f64"),
        "principal": pack(loans["principal_repaid"], "f32"),
        "interest": pack(loans["interest"], "f32"),
        "other": pack(loans["late_fees"] + loans["recoveries"] - loans["collection_fees"], "f32"),
        "dollarYears": pack(loans["dollar_years"], "f32"),
    },
    "purposes": list(purpose.cat.categories),
    "homes": list(home.cat.categories),
    "sql": pd.read_csv("results/portfolio.csv").iloc[0].to_dict()
           | {"flags2011": flags.iloc[-1][["loans", "net_return"]].to_dict()},
    "policy": pd.read_csv("results/policy_check.csv").to_dict("records"),
    "range": pd.read_csv("results/flag_range.csv").iloc[-1].to_dict(),
}
page = Path("template.html").read_text(encoding="utf-8").replace("/*DATA*/", json.dumps(data))
Path("dashboard.html").write_text(page, encoding="utf-8")
print(f"dashboard.html, {len(page) / 1e6:.1f} MB")
