"""Predict default from facts known on application day, and test on later loans.

Trained on loans issued 2007-2010, tested on 2011. Interest rate, grade and monthly payment are left
out: LendingClub sets them from its own risk score, so the model would be copying that score.
Grade is used only as the benchmark.
"""
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMBERS = ["amount", "term_months", "annual_income", "dti", "inquiries_6m", "public_records",
           "card_utilisation", "amount_to_income"]
CATEGORIES = ["purpose", "home"]


def load():
    loans = pd.read_csv("data/loans_clean.csv").query("in_policy == 1")
    loans["amount_to_income"] = loans["amount"] / loans["annual_income"]
    return loans.sort_values("issue_month", kind="stable")


def split(loans):
    return loans[loans["issue_year"] <= 2010], loans[loans["issue_year"] == 2011]


def candidates():
    prepare = make_column_transformer(
        (make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUMBERS),
        (OneHotEncoder(handle_unknown="ignore", min_frequency=50), CATEGORIES))
    # Settings are chosen on the training years only, always validating on later loans.
    search = dict(scoring="roc_auc", cv=TimeSeriesSplit(4))
    return {
        "Logistic regression": GridSearchCV(
            make_pipeline(prepare, LogisticRegression(max_iter=2000)),
            {"logisticregression__alpha": [1, 10, 100]}, **search),
        "Random forest": GridSearchCV(
            make_pipeline(prepare, RandomForestClassifier(300, random_state=7, n_jobs=-1)),
            {"randomforestclassifier__min_samples_leaf": [20, 50, 100]}, **search),
    }


def evaluate(name, score, test):
    """How well a risk score ranks the test loans, and who defaults in its riskiest tenth."""
    defaulted = test["defaulted"].to_numpy()
    riskiest = np.argsort(-score, kind="stable")[:len(test) // 10]
    return {"model": name, "roc_auc": roc_auc_score(defaulted, score),
            "default_rate_riskiest_10pct": 100 * defaulted[riskiest].mean(),
            "share_of_defaults_caught": 100 * defaulted[riskiest].sum() / defaulted.sum(),
            "net_return_riskiest_10pct": test["net_return"].to_numpy()[riskiest].sum()}


def main():
    train, test = split(load())
    rows = []
    for name, search in candidates().items():
        search.fit(train[NUMBERS + CATEGORIES], train["defaulted"])
        score = search.predict_proba(test[NUMBERS + CATEGORIES])[:, 1]
        rows.append(evaluate(name, score, test) | {"accuracy_at_50pct": 100 * accuracy_score(
            test["defaulted"], score >= 0.5)})
        print(name, search.best_params_, f"validation AUC {search.best_score_:.3f}")
        if name == "Logistic regression":
            steps = search.best_estimator_
            weights = pd.Series(steps[-1].coef_[0], steps[0].get_feature_names_out())
            odds = np.exp(weights).rename("odds_ratio").rename_axis("feature")
            odds.sort_values(ascending=False).round(2).to_csv("results/model_odds.csv")
    grade = test["grade"].map({g: i for i, g in enumerate("ABCDEFG")}).to_numpy()
    rows.append(evaluate("LendingClub grade (benchmark)", grade, test))
    rows.append({"model": "Approve everyone", "roc_auc": 0.5,
                 "accuracy_at_50pct": 100 * (1 - test["defaulted"].mean())})
    results = pd.DataFrame(rows).round(3)
    results.to_csv("results/model_scores.csv", index=False)
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
