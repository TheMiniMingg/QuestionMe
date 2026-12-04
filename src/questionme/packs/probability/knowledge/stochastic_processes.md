# Advanced probability and stochastic processes

Paraphrased notes. Each bullet cites its source. Stochastic calculus itself lives in the derivatives pack.

- Measure-theoretic probability models information as a filtration, an increasing family of sigma-algebras; a decision rule may depend only on what is in the filtration at the time, which is the formal statement of no look-ahead. [@williams-1991] [@shreve-2004]
- A martingale is a process whose expected next value, given current information, equals its current value; a fair game's wealth is a martingale. [@williams-1991] [@grimmett-stirzaker-2020]
- The optional stopping theorem says that, under conditions such as a bounded stopping time, or bounded increments together with a stopping time of finite expectation, no stopping rule turns a martingale into a positive expected gain; doubling strategies appear to break it only by assuming unlimited capital and time. [@williams-1991] [@grimmett-stirzaker-2020]
- In the gambler's ruin problem a player with finite capital facing an opponent with far more, at fair or unfavourable odds, is eventually ruined with probability close to one. [@feller-1968] [@blitzstein-hwang-2019]
- A Markov chain's future depends on the present state only; its transition matrix gives multi-step probabilities by matrix powers, and an irreducible aperiodic chain has a unique stationary distribution. [@norris-1997] [@grimmett-stirzaker-2020]
- The expected time spent in a state before leaving is one over the exit probability per step, so estimated regime durations are highly sensitive to small errors in rare transition probabilities. [@norris-1997] [@hamilton-1994, ch. 22]
- Hamilton's regime-switching model lets the parameters of a time series depend on an unobserved Markov state and infers the probability of each state from the data. [@hamilton-1989] [@kim-nelson-1999]
- A Poisson process counts events arriving independently at a constant rate; waiting times are exponential, and the number of events in an interval is Poisson-distributed. [@grimmett-stirzaker-2020] [@blitzstein-hwang-2019]
- A compound Poisson process adds random jump sizes at Poisson arrival times; mixing it with diffusion gives jump-diffusion models in which prices can gap. [@grimmett-stirzaker-2020] [@shreve-2004]
- A change of measure (Radon-Nikodym derivative; Girsanov's theorem for Brownian motion) reweights probabilities while keeping the same possible paths; risk-neutral probabilities are obtained this way, so they price claims but do not forecast real-world frequencies. [@shreve-2004] [@bjork-2009]
