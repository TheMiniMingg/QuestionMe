"""Simulate resting limit orders against one day of trades."""
import pandas as pd


def limit_fill(trades: pd.DataFrame, side: str, limit: float, shares: int) -> dict:
    """A resting buy at `limit` fills when the market trades at or below it; a sell
    when it trades at or above it. Fills at the limit price."""
    if side == "buy":
        touched = trades[trades["price"] <= limit]
    else:
        touched = trades[trades["price"] >= limit]
    filled = min(shares, int(touched["size"].sum()))
    return {"filled": filled, "price": limit, "unfilled": shares - filled}


def simulate(orders: pd.DataFrame, tape: dict) -> pd.DataFrame:
    rows = []
    for o in orders.itertuples():
        trades = tape[o.symbol]
        first = trades.iloc[0]
        limit = first["bid"] if o.side == "buy" else first["ask"]
        rows.append({"symbol": o.symbol, **limit_fill(trades, o.side, limit, o.shares)})
    return pd.DataFrame(rows)
