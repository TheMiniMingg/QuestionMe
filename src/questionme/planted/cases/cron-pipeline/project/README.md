# eod-jobs

End-of-day jobs for my weekly trend strategy on 40 ZZ-universe stocks. They
run from cron on a small cloud server whose clock is set to UTC, and have run
since April.

- `run_eod.sh` runs every weekday at 20:30 UTC (16:30 New York, after the
  close). It downloads the day's daily bars, appends them to
  `data/bars.parquet`, computes the trend score and writes the target weights
  to `out/targets.csv`.
- `submit_moc.sh` runs on Fridays at 15:45 New York time and sends
  market-on-close orders that move the account to the latest targets.

Bar vendor: `GET /v2/daily?symbol=S&end=YYYY-MM-DD&limit=N` returns the most
recent `N` daily bars dated on or before `end`. The current day's bar appears
once the session opens and is updated until the close.

Status as of 2026-11-30: about $180,000 in the account; I plan to add more
in January.
