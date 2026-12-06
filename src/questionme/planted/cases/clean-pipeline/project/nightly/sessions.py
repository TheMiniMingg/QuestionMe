"""NYSE sessions from the exchange's published holiday and early-close list."""

import csv
import datetime as dt
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "data" / "nyse_sessions.csv"
YEARS = (2026, 2027)  # years the file covers; add the next year when the exchange publishes it


def _special_days():
    with open(FILE, newline="") as f:
        return {dt.date.fromisoformat(r["date"]): r for r in csv.DictReader(f)}


def is_session(day: dt.date) -> bool:
    if day.year not in YEARS:
        raise ValueError(f"no calendar loaded for {day.year}")
    if day.weekday() >= 5:
        return False
    special = _special_days().get(day)
    return not (special and special["status"] == "closed")


def close_time_et(day: dt.date) -> str:
    special = _special_days().get(day)
    return special["close_time_et"] if special and special["status"] == "early" else "16:00"
