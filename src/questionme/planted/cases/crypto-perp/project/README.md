# BTC trend on perpetual futures

Go long BTC perpetual futures at 20x leverage when the 20-day average is above
the 100-day average; otherwise flat. $20k of margin.

Data as of 2026-11-27. Backtest on daily BTC spot closes 2019-2025
(`results/backtest.json`): 212% a year, Sharpe 2.4, worst drawdown -38%.

The exchange liquidates a position when losses reach the initial margin less the
0.5% maintenance margin. At 20x, that is a move of about 4.5% against me.
