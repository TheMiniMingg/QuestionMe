"""Backtest the BTC trend rule on perpetual futures."""
import json

import numpy as np
import pandas as pd

LEVERAGE = 20


def run(spot: pd.Series) -> dict:
    ret = spot.pct_change().fillna(0.0)
    long = (spot.rolling(20).mean() > spot.rolling(100).mean()).shift(1, fill_value=False)
    pnl = (LEVERAGE * ret).where(long, 0.0)
    equity = (1 + pnl).cumprod()
    years = len(pnl) / 365
    return {
        "annual_return": float(equity.iloc[-1] ** (1 / years) - 1),
        "sharpe": float(pnl.mean() / pnl.std() * np.sqrt(252)),
        "max_drawdown": float((equity / equity.cummax() - 1).min()),
    }


if __name__ == "__main__":
    spot = pd.read_csv("data/btc_spot_daily.csv", index_col=0, parse_dates=True)["close"]
    with open("results/backtest.json", "w") as fh:
        json.dump(run(spot), fh, indent=2)
