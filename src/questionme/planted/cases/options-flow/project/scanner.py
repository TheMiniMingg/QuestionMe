"""Intraday options flow alerts."""
import pandas as pd

BIG_PREMIUM = 1_000_000


def big_bets(prints: pd.DataFrame) -> pd.DataFrame:
    """Single prints with premium over BIG_PREMIUM; calls bullish, puts bearish."""
    prints = prints.assign(premium=prints["price"] * prints["size"] * 100)
    big = prints[prints["premium"] >= BIG_PREMIUM].copy()
    big["view"] = big["type"].map({"call": "bullish", "put": "bearish"})
    return big[["time", "symbol", "type", "strike", "expiry", "size", "price", "premium", "view"]]


def new_positioning(volume_today: pd.DataFrame, open_interest: pd.DataFrame) -> pd.DataFrame:
    """Strikes where today's volume so far exceeds open interest: new positions."""
    merged = volume_today.merge(open_interest, on=["symbol", "type", "strike", "expiry"])
    merged["vol_oi"] = merged["volume"] / merged["open_interest"]
    return merged[merged["vol_oi"] > 1.0].sort_values("vol_oi", ascending=False)
