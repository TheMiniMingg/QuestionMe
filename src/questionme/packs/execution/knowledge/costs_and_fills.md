# Paper fills, real fills and implementation shortfall

Paraphrased notes. Each bullet cites its source.

- Implementation shortfall is the gap between a paper portfolio traded at decision-time prices and the real one: it includes spread, market impact, delay and the cost of orders that never fill. [@perold-1988] [@kissell-2013]
- Optimal execution trades off market impact, which grows with trading speed, against the risk of prices moving while the order works. [@almgren-chriss-2001] [@cartea-jaimungal-penalva-2015, ch. 6]
- Quoted option spreads are wide relative to price, and traders who time their orders pay effective spreads well below the quoted spread; assuming a fill at the mid or at the quoted touch are both assumptions to test against real fills. [@muravyev-pearson-2020] [@mayhew-2002]
- A market order executes at the best available price, which can be far from the last trade or the displayed quote when the market is moving or thin; a limit order caps the price but may not fill. [@investor-gov-order-types] [@harris-2003, ch. 4]
- Bid-ask spreads follow an intraday pattern, widest right after the open and narrowing during the day, so the same order costs more in the first minutes. [@mcinish-wood-1992] [@chan-chung-johnson-1995]
- Orders larger than the displayed size at the best price walk the book or wait, and their cost grows with size relative to available liquidity. [@harris-2003] [@almgren-chriss-2001]
- A record that counts signals whose orders never filled, or fills at prices the order never reached, measures the signal, not the trading; the shortfall includes the missed trades. [@perold-1988] [@kissell-2013]
