"""Grid search over RSI reversal rules on SPY."""
import itertools
import json

import numpy as np
import pandas as pd

from stats import forward_tstat

PERIODS = range(2, 26)
ENTRIES = range(5, 31, 5)
EXITS = range(50, 81, 6)


def rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def positions(close: pd.Series, period: int, entry: int, exit_: int) -> pd.Series:
    r = rsi(close, period)
    state, out = 0, []
    for value in r:
        if state == 0 and value < entry:
            state = 1
        elif state == 1 and value > exit_:
            state = 0
        out.append(state)
    return pd.Series(out, index=close.index).shift(1).fillna(0)


def sharpe(daily: pd.Series) -> float:
    return float(daily.mean() / daily.std() * np.sqrt(252))


def main() -> None:
    close = pd.read_csv("data/spy.csv", index_col=0, parse_dates=True)["close"]
    close = close.loc["2000-01-03":"2025-12-31"]
    ret = close.pct_change().fillna(0)
    results = []
    for period, entry, exit_ in itertools.product(PERIODS, ENTRIES, EXITS):
        pos = positions(close, period, entry, exit_)
        results.append({
            "period": period, "entry": entry, "exit": exit_,
            "sharpe": sharpe(pos * ret),
        })
    best = max(results, key=lambda r: r["sharpe"])
    pos = positions(close, best["period"], best["entry"], best["exit"])
    best["t_stat_10d"] = forward_tstat(close, pos, horizon=10)
    best["combinations"] = len(results)
    with open("results/best.json", "w") as fh:
        json.dump(best, fh, indent=2)


if __name__ == "__main__":
    main()
