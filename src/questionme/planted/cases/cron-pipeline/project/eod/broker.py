"""Thin client for the broker's REST API."""

import os

import requests

BASE = "https://api.example-broker.com/v1"
HEADERS = {"Authorization": f"Bearer {os.environ.get('BROKER_TOKEN', '')}"}


def equity() -> float:
    return float(requests.get(f"{BASE}/account", headers=HEADERS, timeout=10).json()["equity"])


def positions() -> dict[str, float]:
    rows = requests.get(f"{BASE}/positions", headers=HEADERS, timeout=10).json()
    return {p["symbol"]: float(p["qty"]) for p in rows}


def last_price(symbol: str) -> float:
    return float(requests.get(f"{BASE}/quotes/{symbol}", headers=HEADERS, timeout=10).json()["last"])


def submit(symbol: str, qty: int, order_type: str, time_in_force: str) -> dict:
    body = {"symbol": symbol, "qty": qty, "type": order_type, "time_in_force": time_in_force}
    r = requests.post(f"{BASE}/orders", json=body, headers=HEADERS, timeout=10)
    r.raise_for_status()
    return r.json()
