"""Swing account: one stock at a time, rotated every morning."""

import datetime as dt

from . import broker
from .rank import top_pick
from .settings import CONFIG

TAKE_PROFIT = CONFIG["swing"]["take_profit_pct"] / 100


def morning():
    held = broker.account("A")["positions"]
    for p in held:
        broker.order("A", p["symbol"], "sell", p["qty"])
    # Sale proceeds count as buying power straight away, so the whole account rolls into
    # today's pick.
    pick = top_pick(dt.date.today())
    cash = broker.buying_power("A")
    qty = int(cash // pick["price"])
    if qty:
        broker.order("A", pick["symbol"], "buy", qty)


def afternoon():
    for p in broker.account("A")["positions"]:
        if p["day_change_pct"] / 100 >= TAKE_PROFIT:
            broker.order("A", p["symbol"], "sell", p["qty"])
