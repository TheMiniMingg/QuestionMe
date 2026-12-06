# Earnings straddle on ZZNV

Plan as of 2026-11-30. ZZNV trades at $100.

**Trade:** a few days before ZZNV reports on 2026-12-10 (see `calendar.csv`),
buy 20 at-the-money straddles (the $100 call and the $100 put) expiring
2026-12-18. Close the whole position the morning after the report.

**Why:** ZZNV has moved 11% on average on its last eight earnings days
(`past_moves.csv`). `backtest.py` buys this straddle before each of those
reports and sells it the next morning: the average gain is +79% per trade,
and all eight trades made money.

**Risk:** the most I can lose is the premium paid.

**Other things this month:** ZZBG, ZZNV's largest customer (about 40% of
its revenue), reports on 2026-12-08. Not relevant to this trade, which is
only about ZZNV's own report.
