"""Run: python -m unittest"""
import unittest

import pandas as pd

from clean import clean

ROW = dict(loan_status="Fully Paid", issue_d="Dec-2010", last_pymnt_d="Dec-2011", term=" 36 months",
           int_rate="10.00%", grade="B", funded_amnt=1000, installment=32.27, purpose="car",
           home_ownership="RENT", annual_inc=24000, dti=10, inq_last_6mths=0, pub_rec=0,
           revol_util="50%", total_rec_prncp=1000, total_rec_int=100, total_rec_late_fee=0,
           recoveries=0, collection_recovery_fee=0)


def one(**changes):
    return clean(pd.DataFrame([{**ROW, **changes}])).iloc[0]


class CleanTest(unittest.TestCase):
    def test_paid_loan_earns_its_interest(self):
        loan = one()
        self.assertEqual((loan.defaulted, loan.net_return, loan.months_paid), (0, 100, 12))
        # $100 interest at 10% means $1,000 was out for one year.
        self.assertAlmostEqual(loan.dollar_years, 1000)

    def test_defaulted_loan_loses_unpaid_principal_less_net_recoveries(self):
        loan = one(loan_status="Charged Off", total_rec_prncp=400, total_rec_int=60,
                   recoveries=50, collection_recovery_fee=5)
        self.assertEqual((loan.defaulted, loan.net_return), (1, -495))
        # 60 / 10% = 600, plus $600 unpaid for 5 of 12 months = 250.
        self.assertAlmostEqual(loan.dollar_years, 850)

    def test_off_policy_loans_are_kept_and_marked(self):
        loan = one(loan_status="Does not meet the credit policy. Status:Charged Off")
        self.assertEqual((loan.in_policy, loan.defaulted), (0, 1))

    def test_loan_with_no_payment_has_zero_months_paid(self):
        self.assertEqual(one(last_pymnt_d=None).months_paid, 0)

    def test_heading_rows_are_dropped(self):
        self.assertEqual(len(clean(pd.DataFrame([ROW, {**ROW, "loan_status": None}]))), 1)


if __name__ == "__main__":
    unittest.main()
