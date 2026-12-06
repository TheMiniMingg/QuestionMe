"""Kelly position sizing for the breakout system."""

import tomllib
from dataclasses import dataclass


@dataclass
class Inputs:
    win_rate: float
    payoff: float
    turbo_multiple: float
    recovery_step: float
    recovery_cap: float


def load(path: str = "sizing.toml") -> Inputs:
    with open(path, "rb") as f:
        raw = tomllib.load(f)
    return Inputs(
        win_rate=raw["win_rate"],
        payoff=raw["payoff"],
        turbo_multiple=raw["turbo_multiple"],
        recovery_step=raw["recovery_step"],
        recovery_cap=raw["recovery_cap"],
    )


def kelly_fraction(p: float, b: float) -> float:
    """Fraction of capital to risk on a bet won with probability p that pays b per 1 risked."""
    return p - (1.0 - p) / b


def risk_fraction(inp: Inputs, mode: str, losses_in_a_row: int) -> float:
    f = kelly_fraction(inp.win_rate, inp.payoff)
    if mode == "turbo":
        f *= inp.turbo_multiple
    if losses_in_a_row > 0:
        f *= min(inp.recovery_step**losses_in_a_row, inp.recovery_cap)
    return min(f, 1.0)


def shares(equity: float, entry: float, stop: float, fraction: float) -> int:
    risk_per_share = abs(entry - stop)
    return int(equity * fraction / risk_per_share)
