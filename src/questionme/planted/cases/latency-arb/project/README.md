# ETF versus basket arbitrage

Compares a sector ETF (ZZSX) with the value of its 30-stock basket and trades
the gap when it is wider than 6 basis points: buy the cheap side, sell the rich
side, unwind when the gap closes. Typical edge per round trip: 2-4 basis points
after costs.

Data as of 2026-11-26.

- Feed A (basket quotes) runs on server `ny4-a`, feed B (ETF quotes) on
  `ny4-b`. Both write events to one queue that `merge.py` orders by time.
- `arb.py` computes the fair value and places orders.
- Runs from 07:00 to 20:00 New York time so it can also trade the pre-market
  and after-hours sessions.
