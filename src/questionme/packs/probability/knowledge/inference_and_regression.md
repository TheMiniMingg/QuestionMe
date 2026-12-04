# Inference and regression

Paraphrased notes. Each bullet cites its source.

- A p-value is the probability, under the null hypothesis and the model's assumptions, of data at least as extreme as observed; it is not the probability the hypothesis is true, and it does not measure the size or importance of an effect. [@wasserstein-lazar-2016] [@greenland-et-al-2016]
- Statistical significance and economic significance differ: with enough data a negligible effect becomes significant, so the effect size and its interval belong next to every test. [@ziliak-mccloskey-2008] [@wasserstein-lazar-2016]
- Power is the probability a test detects an effect of a given size; a non-significant result from an underpowered test is weak evidence of no effect. [@casella-berger-2002] [@cohen-1988] [@greenland-et-al-2016]
- Ordinary least squares gives unbiased coefficients under exogeneity, but its usual standard errors also assume uncorrelated residuals with constant variance. [@wooldridge-2020] [@white-1980]
- White's heteroskedasticity-consistent covariance estimator gives valid standard errors when residual variance changes with the regressors, and the Breusch-Pagan test detects that pattern. [@white-1980] [@breusch-pagan-1979]
- Newey-West standard errors stay valid under both heteroskedasticity and autocorrelation up to a chosen lag, which overlapping returns and persistent regressors require. [@newey-west-1987] [@wooldridge-2020]
- The Ljung-Box statistic tests whether a group of residual autocorrelations is jointly zero. [@ljung-box-1978] [@brockwell-davis-2016]
- Logistic regression models the log-odds of a binary outcome; with fewer than about ten events per estimated parameter, coefficients are biased and their confidence intervals unreliable. [@peduzzi-et-al-1996] [@harrell-2015]
- When a predictor perfectly separates the outcomes, logistic maximum-likelihood estimates do not exist (they diverge), which software may report as huge coefficients rather than as an error. [@harrell-2015] [@albert-anderson-1984]
- Maximum-likelihood estimators are consistent and asymptotically normal under regularity conditions, and invariant to reparameterisation; the conditions fail when the true parameter is on the boundary of its space or the sample is small. [@casella-berger-2002] [@self-liang-1987]
- Bayesian inference combines a prior with the likelihood to give a posterior; with a conjugate normal model the posterior mean is a precision-weighted average of prior mean and data mean, so a tight prior or little data lets the prior dominate. [@gelman-et-al-2013] [@casella-berger-2002]
- Priors should be stated and their influence checked by refitting under reasonable alternatives (prior sensitivity analysis). [@gelman-et-al-2013] [@berger-1985]
