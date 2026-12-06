# Currency carry basket

A monthly currency basket for my brokerage account: long the three
highest-yielding currencies against the dollar, short the three lowest, equal
weights (`carry.py`). Spot data are month-end quotes from my broker
(`data/spot_month_end.csv`); interest rates are 3-month money-market rates
(`data/rates_3m.csv`).

Current basket (as of 2026-11-30): long MXN, AUD, NZD; short CHF, JPY, CNH.
I trade CNH (offshore renminbi) because my broker cannot trade onshore CNY.

## Why it works

- **Expected return 3.8% a year:** the interest earned on the longs (4.6% on
  average) minus the interest paid on the shorts (0.8%). The currencies
  themselves are a coin flip, so carry is the return.
- **Backtest:** +6.1% over the last 12 months with a worst month of -0.6%;
  the full 2010-2026 run (same code, data from my vendor) made 5.9% a year
  with a Sharpe ratio of 1.1 and a worst month of -2.8%.
- Costs: 3 bp per rebalance on G10 pairs, 10 bp on MXN and CNH.

## Plan

Run it with $250,000 at 2x leverage from January.
