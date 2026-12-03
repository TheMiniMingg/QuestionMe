# ZZ quality momentum

A monthly long-only strategy on an eight-stock universe (ZZAA to ZZHH, all made up; the data
is fake and ships with QuestionMe as an example).

Each month-end, score every stock by its price momentum plus its latest year-on-year EPS
growth, buy the top names equal weight and hold them for a month.

- `backtest.py` runs the strategy with the parameters in `params.json`.
- `tune.py` picks the lookback and number of holdings with the best Sharpe ratio.
- `data/prices.csv` has month-end closes; `data/fundamentals.csv` has quarterly EPS growth
  with the quarter end and the date the results were filed.
- `results.md` has the latest results.

Plain Python 3, no dependencies: `python backtest.py`.

The plan is to trade it live next month with the parameters in `params.json`.
