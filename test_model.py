"""Run: python -m unittest"""
import unittest

import numpy as np
import pandas as pd

from model import CATEGORIES, NUMBERS, evaluate, split


class ModelTest(unittest.TestCase):
    def test_model_never_trains_on_test_year(self):
        train, test = split(pd.DataFrame({"issue_year": [2007, 2010, 2011]}))
        self.assertEqual((train["issue_year"].max(), test["issue_year"].min()), (2010, 2011))

    def test_no_input_is_known_only_after_the_loan_is_approved(self):
        after = {"int_rate", "grade", "monthly_payment", "months_paid", "principal_repaid", "interest",
                 "late_fees", "recoveries", "collection_fees", "net_return", "dollar_years", "defaulted"}
        self.assertFalse(after & set(NUMBERS + CATEGORIES))

    def test_riskiest_tenth_is_the_highest_scores(self):
        loans = pd.DataFrame({"defaulted": [1, 1] + [0] * 18, "net_return": [-100, -50] + [10] * 18})
        result = evaluate("perfect", np.linspace(1, 0, 20), loans)
        self.assertEqual((result["roc_auc"], result["default_rate_riskiest_10pct"],
                          result["share_of_defaults_caught"], result["net_return_riskiest_10pct"]),
                         (1, 100, 100, -150))


if __name__ == "__main__":
    unittest.main()
