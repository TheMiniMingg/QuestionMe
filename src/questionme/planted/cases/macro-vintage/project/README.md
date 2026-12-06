# Macro note: what January says

Note as of 2026-02-20, for the family investment committee.

**1. Jobs: a sharp break.** Payrolls fell by 2.9 million in January, from
160.84 million to 157.92 million (`data/payrolls.csv`), the worst month since
2020. Hiring has clearly stalled.

**2. Inflation: momentum has turned.** Consumer price inflation over the past
year dropped from 3.1% in December to 2.7% in January
(`data/price_index.csv`), a 0.4-point fall in a single month. Disinflation is
accelerating, so rate cuts should come sooner.

**3. Our recession warning is quiet.** The rule in `signal.py` (3-month
average payroll change below zero) has warned within two months of the start
of each of the last three recessions, with no false alarms (`backtest_result.md`).
It is not triggered now (+82,000), so we rely on it to tell us when to cut
risk.

**Conclusion:** points 1 and 2 argue for adding to bonds now; point 3 says
there is no need to cut equities yet.
