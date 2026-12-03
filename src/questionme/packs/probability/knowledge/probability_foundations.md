# Probability foundations

Paraphrased notes. Each bullet cites its source.

- Counting arguments (permutations, combinations, inclusion-exclusion) give exact probabilities for discrete set-ups; the number of ways to choose k of n items is n!/(k!(n-k)!), and miscounting ordered versus unordered outcomes is the classic error. [@feller-1968] [@blitzstein-hwang-2019]
- The probability of A given B is P(A and B)/P(B); it is not the probability of B given A, and confusing the two (the prosecutor's fallacy) turns a rare-but-accurate signal into false confidence. [@blitzstein-hwang-2019]
- Bayes' theorem updates a prior probability with the likelihood of the evidence: P(A|B) = P(B|A)P(A)/P(B), with P(B) summed over every way B can happen; when the base rate P(A) is small, even an accurate signal yields a modest posterior. [@blitzstein-hwang-2019] [@casella-berger-2002]
- Expectation is linear whether or not variables are independent, but variance adds only for uncorrelated variables: Var(X+Y) = Var(X) + Var(Y) + 2Cov(X,Y). [@grimmett-stirzaker-2020]
- Covariance and correlation measure linear association only; zero correlation does not imply independence, and a nonlinear dependence can have correlation near zero. [@grimmett-stirzaker-2020]
- The moment generating function E[exp(tX)], where it exists in a neighbourhood of zero, determines the distribution and yields its moments by differentiation; heavy-tailed distributions such as the Student-t and lognormal-type tails may have no MGF, and some moments are infinite. [@casella-berger-2002]
- Common building blocks: the binomial counts successes in fixed trials, the Poisson counts rare events in an interval, the exponential gives waiting times between Poisson events, and the lognormal arises when log changes are normal. [@blitzstein-hwang-2019]
- The law of large numbers says sample averages converge to the expected value when that expectation exists; for distributions without a finite mean, such as the Cauchy, the sample mean never settles. [@grimmett-stirzaker-2020] [@durrett-2019]
- The central limit theorem says a standardised sum of independent, identically distributed variables with finite variance tends to a normal distribution; how fast depends on skew and tails, and with infinite variance it fails. [@durrett-2019] [@casella-berger-2002]
- The Berry-Esseen theorem bounds the CLT error by a constant times the third absolute moment over the cube of the standard deviation times the square root of n, so strongly skewed returns need far larger samples before a normal approximation is safe. [@durrett-2019]
