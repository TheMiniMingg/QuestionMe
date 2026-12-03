"""Helpers shared by exam generators (not imported by discovery)."""

from __future__ import annotations

import random
import string

from questionme.exams.framework import Computed, ExamGenerationError

ENGINES = ("momentum", "value", "earnings", "swing", "mean_reversion", "options_income")


def tickers(rng: random.Random, n: int) -> list[str]:
    """``n`` distinct made-up tickers (fake data only)."""
    out: set[str] = set()
    while len(out) < n:
        out.add("".join(rng.choice(string.ascii_uppercase) for _ in range(rng.randint(3, 4))))
    return sorted(out)


def require(condition: bool, message: str) -> None:
    """Reject a draw whose computed result does not show what the item is meant to test."""
    if not condition:
        raise ExamGenerationError(message)


def defined(value: object, message: str) -> Computed:
    """Return a computed number, rejecting the draw when the calculation left it undefined."""
    if not isinstance(value, Computed):
        raise ExamGenerationError(message)
    return value


def returns_path(
    rng: random.Random, n: int, daily_vol: float, drift: float = 0.0, places: int = 5
) -> list[float]:
    return [round(rng.gauss(drift, daily_vol), places) for _ in range(n)]


def equity_curve(rng: random.Random, returns: list[float], start: float = 100_000) -> list[float]:
    eq = [start]
    for r in returns:
        eq.append(round(eq[-1] * (1 + r), 2))
    return eq
