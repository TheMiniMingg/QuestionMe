"""Rank the watch list by overnight gap and volume; return today's top name."""

import csv
from pathlib import Path

WATCH = Path(__file__).resolve().parent.parent / "data" / "watchlist.csv"


def top_pick(day):
    with open(WATCH, newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["date"] == day.isoformat()]
    rows.sort(key=lambda r: float(r["gap_pct"]) * float(r["rel_volume"]), reverse=True)
    best = rows[0]
    return {"symbol": best["symbol"], "price": float(best["price"])}
