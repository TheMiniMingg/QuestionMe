# ES volatility-target sizer

Sizes a daily E-mini S&P 500 futures position so the account runs at about 15%
annualised volatility. A GARCH(1,1) model is refitted each evening on the last
2,000 daily returns and its one-day-ahead forecast sets tomorrow's size.

Data as of 2026-11-28. Account: $250k. Leverage cap: 4x.

The monthly risk report also quotes the model's long-run volatility.

Last evening's fit is in `logs/fit-2026-11-27.txt`.
