"""Backtest of monthly SPX iron condors held to expiry."""
import pandas as pd

WIDTH = 25


def mid(row) -> float:
    return (row["bid"] + row["ask"]) / 2


def credit(legs: pd.DataFrame) -> float:
    """Credit received: sell the two short legs and buy the two wings, at mid."""
    sign = legs["side"].map({"sell": 1, "buy": -1})
    return float((legs.apply(mid, axis=1) * sign).sum())


def settlement_value(legs: pd.DataFrame, spx_close: pd.Series, expiry: str) -> float:
    """Value owed at expiry from the index close on expiration day."""
    s = spx_close.loc[expiry]
    owed = 0.0
    for _, leg in legs.iterrows():
        intrinsic = max(s - leg["strike"], 0) if leg["type"] == "call" else max(leg["strike"] - s, 0)
        owed += intrinsic if leg["side"] == "sell" else -intrinsic
    return owed


def run(chains: dict, spx_close: pd.Series) -> pd.DataFrame:
    rows = []
    for expiry, legs in chains.items():
        c = credit(legs)
        pnl = c - settlement_value(legs, spx_close, expiry)
        rows.append({"expiry": expiry, "credit": c, "pnl": pnl, "win": pnl > 0})
    return pd.DataFrame(rows)
