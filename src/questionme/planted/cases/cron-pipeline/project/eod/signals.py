"""Trend score: 63-day return divided by 63-day volatility. Top 10 get equal weight."""

import argparse

import numpy as np
import pandas as pd

LOOKBACK = 63
TOP_N = 10


def trend_scores(closes: pd.DataFrame) -> pd.Series:
    window = closes.iloc[-(LOOKBACK + 1):]
    ret = window.iloc[-1] / window.iloc[0] - 1
    vol = window.pct_change().std() * np.sqrt(252)
    return ret / vol


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    args = ap.parse_args()

    bars = pd.read_parquet("data/bars.parquet")
    closes = bars.pivot(index="date", columns="symbol", values="close").sort_index()
    scores = trend_scores(closes.loc[: args.date]).dropna()
    picks = scores.nlargest(TOP_N).index
    targets = pd.DataFrame({"symbol": picks, "weight": 1.0 / TOP_N})
    targets.to_csv("out/targets.csv", index=False)
    print(f"{args.date}: {', '.join(picks)}")


if __name__ == "__main__":
    main()
