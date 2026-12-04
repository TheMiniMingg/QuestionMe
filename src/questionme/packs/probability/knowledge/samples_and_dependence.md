# Small samples, overlapping windows and dependence

Paraphrased notes. Each bullet cites its source.

- The usual normal-approximation (Wald) interval for a proportion such as a win rate performs badly for small samples and for rates near 0 or 1; the Wilson score interval has much better coverage and is a recommended default. [@brown-cai-dasgupta-2001] [@wilson-1927]
- With 12 trades and 4 wins, the 95% Wilson interval for the win rate runs from roughly 14% to 61%, wide enough to include most breakeven rates; small samples rarely distinguish skill from luck. [@wilson-1927] [@brown-cai-dasgupta-2001]
- When returns are measured over windows longer than the sampling step (for example 20-day returns sampled daily), consecutive observations share most of their data, so they are strongly autocorrelated and the naive standard errors are far too small. [@hansen-hodrick-1980] [@valkanov-2003]
- Heteroskedasticity- and autocorrelation-consistent (HAC) standard errors, such as Newey-West, correct for this dependence; with overlapping horizons the lag length should be at least the overlap. [@newey-west-1987] [@hansen-hodrick-1980]
- The bootstrap estimates the sampling distribution of a statistic by resampling the data; for time series with dependence, block methods such as the stationary bootstrap resample blocks of consecutive observations to keep that dependence. [@efron-1979] [@politis-romano-1994]
- The standard error of an estimated Sharpe ratio depends on sample length and on return autocorrelation; annualising a Sharpe ratio by the square root of time is only valid when returns are independent. [@lo-2002] [@opdyke-2007]
- Summary statistics assume the data are independent draws from one fixed distribution (fixed location and spread); the NIST handbook advises checking these assumptions, for example with run-sequence and lag plots, before trusting any summary, and a small sample makes every estimate noisy. [@nist-sematech-handbook] [@casella-berger-2002]
