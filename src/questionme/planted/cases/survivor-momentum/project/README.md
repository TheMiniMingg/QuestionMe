# Large-cap momentum rotation

Monthly rotation into the strongest US large caps. At each month end, take the
names trading above their 200-day average, rank them by 12-1 month return (the
return from 12 months ago to 1 month ago), and hold the top decile equally
weighted for the next month.

Data as of 2026-11-30.

## Run

```
python backtest.py --start 2005-01-31 --end 2026-10-31
```

`fetch_prices.py` downloads daily closes for every symbol in
`data/universe.csv` into `data/closes.parquet` (not checked in, ~40 MB). The
checked-in `data/universe.csv` is a 20-name excerpt of the 503-row list.

## Results (2005-01 to 2026-10)

See `results/summary.json`. Headline: 21.4% a year, Sharpe 4.9, worst month -9.8%.
Plan: fund with $60k in January.
