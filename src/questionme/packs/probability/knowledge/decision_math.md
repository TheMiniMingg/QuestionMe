# Information theory and decision math

Paraphrased notes. Each bullet cites its source.

- Shannon entropy, minus the sum of p log p, measures the uncertainty of a distribution in bits (base 2); a forecast that adds no information leaves entropy unchanged. [@shannon-1948] [@cover-thomas-2006]
- Cross-entropy (log loss) scores probability forecasts and is minimised by the true probabilities; the Kullback-Leibler divergence is the excess loss from using the wrong distribution. [@cover-thomas-2006] [@gneiting-raftery-2007]
- Kelly showed that the bet fraction maximising the expected logarithm of wealth maximises the long-run growth rate, and that the achievable growth rate is tied to the information the bettor has. [@kelly-1956] [@cover-thomas-2006]
- For a bet won with probability p paying b to 1, the Kelly fraction is p minus (1 minus p) divided by b; betting about twice Kelly brings expected growth to roughly zero, and more than that makes it negative. [@thorp-2006] [@kelly-1956] [@luenberger-2014]
- Fractional Kelly trades some growth for much less volatility and drawdown, and protects against overestimating the edge. [@thorp-2006] [@maclean-ziemba-blazenko-1992]
- Wealth compounds multiplicatively, so for one investor over time the time-average growth rate matters, not the ensemble average across many parallel outcomes; a bet with positive expected value can still lose money on almost every path. [@peters-2019] [@kelly-1956]
- Von Neumann and Morgenstern showed that preferences meeting their axioms can be represented by maximising expected utility; concave utility expresses risk aversion. [@von-neumann-morgenstern-1944] [@mas-colell-whinston-green-1995, ch. 6]
- The Arrow-Pratt coefficient of absolute risk aversion, minus u''(w) over u'(w), measures how much expected value an investor gives up to avoid a small risk. [@pratt-1964] [@mas-colell-whinston-green-1995, ch. 6]
- People weigh losses more heavily than equal gains and judge outcomes relative to a reference point, which departs from expected-utility behaviour and affects how decisions to hold or cut losers are made. [@kahneman-tversky-1979] [@shefrin-statman-1985]
