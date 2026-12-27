"""Run analysis.sql on the cleaned loans and save each result to results/."""
import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd


def run_sql():
    db = sqlite3.connect(":memory:")
    pd.read_csv("data/loans_clean.csv").to_sql("loans", db, index=False)
    setup, *queries = re.split(r"^-- name: (\w+)$", Path("analysis.sql").read_text(), flags=re.M)
    db.executescript(setup)
    results = {name: pd.read_sql(sql, db) for name, sql in zip(queries[::2], queries[1::2])}
    results["flag_range"] = flag_range(pd.read_sql("SELECT flags, amount, net_return FROM flagged", db))
    return results


def flag_range(loans, draws=5000):
    """95% bootstrap range of the return per $100 at each flag count."""
    rng, rows = np.random.default_rng(7), []
    for flags, g in loans.groupby(loans["flags"].clip(upper=3)):
        net, amount = g["net_return"].to_numpy(), g["amount"].to_numpy()
        means = []
        for _ in range(draws):
            i = rng.integers(0, len(g), len(g))
            means.append(100 * net[i].sum() / amount[i].sum())
        low, high = np.percentile(means, [2.5, 97.5])
        rows.append((flags, len(g), 100 * net.sum() / amount.sum(), low, high))
    return pd.DataFrame(rows, columns=["flags_3_means_3_or_more", "loans", "return_per_100", "low", "high"]).round(2)


if __name__ == "__main__":
    Path("results").mkdir(exist_ok=True)
    for name, table in run_sql().items():
        table.to_csv(f"results/{name}.csv", index=False)
        print(f"\n{name}\n{table.to_string(index=False)}")
