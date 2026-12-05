# Volatility hedge for the stock portfolio

Protects a $400k stock portfolio with two volatility positions:

- 5% of the portfolio in ZZVX, an exchange-traded note that holds short-term
  VIX futures.
- Each month, buy VIX calls struck at 25 for the next expiry.

Data as of 2026-11-19. VIX index 16.2. VIX futures: December 18.4, January 19.6.
December VIX options expire Wednesday 2026-12-16.

`backtest.py`: 2012-2025, the hedge sleeve returned +1.1% a year on its own and
cut the portfolio's worst year from -19% to -9%, so it pays for itself.
`pricer.py`: values the December 25 calls at $0.31; the market asks $0.55, so I
treat the calls as expensive this month and buy half the usual amount.
