# Hedging, replication and structured payoffs

Paraphrased notes. Each bullet cites its source.

- The Black-Scholes price rests on continuous delta hedging; when the hedge is adjusted only at intervals, the hedged position has a residual profit and loss whose spread shrinks roughly with the square root of the number of adjustments. [@boyle-emanuel-1980] [@black-scholes-1973]
- With transaction costs, more frequent rebalancing reduces hedging error but raises cost; one standard fix prices with an adjusted volatility that depends on cost and rebalancing interval. [@leland-1985] [@boyle-vorst-1992]
- Dynamic replication fails exactly when it is needed most: in jumps, gaps and illiquid markets, the hedge cannot be adjusted at the prices the model assumes. [@derman-taleb-2005] [@merton-1976]
- Any smooth payoff at a single expiry can be built statically from a bond, the forward and a strip of out-of-the-money puts and calls, which is a way to decompose a complex payoff into plain options. [@carr-madan-1998] [@breeden-litzenberger-1978]
- Common packaged positions are combinations of simple parts: a covered call is long stock plus a short call, and is equivalent by put-call parity to a short put plus cash; a collar adds a long put. Seeing the parts shows which options are sold and so which risks are taken on. [@hull-2021] [@stoll-1969]
- A hedge using a different instrument from the one held (an index or sector fund against a single stock) leaves basis risk; the minimum-variance hedge ratio is the correlation times the ratio of volatilities, and the hedge only reduces risk to the extent the two move together. [@hull-2021] [@ederington-1979]
