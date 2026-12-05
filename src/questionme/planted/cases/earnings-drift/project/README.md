# Earnings surprise follow-through

Buy small and mid caps after a strong earnings surprise and hold for 60 trading
days. Surprise is standardised unexpected earnings (SUE): this quarter's diluted
EPS minus the same quarter a year earlier, divided by the standard deviation of
that difference over the previous eight quarters.

Data as of 2026-11-20.

- `data/fundamentals.csv`: quarterly diluted EPS, pulled 2026-11-18 from the
  vendor's quarterly fundamentals endpoint (excerpt; the full pull is 41k rows).
- `data/earnings_calendar.csv`: report dates and whether the report came before
  the open (bmo) or after the close (amc).
- `data/universe.csv`: the names traded, with average quoted spread.

Backtest 2012-2025: 14.8% a year over the Russell 2000, 61% of trades win.
Next step: run it with $40k.
