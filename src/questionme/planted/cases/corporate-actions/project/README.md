# Yield and reversal screen

A monthly screen over the six stocks on my income watchlist. At each month
end it ranks them on trailing 12-month dividend yield plus how much they fell
last month (income stocks that just dipped tend to bounce), skips anything
under $5, and buys the top three in equal weights for the next month.

Data from my vendor's export:

- `data/prices.csv`: month-end `close` and the vendor's `adj_close`
  (adjusted for splits and dividends).
- `data/dividends.csv`: every cash distribution by ex-dividend date.

`python screen.py` prints this month's list and the backtest since January
2024.

As of 2026-11-30: buy ZZSP, ZZTL, ZZFS. Backtest: +63.0% a year over 33
months. I plan to put $60,000 into it.
