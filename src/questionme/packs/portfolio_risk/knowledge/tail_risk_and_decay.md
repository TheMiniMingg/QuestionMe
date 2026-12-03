# Tail risk, time decay and leveraged products

Paraphrased notes. Each bullet cites its source.

- Strategies that sell options or volatility earn steady premiums most of the time and lose large amounts in rare crashes, so average returns and volatility understate their risk. [@coval-shumway-2001] [@carr-wu-2009]
- Expected Shortfall measures the average loss beyond the VaR threshold and is coherent, so it shows the tail that VaR and averages hide. [@artzner-et-al-1999] [@bcbs-2019-market-risk]
- Every long option loses time value as expiry nears, and the loss accelerates close to expiry; a book of long options pays that decay every day, whether or not the underlying moves. [@hull-2021]
- Leveraged and inverse ETFs reset to their target multiple every day, so over longer periods their return can differ widely from the multiple of the index return, especially when the index is volatile. [@cheng-madhavan-2009] [@avellaneda-zhang-2010]
- Regulators have warned that most leveraged and inverse ETFs are designed for one-day holding and can lose money over longer holds even when the index moves in the expected direction. [@sec-finra-2009-leveraged-etfs] [@finra-notice-09-31]
