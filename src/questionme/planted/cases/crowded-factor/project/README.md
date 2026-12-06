# Quiet-earnings small-cap strategy: launch memo

Memo as of 2026-11-30, for the investment committee.

## The signal

Small companies whose earnings surprises are reported with little news
coverage ("quiet earnings") keep drifting in the direction of the surprise
for months. The effect was published in a 2016 academic paper and has been
widely discussed since about 2019. We buy the 20 strongest positive quiet
surprises each quarter and short the small-cap index against them.

## Evidence

- **Backtest, 1976-2025** (`backtest_by_year.csv`): average 7.7% a year with
  8.5% volatility, a Sharpe ratio of 0.90 over fifty years.
- **Independent confirmation** (`research_notes.md`): five separate sources
  have looked at the signal and all find it works, which is why we rate our
  confidence as high.

## Sizing

We plan $40 million on the long side, $2 million in each of 20 names
(`long_book.csv`). At a Sharpe of 0.90 and our 10% volatility target, we
expect about 9% a year above the index. Rebalancing is quarterly, at the
close, using market orders.

## Risks

- Factor crowding is not a concern: the strategy holds small, overlooked
  companies that large funds cannot buy.
- Drawdowns: the worst backtest year was -9.0% (2021).

The strategy runs until the committee decides otherwise.
