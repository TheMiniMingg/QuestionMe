"""Recession warning: the 3-month average change in payrolls turns negative.

Backtest data: the full monthly payroll history (seasonally adjusted), current
vintage, downloaded from the statistics agency's database on 2026-02-18.
Results are in backtest_result.md.
"""

import pandas as pd


def warning(levels: pd.Series) -> pd.Series:
    change = levels.diff()
    return change.rolling(3).mean() < 0


if __name__ == "__main__":
    hist = pd.read_csv("data/payrolls_history.csv", index_col=0, parse_dates=True)["payrolls_sa"]
    w = warning(hist)
    print(w[w & ~w.shift(1, fill_value=False)].index.strftime("%Y-%m").tolist())
