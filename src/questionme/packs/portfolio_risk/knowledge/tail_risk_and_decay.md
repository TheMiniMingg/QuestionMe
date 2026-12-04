# Tail risk, time decay and leveraged products

Paraphrased notes. Each bullet cites its source.

- Strategies that sell options or variance earn a premium on average because they bear downside market risk, so average returns and volatility understate the return that risk requires. [@coval-shumway-2001] [@carr-wu-2009] [@jurek-stafford-2015]
- Expected Shortfall, the average loss beyond the VaR level (properly defined), is a coherent risk measure, unlike quantile-based VaR, which can fail subadditivity; Basel's revised market-risk standard uses it for internal models. [@artzner-et-al-1999] [@acerbi-tasche-2002] [@bcbs-2019-market-risk]
- A long option generally loses time value as expiry nears, and the loss tends to speed up close to expiry, most for at-the-money options; a book of long options pays that decay daily unless the underlying moves enough to offset it. [@hull-2021] [@oic-theta] [@schwab-theta-decay-2026]
- Leveraged and inverse ETFs reset to their target multiple every day, so over longer periods their return can differ widely from the multiple of the index return, especially when the index is volatile. [@cheng-madhavan-2009] [@avellaneda-zhang-2010]
- Regulators have warned that most leveraged and inverse ETFs are designed to meet their target multiple over a single day, are typically unsuitable for buy-and-hold investors, and can lose money over longer holds even when the index gains. [@sec-leveraged-inverse-etfs-2023] [@finra-notice-09-31]
