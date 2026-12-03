# Tail and risk math

Paraphrased notes. Each bullet cites its source.

- Asset returns have heavier tails than the normal distribution, and extreme moves come far more often than a normal model implies. [@cont-2001] [@mandelbrot-1963]
- Value at Risk at level alpha is the loss threshold exceeded with probability one minus alpha over the horizon; it says nothing about how large losses beyond it are. [@mcneil-frey-embrechts-2015]
- A coherent risk measure is monotone, subadditive, positively homogeneous and translation invariant; VaR can fail subadditivity, so merging two books can appear to raise risk, while Expected Shortfall is coherent. [@artzner-et-al-1999]
- Expected Shortfall is the average loss in the worst one-minus-alpha share of outcomes; the Basel market-risk framework moved from 99% VaR to 97.5% Expected Shortfall to capture tail risk. [@bcbs-2019-market-risk]
- A VaR model can be backtested by counting exceedances: Kupiec's proportion-of-failures test checks their frequency, and Christoffersen's test adds whether they cluster in time. [@kupiec-1995] [@christoffersen-1998]
- Extreme value theory gives the limiting distributions of maxima (Fisher-Tippett-Gnedenko) and, for exceedances over a high threshold, the generalised Pareto distribution (Pickands-Balkema-de Haan); peaks-over-threshold fits use it to extrapolate beyond the data. [@embrechts-kluppelberg-mikosch-1997] [@pickands-1975] [@balkema-de-haan-1974]
- Empirical quantiles far in the tail rest on very few observations and are unstable; EVT estimates come with wide intervals that should be reported. [@embrechts-kluppelberg-mikosch-1997] [@mcneil-frey-embrechts-2015]
- Sklar's theorem says any joint distribution splits into its marginal distributions and a copula that carries the dependence. [@sklar-1959]
- The Gaussian copula has no tail dependence, so it understates the chance of joint extremes; its use for default correlation in credit products shows how a convenient dependence model can hide joint tail risk. [@li-2000] [@embrechts-mcneil-straumann-2002]
- Linear correlation is a full description of dependence only for elliptical distributions; outside them, correlation can mislead about joint extremes. [@embrechts-mcneil-straumann-2002]
- Correlations between equity markets increase in bear markets and extreme down moves, not in extreme up moves, so diversification measured in normal periods is weakest when it is needed; stress days should be picked by the market, since picking a book's own worst days biases the measured correlation between its parts downward. [@longin-solnik-2001]
