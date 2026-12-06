"""Options account: sell cash-secured puts for income."""

import csv
from pathlib import Path

from . import broker
from .settings import CONFIG

POSITIONS = Path(__file__).resolve().parent.parent / "positions_options.csv"
MULT = CONFIG["options"]["contract_multiplier"]


def open_puts():
    with open(POSITIONS, newline="") as f:
        return [r for r in csv.DictReader(f) if r["type"] == "put"]


def cash_needed(puts):
    """Cash to buy the shares if every put is assigned."""
    return sum(float(p["strike"]) * MULT * int(p["contracts"]) for p in puts)


def cash_backing():
    # Our cash: the options account plus the swing account, which ends every day in cash
    # or in one stock we sell the next morning.
    return CONFIG["options"]["cash"] + broker.account_value("A")


def can_sell(strike, contracts=1):
    return cash_needed(open_puts()) + strike * MULT * contracts <= cash_backing()


def weekly(symbol, strike, expiry, limit):
    if can_sell(strike):
        broker.order("B", f"{symbol} {expiry} P{strike}", "sell", 1, kind="limit", limit=limit)
