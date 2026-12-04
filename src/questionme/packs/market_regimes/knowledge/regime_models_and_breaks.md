# Regime models and structural breaks

Paraphrased notes. Each bullet cites its source.

- A Markov-switching model lets a series switch between states, such as expansion and recession, with (in the basic model) fixed probabilities of moving between them; the states are not observed and are inferred from the data. [@hamilton-1989] [@hamilton-1994] [@mathworks-markov-switching]
- Filtered regime probabilities use only data up to each date; smoothed probabilities use the whole sample, including the future. Only filtered probabilities were available to a decision at the time. [@kim-1994] [@hamilton-1994] [@hamilton-2005-regime-switching] [@statsmodels-markov-switching]
- Equity returns show at least a high-volatility, high-correlation regime and a calmer one (one study of stocks and bonds needed four). Allowing for regimes can change the best allocation a lot in some settings, such as when bonds or cash are available, and little in others, such as an all-equity portfolio. [@ang-bekaert-2002] [@guidolin-timmermann-2007]
- The Chow test checks whether regression coefficients differ before and after a known break date with an F test (or its Wald and likelihood-ratio forms). [@chow-1960] [@stata-estat-sbknown]
- If the break date is chosen by searching for the largest statistic, the ordinary F critical values do not apply; tests with an unknown break date need their own, larger critical values. [@andrews-1993] [@stata-estat-sbsingle]
- Several breaks can be estimated and tested together, with their dates and confidence intervals. [@bai-perron-1998] [@zeileis-et-al-2003]
