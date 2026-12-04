# Pricing models and their inputs

Paraphrased notes. Each bullet cites its source.

- The Black-Scholes model prices European options on a non-dividend-paying stock assuming constant volatility and rate and continuous trading; its inputs are spot, strike, time, rate and volatility. [@black-scholes-1973] [@merton-1973]
- Merton extended the model to continuous dividend yields and showed that an American call on a stock paying no dividends should never be exercised early, so it is worth the same as the European call. [@merton-1973] [@hull-2021, Properties of stock options chapter]
- Black's 1976 model prices options on futures and forwards; it uses the futures price in place of spot and discounts at the risk-free rate. [@black-1976] [@hull-2021, Futures options and Black's model chapter]
- American options, which can be exercised early, are commonly priced with a binomial tree that checks at each node whether exercising beats holding; the tree converges to the continuous-time price as the number of steps grows. [@cox-ross-rubinstein-1979] [@hull-2021]
- Early exercise of an American put can be optimal even without dividends when it is deep in the money, so a European formula underprices such puts. [@hull-2021] [@merton-1973]
- Put-call parity ties European call and put prices with the same strike and expiry to the stock and a bond; for American options only upper and lower bounds hold. [@stoll-1969] [@hull-2021]
- In practice volatility time is often counted in trading days while interest is counted in calendar days, because return variance is generated mostly when markets are open. [@hull-2021] [@french-roll-1986]
- Stock return variance per hour is much lower over weekends and exchange holidays than during trading hours, which suggests that most variance comes from trading itself rather than from the arrival of public news alone. [@french-roll-1986] [@oldfield-rogalski-1980]
- For an at-the-money option, the price is approximately 0.4 times spot times volatility times the square root of time, which gives a quick way to back out implied volatility or an implied move from an at-the-money straddle. [@brenner-subrahmanyam-1988] [@corrado-miller-1996]
- Implied volatility is backed out of a quoted option price; when quotes are wide or stale, small changes in the price used (bid, ask or mid) move implied volatility a lot, and equity option bid-ask spreads are wide relative to price. [@hull-2021] [@mayhew-2002]
- Since the 1987 crash, index option implied volatility has varied systematically with strike (the smile or skew), with out-of-the-money puts priced at higher implied volatility than at-the-money options; a single volatility cannot price every strike. [@rubinstein-1994] [@hull-2021]
- Pricing an option away from the money with the at-the-money volatility therefore misprices it, and Greeks from a flat volatility differ from those that account for how volatility moves with the underlying. [@hull-2021] [@rubinstein-1994]
