# Volatility targeting, trend following and rebalancing

Paraphrased notes. Each bullet cites its source.

- Volatility-targeting strategies scale exposure inversely to recent realised volatility, so they cut risk after volatility rises and add it back as it falls. [@harvey-et-al-2018] [@moreira-muir-2017]
- Time-series momentum (trend following) goes long assets whose own past returns over a lookback were positive and short those with negative returns; the signal flips when the lookback return changes sign. [@moskowitz-ooi-pedersen-2012] [@hurst-ooi-pedersen-2017]
- Constant-mix (fixed-weight) strategies rebalance by selling what has risen and buying what has fallen, which supplies liquidity against the move. [@perold-sharpe-1988]
- Leveraged and inverse ETFs rebalance daily in the direction of the day's move, in an amount proportional to assets times (leverage squared minus leverage) times the return. [@cheng-madhavan-2009]
- Flow-driven trades that are unrelated to information move prices, which then revert: mutual funds forced to sell by outflows push down the prices of what they hold. [@coval-stafford-2007]
