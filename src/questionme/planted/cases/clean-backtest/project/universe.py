"""Point-in-time universe from index membership records."""

import csv
from datetime import date


def load(path="data/membership.csv"):
    with open(path, newline="") as f:
        return [
            (r["symbol"], date.fromisoformat(r["added"]), date.fromisoformat(r["removed"]) if r["removed"] else None)
            for r in csv.DictReader(f)
        ]


def members(records, on):
    """Names in the index on a given date, whatever happened to them later."""
    return sorted(s for s, added, removed in records if added <= on and (removed is None or on < removed))
