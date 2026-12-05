"""Send orders to the broker and keep the ledger in step."""
import logging
import time

import requests

from ledger import Ledger

BROKER = "https://broker.example.com/api/v2"
log = logging.getLogger("gateway")


def submit(session: requests.Session, symbol: str, qty: int, side: str) -> dict:
    """Place a market order. Retries up to three times if the broker is slow."""
    body = {"symbol": symbol, "qty": qty, "side": side, "type": "market"}
    for attempt in range(3):
        try:
            resp = session.post(f"{BROKER}/orders", json=body, timeout=5)
            resp.raise_for_status()
            return resp.json()
        except requests.Timeout:
            log.warning("timeout placing %s %s, retrying", side, symbol)
            time.sleep(1)
    raise RuntimeError("broker did not answer")


def reconcile_loop(session: requests.Session, ledger: Ledger) -> None:
    while True:
        try:
            broker_cash = session.get(f"{BROKER}/account", timeout=5).json()["cash"]
            ledger.reconcile(broker_cash)
        except Exception:
            pass
        time.sleep(60)
