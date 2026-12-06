"""Last quarter's VWAP algo fills against the day's VWAP."""
import pandas as pd


def day_vwap(tape: pd.DataFrame) -> float:
    """Volume-weighted price of every trade printed that day."""
    return float((tape["price"] * tape["size"]).sum() / tape["size"].sum())


def slippage_bps(fills: pd.DataFrame, tape: pd.DataFrame, side: str) -> float:
    avg = float((fills["price"] * fills["size"]).sum() / fills["size"].sum())
    sign = 1 if side == "buy" else -1
    return sign * (avg / day_vwap(tape) - 1) * 10_000
