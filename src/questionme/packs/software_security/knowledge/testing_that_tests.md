# Tests that actually test

Paraphrased notes. Each bullet cites its source.

- Line coverage says which code ran, not whether a test would notice it being wrong; across large Java projects coverage had a low to moderate correlation with how many seeded faults a suite caught once suite size was controlled for. [@inozemtseva-holmes-2014]
- Mutation testing seeds small changes (flip a comparison, change a constant) and counts how many the tests catch; a surviving mutant that is not equivalent to the original marks code whose behaviour no test pins down. [@jia-harman-2011]
- A test with no assertion, or one that only checks that no exception was raised or that a mock returned what it was told to, passes whatever the code computes; it adds coverage without adding fault detection. [@inozemtseva-holmes-2014]
- Flaky tests (passing and failing on the same code) are common; frequent causes are async waits, concurrency, test order dependence and reliance on time or the network. Re-running until green hides real failures among them. [@luo-et-al-2014-flaky]
- In a study of production failures in distributed data systems, almost all catastrophic failures (92%) came from mishandled non-fatal errors, many through handlers that ignored the error, only logged it, or were marked TODO; simple tests of the error paths would have caught many. Unhandled exceptional conditions are now a listed top risk (A10:2025). [@yuan-et-al-2014] [@owasp-top10-2025]
