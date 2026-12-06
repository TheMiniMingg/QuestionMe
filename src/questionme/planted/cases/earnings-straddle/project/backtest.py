"""Backtest: buy the ATM straddle 18 days before each report, sell it the morning after."""

import math

import pandas as pd

RATE = 0.04
HIST_VOL = 0.35          # ZZNV 30-day historical volatility
DAYS_AT_ENTRY = 18
DAYS_AT_EXIT = 7


def _n(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(spot: float, strike: float, years: float, vol: float, call: bool) -> float:
    d1 = (math.log(spot / strike) + (RATE + vol * vol / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    if call:
        return spot * _n(d1) - strike * math.exp(-RATE * years) * _n(d2)
    return strike * math.exp(-RATE * years) * _n(-d2) - spot * _n(-d1)


def straddle(spot: float, strike: float, days: int) -> float:
    t = days / 365
    return bs(spot, strike, t, HIST_VOL, True) + bs(spot, strike, t, HIST_VOL, False)


if __name__ == "__main__":
    moves = pd.read_csv("past_moves.csv")
    results = []
    for move in moves["move_pct"]:
        entry = straddle(100.0, 100.0, DAYS_AT_ENTRY)
        exit_ = straddle(100.0 * (1 + move / 100), 100.0, DAYS_AT_EXIT)
        results.append(exit_ / entry - 1)
    print(f"average {sum(results) / len(results):+.0%}, winners {sum(r > 0 for r in results)} of {len(results)}")
