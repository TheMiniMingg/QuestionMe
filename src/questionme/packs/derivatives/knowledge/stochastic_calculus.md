# Stochastic calculus and the assumptions behind the models

Paraphrased notes. Each bullet cites its source.

- Brownian motion has independent, normally distributed increments whose variance grows linearly with time, and continuous paths that are nowhere differentiable; it is the building block for continuous-time price models. [@shreve-2004] [@oksendal-2003]
- A stochastic differential equation describes a process by a drift term and a diffusion term driven by Brownian motion; Ito defined the integral that gives such equations meaning. [@ito-1951] [@oksendal-2003]
- Ito's lemma is the chain rule for functions of such processes: because squared Brownian increments are of order dt, the change in a smooth function picks up a second-derivative term of one half times the second derivative times the variance rate. [@ito-1951] [@shreve-2004]
- Geometric Brownian motion, where returns have constant drift and constant volatility, gives log-normally distributed prices; applying Ito's lemma to the log price shows the median growth rate is the drift minus half the variance. [@shreve-2004] [@hull-2021]
- Black-Scholes follows from geometric Brownian motion plus continuous, costless hedging, constant volatility and rate, and no jumps; under those assumptions the option is replicated exactly and priced as an expectation under the risk-neutral measure. [@black-scholes-1973] [@shreve-2004]
- When the price can jump, the option can no longer be hedged perfectly with the stock alone; Merton's jump-diffusion model adds jumps and prices them, giving fatter tails and a smile. [@merton-1976] [@cont-tankov-2004]
- When volatility itself is random, as in the Heston model, implied volatility varies by strike and the skew depends on the correlation between volatility and price. [@heston-1993] [@gatheral-2006, ch. 2-3]
- Real hedging is discrete and costly, so the exact replication argument holds only approximately; errors are largest when prices gap. [@boyle-emanuel-1980] [@derman-taleb-2005]
