"""SQLite store keyed on (symbol, date)."""

import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "prices.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS bars (
    symbol     TEXT NOT NULL,
    date       TEXT NOT NULL,      -- exchange (New York) date
    open       REAL, high REAL, low REAL,
    close      REAL NOT NULL,      -- as traded
    adj_close  REAL NOT NULL,      -- back-adjusted for splits and dividends
    volume     INTEGER,
    fetched_at TEXT NOT NULL,      -- UTC, ISO 8601
    PRIMARY KEY (symbol, date)
);
"""

UPSERT = """
INSERT INTO bars (symbol, date, open, high, low, close, adj_close, volume, fetched_at)
VALUES (:symbol, :date, :open, :high, :low, :close, :adj_close, :volume, :fetched_at)
ON CONFLICT(symbol, date) DO UPDATE SET
    open = excluded.open, high = excluded.high, low = excluded.low, close = excluded.close,
    adj_close = excluded.adj_close, volume = excluded.volume, fetched_at = excluded.fetched_at;
"""


def write(rows):
    with sqlite3.connect(DB) as con:
        con.executescript(SCHEMA)
        con.executemany(UPSERT, rows)
