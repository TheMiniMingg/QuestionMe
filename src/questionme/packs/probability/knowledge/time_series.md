# Time series and econometrics

Paraphrased notes. Each bullet cites its source.

- A series is (weakly) stationary when its mean, variance and autocovariances do not change over time; most price levels are not stationary, while returns usually are close to it. [@hamilton-1994] [@brockwell-davis-2016]
- The Dickey-Fuller test checks for a unit root; under the null the test statistic does not follow the usual t distribution, so special critical values are needed. [@dickey-fuller-1979] [@hamilton-1994, ch. 17]
- ARIMA models describe a series by autoregressive and moving-average terms after differencing to stationarity; Box-Jenkins practice identifies, estimates and then checks residuals for remaining structure. [@box-jenkins-2015] [@brockwell-davis-2016]
- Regressing one random walk on an independent random walk routinely gives high R-squared and large t-statistics with no real relationship (spurious regression); a low Durbin-Watson statistic alongside a high R-squared is the warning sign. [@granger-newbold-1974] [@phillips-1986]
- Two non-stationary series are cointegrated when some combination of them is stationary; Engle and Granger test this on the residuals of the levels regression with critical values that differ from the standard Dickey-Fuller ones, and an error-correction model then describes the return to equilibrium. [@engle-granger-1987] [@hamilton-1994, ch. 19]
- Pairs trading on historically co-moving stocks earned excess returns in the sample studied, but those profits declined over time, and pairs can stop converging. [@gatev-goetzmann-rouwenhorst-2006] [@do-faff-2010]
- Volatility clusters: large changes tend to follow large changes. Engle's ARCH model makes the conditional variance depend on past squared shocks, with an LM test for ARCH effects. [@engle-1982] [@hamilton-1994, ch. 21]
- GARCH(1,1) adds lagged variance; persistence alpha plus beta close to one means shocks to volatility decay slowly, and the long-run variance is omega divided by one minus alpha minus beta. [@bollerslev-1986] [@engle-2001-garch101]
- Residual checks after fitting any time-series model (autocorrelation, remaining ARCH effects) show whether structure was left in the errors. [@ljung-box-1978] [@box-jenkins-2015] [@brockwell-davis-2016]
