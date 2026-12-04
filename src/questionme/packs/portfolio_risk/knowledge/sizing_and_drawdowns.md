# Position sizing and drawdown limits

Paraphrased notes. Each bullet cites its source.

- The Kelly criterion sizes a repeated bet to maximise long-run growth of capital; betting more than the growth-optimal fraction raises risk and lowers growth, and betting twice Kelly gives roughly zero growth above the risk-free rate (in the continuous approximation). [@kelly-1956] [@thorp-2006]
- Because the edge is estimated, full Kelly on a point estimate oversizes, and bets should be shrunk for that uncertainty; fractional Kelly trades some growth for smaller drawdowns. [@maclean-thorp-ziemba-2011] [@baker-mchale-2013]
- A drawdown limit can be built into the sizing rule itself, cutting exposure as losses approach the limit, rather than left as an emergency stop. [@grossman-zhou-1993] [@chekhlov-uryasev-zabarankin-2005]
- The expected maximum drawdown is deeper for strategies with more volatility relative to drift (measured in units of volatility, it scales roughly with one over the Sharpe ratio) and can only grow with the length of the track record, though slowly for a strategy with positive drift, so a limit set below what a strategy's own history shows is likely to be hit in normal operation. [@magdon-ismail-atiya-2004] [@goldberg-mahmoud-2014] [@rej-seager-bouchaud-2017] [@landolfi-2026]
