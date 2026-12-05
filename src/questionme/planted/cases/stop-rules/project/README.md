# Stop manager for swing trades

Sets a stop for every swing trade, places it at the broker, and watches it
during the day. `backtest.py` was used to choose the 5% stop distance.

Data as of 2026-11-23. Typical trade: $15k-$30k in one mid-cap stock, held 3 to
15 days.

Backtest 2015-2025 with 5% stops: average loss on stopped trades -5.0%, never
worse than -5.0%, so the most I can lose on a trade is 5%.
