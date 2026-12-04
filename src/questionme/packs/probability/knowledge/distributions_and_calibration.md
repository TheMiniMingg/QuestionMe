# Fat tails, calibration, base rates and sizing

Paraphrased notes. Each bullet cites its source.

- Asset returns are fat-tailed: extreme moves happen far more often than a normal distribution predicts, and this has been documented since the 1960s for commodity and stock prices. [@mandelbrot-1963] [@cont-2001]
- Other stylised facts of returns include volatility clustering, gain/loss asymmetry and slowly decaying autocorrelation in absolute returns, while raw returns show little linear autocorrelation. [@cont-2001] [@ding-granger-engle-1993]
- Risk measures that assume normal returns (for example a value at risk scaled from a standard deviation) understate tail losses when kurtosis is high or returns are skewed. [@cont-2001] [@bailey-lopez-de-prado-2014-dsr]
- The Brier score, the mean squared difference between forecast probabilities and outcomes, rewards forecasts that are both calibrated and sharp; probabilities that are never scored against outcomes cannot be shown to be calibrated. [@brier-1950] [@murphy-1973] [@gneiting-raftery-2007]
- People judging likelihood often neglect base rates and treat the probability of the evidence given a hypothesis as if it were the probability of the hypothesis given the evidence. [@tversky-kahneman-1974] [@bar-hillel-1980]
- The Kelly criterion sizes a bet to maximise long-run growth of capital; the optimal fraction grows with the estimated edge, so overestimating the edge leads to over-betting, and betting about twice the Kelly fraction drives growth to roughly zero. [@kelly-1956] [@thorp-2006]
- Because the edge is estimated with error, practitioners often bet a fraction of the Kelly amount; sizing from a point estimate whose confidence interval includes zero edge risks steady losses. [@thorp-2006] [@maclean-ziemba-blazenko-1992]
