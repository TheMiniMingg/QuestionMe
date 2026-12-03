# Overfitting and validation

Paraphrased notes. Each bullet cites its source.

- With enough parameter combinations, a strategy with no real edge can be made to look excellent in-sample; the more variants tried, the higher the best in-sample Sharpe ratio expected from noise alone. [@bailey-et-al-2014-pseudo] [@bailey-lopez-de-prado-2014-dsr]
- The probability of backtest overfitting can be estimated with combinatorially symmetric cross-validation, which checks how often the in-sample winner ranks below the median out of sample. [@bailey-et-al-2017-pbo]
- A test period only counts as out-of-sample if no decision about the strategy (features, parameters, filters, even which idea to pursue) was made after looking at it. [@arnott-harvey-markowitz-2019] [@harvey-liu-2015-backtesting]
- Backtest Sharpe ratios should be haircut for the number of tests tried; the haircut is larger when many strategies were tried and the sample is short. [@harvey-liu-2015-backtesting]
- Published anomaly returns fall after publication, by about a third relative to the in-sample period in one large study, which is a reminder that in-sample results overstate live results. [@mclean-pontiff-2016]
- Rules that change part-way through a test period mean the result describes no single rule; results should be split by rule version or rerun with one version for the whole period. [@arnott-harvey-markowitz-2019]
