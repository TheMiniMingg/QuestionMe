# Two-regime equity switch

Hold the S&P 500 in the calm regime, move to T-bills in the turbulent regime.
Regimes come from a two-state Markov switching model of weekly S&P 500 returns
with a different mean and variance in each state.

Data as of 2026-11-05. Weekly returns 2000-01 to 2025-12.

Backtest: 11.2% a year, worst drawdown -14%, against 7.9% and -55% for buy and
hold (`results/yearly.csv`). Regime episodes are in `results/regimes.csv`.

Plan: move my retirement account's equity sleeve onto this rule.
