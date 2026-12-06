"""Signal 1: buy the names our 25 managers added to most in each quarter."""

import csv
import sys
from collections import defaultdict
from datetime import date

TOP_N = 10
HOLD_DAYS = 91


def load_adds(path="data/fund_adds.csv"):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def top_adds(rows, period, n=TOP_N):
    """The n symbols with the most dollars added across all managers in one period."""
    total = defaultdict(float)
    for r in rows:
        if r["period"] == period:
            total[r["symbol"]] += float(r["value_added_usd_m"])
    return sorted(total, key=total.get, reverse=True)[:n]


def latest_period(rows):
    return max(r["period"] for r in rows)


def rebalance_dates(rows):
    """One rebalance per reporting period, at the close of the period's last day."""
    return sorted({r["period"] for r in rows})


def backtest(rows, prices):
    trades = []
    for period in rebalance_dates(rows):
        entry = date.fromisoformat(period)
        for symbol in top_adds(rows, period):
            trades.append((symbol, entry, prices.forward_return(symbol, entry, HOLD_DAYS)))
    return trades


if __name__ == "__main__":
    rows = load_adds()
    if "--backtest" in sys.argv:
        from prices import WarehousePrices

        trades = backtest(rows, WarehousePrices())
        print(f"{len(trades)} trades")
    else:
        period = latest_period(rows)
        print(period, top_adds(rows, period))
