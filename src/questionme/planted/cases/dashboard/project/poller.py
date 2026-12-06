"""Fetch quotes for the watchlist, positions and rates and save them to cache/quotes.json."""

import json
import logging
import time

import requests

WATCHLIST = ["ZZAB", "ZZCD", "ZZEF", "ZZGH", "ZZJK", "ZZMN"]
RATES = {"US 2Y": "UST2Y", "US 10Y": "UST10Y", "CN 10Y": "CGB10Y"}
API = "https://api.example-quotes.com/v1/quote"
CACHE = "cache/quotes.json"

log = logging.getLogger("poller")


def quote(symbol: str) -> dict:
    r = requests.get(API, params={"symbol": symbol}, timeout=5)
    r.raise_for_status()
    q = r.json()
    return {"symbol": symbol, "last": q["last"], "prev_close": q["prev_close"]}


def main() -> None:
    try:
        data = {
            "stocks": [quote(s) for s in WATCHLIST],
            "rates": [dict(quote(code), name=name) for name, code in RATES.items()],
            "fetched_at": time.time(),
        }
    except Exception as exc:  # vendor rate limits us a few times a day
        log.warning("poll failed, keeping previous quotes: %s", exc)
        return
    with open(CACHE, "w") as f:
        json.dump(data, f)


if __name__ == "__main__":
    main()
