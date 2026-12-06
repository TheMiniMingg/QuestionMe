"""Market-implied chance of a 25 bp cut at the next meeting, from fed funds futures."""

import pandas as pd

CURRENT_RATE = 3.63
CUT = 0.25


def cut_probability(meeting_month: str) -> float:
    fut = pd.read_csv("futures.csv").set_index("month")
    implied = 100.0 - fut.loc[meeting_month, "price"]
    return (CURRENT_RATE - implied) / CUT


if __name__ == "__main__":
    print(f"March cut priced: {cut_probability('2026-03'):.0%}")
