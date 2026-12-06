# Options flow scanner

Watches the options tape during the day and posts alerts I trade on:

- **Big bets**: single prints over $1M of premium. Calls are bullish, puts are
  bearish.
- **Dealer gamma**: whether dealers are long or short gamma at each strike,
  which tells me where the stock should pin or run.
- **New positioning**: strikes where today's volume is large against open
  interest, meaning fresh positions are being opened.

Data as of 2026-11-17. `samples/alerts-2026-11-17.txt` is today's output.
