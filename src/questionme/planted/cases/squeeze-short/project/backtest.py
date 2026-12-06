"""Backtest of shorting small caps after a run-up."""
import pandas as pd

HOLD = 10
STOP = 0.25


def short_trade(bars: pd.DataFrame, entry_day: pd.Timestamp) -> float:
    """Return of a short opened at entry_day's open: price falls are gains."""
    window = bars.loc[entry_day:].iloc[: HOLD + 1]
    entry = window["open"].iloc[0]
    for _, bar in window.iterrows():
        if bar["high"] >= entry * (1 + STOP):
            return -STOP
    return entry / window["close"].iloc[-1] - 1
