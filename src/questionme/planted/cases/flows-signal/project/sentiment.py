"""Signal 2: add benchmark exposure after extreme pessimism in the retail survey."""

import csv

SPREAD_BELOW = -20.0
HOLD_WEEKS = 13
EXPOSURE = 0.20  # share of the sleeve


def spread(row):
    """Bull-bear spread in percentage points."""
    return float(row["bullish"]) - float(row["bearish"])


def load_survey(path="data/survey.csv"):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def signal_weeks(rows):
    return [r["week"] for r in rows if spread(r) < SPREAD_BELOW]


def active(rows, today_index=None):
    """True if the spread fell below the line within the last HOLD_WEEKS weeks."""
    i = len(rows) - 1 if today_index is None else today_index
    recent = rows[max(0, i - HOLD_WEEKS + 1): i + 1]
    return any(spread(r) < SPREAD_BELOW for r in recent)


if __name__ == "__main__":
    rows = load_survey()
    last = rows[-1]
    print(last["week"], f"spread {spread(last):+.1f}", "ACTIVE" if active(rows) else "off")
