# Rebalance execution simulator

Before each quarterly rebalance I simulate two ways to execute: my broker's VWAP
algo, or resting limit orders at the bid (buys) and offer (sells). The cheaper one
gets used.

Data as of 2026-11-20. Next rebalance: $3.2M of trades in small caps
(`orders.csv`), on Monday.

Last quarter's result (`tca.py`): the VWAP algo beat the day's VWAP by 3 basis
points. This quarter's simulation (`sim.py`): limit orders at the touch save a
further 9 basis points, so I will switch to limit orders.
