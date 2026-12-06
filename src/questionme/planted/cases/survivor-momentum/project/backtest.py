"""Backtest the momentum rotation and write results/summary.json."""
import argparse
import json

import numpy as np
import pandas as pd

from picks import holdings
from universe import load_universe


def run(start: str, end: str) -> dict:
    closes = pd.read_parquet("data/closes.parquet")[load_universe()]
    closes = closes.loc[start:end]
    daily = closes.pct_change().fillna(0.0)
    weights = holdings(closes)
    strategy = (weights * daily).sum(axis=1)

    monthly = (1 + strategy).groupby(strategy.index.to_period("M")).prod() - 1
    years = len(monthly) / 12
    cagr = (1 + monthly).prod() ** (1 / years) - 1
    sharpe = monthly.mean() / monthly.std() * np.sqrt(252)
    return {
        "start": start,
        "end": end,
        "months": len(monthly),
        "cagr": round(float(cagr), 4),
        "sharpe": round(float(sharpe), 2),
        "worst_month": round(float(monthly.min()), 4),
        "monthly_mean": round(float(monthly.mean()), 5),
        "monthly_std": round(float(monthly.std()), 5),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2005-01-31")
    parser.add_argument("--end", default="2026-10-31")
    args = parser.parse_args()
    summary = run(args.start, args.end)
    with open("results/summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
    print(summary)
