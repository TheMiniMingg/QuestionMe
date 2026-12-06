"""Daily bars from the data vendor (key from the environment)."""

import os
import time

import requests

URL = "https://api.vendor.example/v3/bars/daily"


def fetch(day, symbols, tries=3):
    delay = 30
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(URL, params={"date": day.isoformat(), "symbols": ",".join(symbols)},
                             headers={"X-Api-Key": os.environ["VENDOR_KEY"]}, timeout=60)
            r.raise_for_status()
            return r.json()["bars"]
        except requests.RequestException:
            if attempt == tries:
                raise
            time.sleep(delay)
            delay *= 2
