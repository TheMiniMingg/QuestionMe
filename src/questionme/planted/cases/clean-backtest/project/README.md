# Momentum study

Notes as of 2026-11-20.

Does a plain 12-1 momentum tilt add anything to our US mid-cap universe after costs?

- **Universe.** Point-in-time membership of the mid-cap index from `data/membership.csv`:
  each name is in the universe only between its `added` and `removed` dates, including
  names that were later delisted or acquired. Prices come from the warehouse
  (`prices.py`), which keeps delisted names and their delisting returns.
- **Signal.** At each month-end, the return over months t-12 to t-2 (the most recent month
  is skipped). See `momentum.py`.
- **Portfolio.** Long only: the top decile, equal weight, rebalanced monthly.
- **Execution.** Orders are placed at the next trading day's open after the month-end
  signal; 10 bp per side for costs, from our own fills in 2025 (`data/fills_2025.csv`).
- **Benchmark.** The same universe, equal weight, rebalanced on the same dates with the same
  costs.
- **Test design.** 2005-2022 to build; 2023 to 2026-10 held out and run once, after the
  rules below were frozen on 2026-09-01.

## Results (`results/summary.md`)

Excess return over the benchmark after costs: +2.1% a year in 2005-2022 (t = 1.6), and
+0.8% a year in the held-out period (t = 0.4). The held-out result is not distinguishable
from zero; we are not proposing to trade it on its own.
