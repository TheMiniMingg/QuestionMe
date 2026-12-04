# Volatility targeting, trend following and rebalancing

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- Volatility-targeting strategies scale exposure inversely to recent realised volatility, so they cut risk after volatility rises and add it back as it falls; doing so has raised risk-adjusted returns for risk assets and reduced extreme outcomes. [@harvey-et-al-2018] [@moreira-muir-2017]
- Time-series momentum (trend following) goes long assets whose own return over a lookback (often 12 months) was positive and short those whose return was negative, so the position flips when the lookback return changes sign. [@moskowitz-ooi-pedersen-2012] [@kim-tse-wald-2016]
- Much of time-series momentum's record comes from scaling positions by volatility: without that scaling its returns are close to buy-and-hold, so a trend signal alone is weaker evidence than the strategy's history suggests. [@kim-tse-wald-2016] [@huang-et-al-2020]
- Constant-mix (fixed-weight) strategies rebalance by selling what has risen and buying what has fallen, which supplies liquidity against the move; they do best in trendless but volatile markets, and rebalancing's purpose is to control risk against the target mix rather than to raise returns. [@perold-sharpe-1988] [@jaconetti-kinniry-zilbering-2010]
- Leveraged and inverse ETFs rebalance near the close in the same direction as the day's move, by an amount proportional to assets times (leverage squared minus leverage) times the day's return; the flow can add to late-day moves, though it has not been shown to disrupt markets. [@cheng-madhavan-2009] [@tuzun-2013]
- Trades forced by fund flows rather than information move prices temporarily: funds with outflows sell what they hold and push its price down, and flow-driven price pressure reverses over the following months and years. [@coval-stafford-2007] [@lou-2012]
