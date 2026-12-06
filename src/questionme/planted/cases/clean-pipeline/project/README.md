# Nightly prices

Status as of 2026-11-30.

Loads the day's closing prices for our 1,400-name universe into `prices.db` every trading
day, after the close.

- `crontab` runs `run.sh` at 22:30 UTC on weekdays (17:30 New York time in winter, 18:30
  in summer).
- `run.sh` passes the New York date to `nightly.ingest`, which exits quietly on days that
  are not NYSE sessions (`data/nyse_sessions.csv`: holidays and early closes for 2026 and
  2027 from the exchange's published calendar).
- The vendor call is retried three times with backoff. A load is accepted only if the bars
  are for that session and cover at least 98% of the universe; otherwise it alerts the
  on-call channel and exits non-zero, and nothing is written.
- Rows are upserted on (symbol, date), so a rerun of the same day replaces rather than
  duplicates.
- Timestamps are stored in UTC; dates are exchange (New York) dates.
- `close` is the price as traded; `adj_close` is back-adjusted for splits and dividends.
  P&L and position values use `close`; research uses `adj_close`.

Rerun a day by hand: `./run.sh 2026-11-27`.
