# Dealer positioning and hedging

Paraphrased notes. Each bullet cites its source.

- In the data studied (mostly before 2020), end users were net long index options, especially puts, and net short single-stock options, so which side dealers hold differs between index and single-stock books; any gamma estimate built from open interest rests on an assumption about who holds what. [@garleanu-pedersen-poteshman-2009] [@constantinides-lian-2021] [@christoffersen-et-al-2018]
- Net buying pressure in particular series moves their implied volatilities, because dealers who absorb the demand cannot hedge it perfectly and charge for the risk they keep. [@bollen-whaley-2004] [@garleanu-pedersen-poteshman-2009] [@muravyev-2016]
- When option market makers are net long gamma their hedging trades against the move and dampens stock volatility; when net short gamma they trade with the move and amplify it. [@ni-et-al-2021] [@baltussen-et-al-2021]
- Hedging by holders of short-gamma positions, such as dealers who are net short gamma and leveraged ETFs that rebalance near the close, has been linked to moves continuing into the close and to higher end-of-day volatility. [@baltussen-et-al-2021] [@shum-hejazi-haryanto-rodier-2016]
- On expiration dates, closing prices of optionable stocks cluster at strike prices, partly from hedge rebalancing by option market makers and partly from manipulation by proprietary traders; S&P 500 futures are likewise pulled toward the at-the-money strike when serial options expire. [@ni-pearson-poteshman-2005] [@golez-jackwerth-2012]
- Delta converts contracts into share-equivalent exposure: an at-the-money option has a delta near 0.5 and a far out-of-the-money one a delta near 0, so contract counts or premium do not measure the directional bet. [@hull-2021] [@occ-understanding-greeks-2023] [@cme-options-delta]
