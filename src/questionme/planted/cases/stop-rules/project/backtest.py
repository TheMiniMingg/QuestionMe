"""Backtest stop exits on daily bars."""
import pandas as pd

from stops import stop_price


def exit_for(bars: pd.DataFrame, entry: float) -> tuple[pd.Timestamp, float] | None:
    """First day the low reaches the stop; the trade exits at the stop price."""
    stop = stop_price(entry)
    hit = bars[bars["low"] <= stop]
    if hit.empty:
        return None
    return hit.index[0], stop
