# Overfitting and validation

Paraphrased notes. Each bullet cites its source.

- With enough parameter combinations, a strategy with no real edge can be made to look excellent in-sample; the more variants tried, the higher the best in-sample Sharpe ratio expected from noise alone. [@bailey-et-al-2014-pseudo] [@bailey-lopez-de-prado-2014-dsr] [@harvey-liu-2015-backtesting]
- The probability of backtest overfitting can be estimated with combinatorially symmetric cross-validation, which checks how often the in-sample winner ranks below the median out of sample. [@bailey-et-al-2017-pbo] [@pbo-cran]
- A test period only counts as out-of-sample if no decision about the strategy (features, parameters, filters, even which idea to pursue) was made after looking at it. [@arnott-harvey-markowitz-2019] [@harvey-liu-2015-backtesting] [@bailey-et-al-2014-pseudo]
- Backtest Sharpe ratios should be haircut for the number of tests tried; the haircut is larger when many strategies were tried and the sample is short. [@harvey-liu-2015-backtesting] [@bailey-lopez-de-prado-2014-dsr]
- In a study of 97 published return predictors, portfolio returns were about 26% below their in-sample level after the original sample ended but before publication (an upper bound on what data mining explains), and about 58% below after publication; the further 32 points are attributed to investors trading on the published result. In-sample results overstate live results for both reasons. [@mclean-pontiff-2016] Later work finds the same post-publication decline in US anomaly returns [@chen-velikov-2023], while outside the US the decline is weaker and less reliable [@jacobs-muller-2020].
- Every result should be traceable to the exact code and settings that produced it. Rules that change part-way through a test period mean the result describes no single rule; results should be split by rule version or rerun with one version for the whole period. [@arnott-harvey-markowitz-2019] [@sandve-et-al-2013]
