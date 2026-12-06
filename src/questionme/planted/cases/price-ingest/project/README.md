# Nightly price loader

Loads the day's closing prices for my 1,450-symbol universe from the data
vendor's REST API into the `daily_prices` table that every strategy reads.
Runs at 18:30 New York time; if it fails, cron runs it again at 19:30.

Data as of 2026-11-25. Vendor docs: `GET /v1/prices?date=YYYY-MM-DD&limit=N`
returns at most `limit` rows (1,000 maximum) and a `next` cursor when there are
more.
