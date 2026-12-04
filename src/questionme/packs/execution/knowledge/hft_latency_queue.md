# High-frequency trading, latency and queue position

Paraphrased notes. Each bullet cites its source.

- Much modern market making is done by high-frequency firms that hold small, short-lived positions and earn the spread, with most of their trades passive. [@menkveld-2013] [@hagstromer-norden-2013]
- High-frequency traders trade in the direction of permanent price changes and against transitory ones, and their liquidity-taking orders are better informed than average; slower orders resting in the book are the ones they pick off. [@brogaard-hendershott-riordan-2014] [@hirschey-2021]
- In continuous markets, a public price change creates a race to trade on or cancel stale quotes; the fastest firm wins, so a slow order resting at an old price is filled mostly when that price has just become bad. [@budish-cramton-shim-2015] [@foucault-kozhan-tham-2017]
- Limit orders at the same price fill in time priority on most venues, so an order's place in the queue decides whether it fills when the price touches it; a backtest that fills every resting order on touch ignores the queue ahead. [@harris-2003] [@hasbrouck-2007]
- Quotes move in milliseconds; a decision made from a quote that is seconds or minutes old is a decision about a market that may no longer exist. [@hasbrouck-2007] [@budish-cramton-shim-2015]
