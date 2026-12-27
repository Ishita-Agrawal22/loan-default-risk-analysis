"""Download the raw LendingClub file and write data/loans_clean.csv, one row per loan."""
import hashlib
import urllib.request
from pathlib import Path

import pandas as pd

RAW = Path("data/raw/LoanStats3a.csv")
URL = ("https://raw.githubusercontent.com/MakaravaPy/LoanStats3a.csv/"
       "fc08abb958f92b327c177dc89e8495f37be90ac2/LoanStats3a.csv")
SHA256 = "6519f7dacd6b3a194d0948a5e53b7cbb5b33c3b98b697e4c1a7a1c646f0de0e3"

# LendingClub charges a loan off about five months after the last payment.
MONTHS_TO_CHARGE_OFF = 5


def percent(col):
    return col.str.rstrip("%").astype(float)


def clean(raw):
    # Two section headings and two footer totals sit in the file as rows without a status.
    raw = raw[raw["loan_status"].notna()]
    issued = pd.to_datetime(raw["issue_d"], format="%b-%Y")
    last_paid = pd.to_datetime(raw["last_pymnt_d"], format="%b-%Y")
    rate = percent(raw["int_rate"])
    defaulted = raw["loan_status"].str.contains("Charged Off").astype(int)
    unpaid = raw["funded_amnt"] - raw["total_rec_prncp"]
    out = pd.DataFrame({
        "issue_month": issued.dt.strftime("%Y-%m"),
        "issue_year": issued.dt.year,
        "in_policy": (~raw["loan_status"].str.startswith("Does not meet")).astype(int),
        "defaulted": defaulted,
        "term_months": raw["term"].str.extract(r"(\d+)")[0].astype(int),
        "grade": raw["grade"],
        "int_rate": rate,
        "amount": raw["funded_amnt"],
        "monthly_payment": raw["installment"],
        "purpose": raw["purpose"],
        "home": raw["home_ownership"],
        "annual_income": raw["annual_inc"],
        "dti": raw["dti"],
        "inquiries_6m": raw["inq_last_6mths"],
        "public_records": raw["pub_rec"],
        "card_utilisation": percent(raw["revol_util"]),
        "months_paid": ((last_paid.dt.year - issued.dt.year) * 12
                        + last_paid.dt.month - issued.dt.month).fillna(0).astype(int),
        "principal_repaid": raw["total_rec_prncp"],
        "interest": raw["total_rec_int"],
        "late_fees": raw["total_rec_late_fee"],
        "recoveries": raw["recoveries"],
        "collection_fees": raw["collection_recovery_fee"],
    })
    out["net_return"] = (out["principal_repaid"] + out["interest"] + out["late_fees"]
                         + out["recoveries"] - out["collection_fees"] - out["amount"])
    # Interest = rate x balance x time, so interest / rate gives the dollars lent times the
    # years they were out. Defaulted loans also tie up the unpaid balance until charge-off.
    out["dollar_years"] = (out["interest"] / (rate / 100)
                           + defaulted * unpaid * MONTHS_TO_CHARGE_OFF / 12)
    return out.round(4)


if __name__ == "__main__":
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, RAW)
    if hashlib.sha256(RAW.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{RAW} is not the file this project was built on")
    loans = clean(pd.read_csv(RAW, skiprows=1, low_memory=False))
    loans.to_csv("data/loans_clean.csv", index=False)
    print(f"{len(loans):,} loans written")
