"""Load one day of vendor prices into the database."""
import sys

import pandas as pd
import requests
from sqlalchemy import create_engine

API = "https://api.example-vendor.com/v1/prices"
DB = create_engine("postgresql://prices@localhost/markets")


def fetch(day: str) -> pd.DataFrame:
    resp = requests.get(API, params={"date": day, "limit": 1000}, timeout=30)
    resp.raise_for_status()
    return pd.DataFrame(resp.json()["data"])


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame[["symbol", "date", "open", "high", "low", "close", "volume"]]
    return frame.fillna(0)


def store(frame: pd.DataFrame) -> None:
    frame.to_sql("daily_prices", DB, if_exists="append", index=False)


if __name__ == "__main__":
    day = sys.argv[1]
    rows = clean(fetch(day))
    store(rows)
    print(f"loaded {len(rows)} rows for {day}")
