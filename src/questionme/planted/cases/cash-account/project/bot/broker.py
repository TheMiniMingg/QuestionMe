"""Thin wrapper over the two brokers' REST APIs (keys come from the environment)."""

import datetime as dt
import os

import requests

BASES = {"A": "https://api.broker-a.example/v2", "B": "https://api.broker-b.example/v1"}
HOLIDAYS = {dt.date(2026, 11, 26), dt.date(2026, 12, 25), dt.date(2027, 1, 1)}


def _get(broker, path):
    r = requests.get(BASES[broker] + path, headers={"Authorization": os.environ[f"BROKER_{broker}_KEY"]}, timeout=10)
    r.raise_for_status()
    return r.json()


def account(broker):
    return _get(broker, "/account")


def buying_power(broker="A"):
    """What the broker shows as available to trade: settled cash plus today's sale proceeds."""
    a = account(broker)
    return a["cash_settled"] + a["proceeds_unsettled"]


def account_value(broker="A"):
    a = account(broker)
    return a["cash_settled"] + a["proceeds_unsettled"] + a["positions_value"]


def settlement_date(trade_date):
    """Stock trades settle one business day after the trade (T+1)."""
    d = trade_date + dt.timedelta(days=1)
    while d.weekday() >= 5 or d in HOLIDAYS:
        d += dt.timedelta(days=1)
    return d


def order(broker, symbol, side, quantity, kind="market", limit=None):
    body = {"symbol": symbol, "side": side, "qty": quantity, "type": kind, "limit": limit}
    r = requests.post(BASES[broker] + "/orders", json=body,
                      headers={"Authorization": os.environ[f"BROKER_{broker}_KEY"]}, timeout=10)
    r.raise_for_status()
    return r.json()
