# Four-asset risk parity: plan for the family account

Plan as of 2026-11-30. I want to move the family account (about $1.2 million)
from 60/40 to a risk-parity mix in January.

## The mix

| Leg | How it is held | Volatility (2010-2020) | Weight |
|---|---|---|---|
| US stocks | ZZST index fund | 16.0% | 18.5% |
| 7-10 year Treasuries | 10-year note futures | 6.5% | 45.4% |
| Gold | ZZGD fund | 15.0% | 19.7% |
| Broad commodities | ZZCM fund | 18.0% | 16.4% |

Weights are inverse volatility (each leg gets weight in proportion to 1/vol),
the usual simple form of risk parity. Correlations are the 2010-2020 averages
in `correlations.csv`. With them the unlevered mix has 6.6% volatility, so to
reach my 12% target the whole mix is scaled up 1.82 times. Stocks, gold and
commodities are bought with cash; the Treasury leg is held through futures,
which is cheaper than borrowing on margin to buy bonds.

## Why it works

Stocks and Treasuries have offset each other: their correlation was -0.35 over
2010-2020, so when stocks fall the Treasury leg gains and the mix stays
steady. Gold and commodities add protection against inflation.

## Running it

`sizing.py` runs on the first trading day of each month. It estimates each
leg's volatility from the last 60 trading days, recomputes the weights and the
scale needed for 12%, and writes the orders. The futures are rolled each
quarter.
