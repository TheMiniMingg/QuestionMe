# SPY short-term reversal rules

Buy SPY when a short RSI is oversold, sell when it recovers or after a
maximum number of days. Daily SPY closes 2000-01-03 to 2025-12-31.

Data as of 2026-11-25.

`search.py` tries every combination of RSI period (2-25), entry level (5-30)
and exit level (50-80) and keeps the best by Sharpe ratio.

Best of the 864 rules (`results/best.json`): RSI(3), buy under 10, sell over 62.
Sharpe 2.1, 10-day forward return t-statistic 4.8. Planning to trade it from
next month.
