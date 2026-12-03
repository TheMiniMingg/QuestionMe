# Multiple testing and selection

Paraphrased notes. Each bullet cites its source.

- If many hypotheses are each tested at the 5% level, some will pass by chance alone; with 20 independent tests of true nulls, the chance that at least one passes is about 64%. Results must be judged against how many things were tried. [@holm-1979] [@benjamini-hochberg-1995]
- Holm's step-down procedure controls the family-wise error rate (the chance of any false positive) and is uniformly more powerful than the plain Bonferroni correction. [@holm-1979]
- The Benjamini-Hochberg procedure controls the false discovery rate, the expected share of false positives among the results declared significant; it is less strict than family-wise control and suits screening many candidate signals. [@benjamini-hochberg-1995]
- In empirical finance hundreds of return factors have been published; accounting for that volume of testing, a new factor needs a t-statistic well above the usual 2.0 (around 3.0) to be credible. [@harvey-liu-zhu-2016]
- When the same data set is reused to search over many models, the best model's performance must be judged against the whole search; White's reality check tests whether the best of many rules beats a benchmark once the search is accounted for. [@white-2000]
- A p-value does not measure the probability that a hypothesis is true or the size of an effect, and a result should not be reported only because it crossed a threshold; how many analyses were run must be disclosed. [@wasserstein-lazar-2016]
