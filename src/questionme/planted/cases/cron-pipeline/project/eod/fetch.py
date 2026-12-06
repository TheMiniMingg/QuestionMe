"""Download the day's daily bars and add them to data/bars.parquet."""

import argparse

import pandas as pd
import requests

from .universe import SYMBOLS

API = "https://api.example-bars.com/v2/daily"
STORE = "data/bars.parquet"


def fetch_day(day: str) -> pd.DataFrame:
    rows = []
    for sym in SYMBOLS:
        r = requests.get(API, params={"symbol": sym, "end": day, "limit": 1}, timeout=30)
        r.raise_for_status()
        bar = r.json()["bars"][-1]
        rows.append(
            {
                "date": day,
                "symbol": sym,
                "open": bar["o"],
                "high": bar["h"],
                "low": bar["l"],
                "close": bar["c"],
                "volume": bar["v"],
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    args = ap.parse_args()

    bars = pd.read_parquet(STORE)
    new = fetch_day(args.date)
    bars = pd.concat([bars[bars["date"] != args.date], new], ignore_index=True)
    bars.sort_values(["date", "symbol"]).to_parquet(STORE, index=False)
    print(f"stored {len(new)} bars for {args.date}")


if __name__ == "__main__":
    main()
