# Reliability of chained services

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- A service cannot be more available than the critical dependencies it needs: with independent hard dependencies called in series its availability is at most the product of theirs (three at 99.99% give about 99.97%). [@treynor-et-al-2017] [@aws-wa-availability]
- Retries at several layers of a call stack multiply: with five layers each trying three times, one failing call becomes 243 attempts at the bottom, so retries should happen at one layer and be capped, for example with a per-request limit and a retry budget for the whole server. [@brooker-retries] [@ulrich-sre-cascading]
- Retries should back off exponentially with random jitter, so that clients that failed together do not retry together in synchronised waves. [@brooker-backoff-2015] [@ulrich-sre-cascading]
- The slowest few percent of operations dominate the time of work that waits on many parts: when a request fans out to many servers, rare slow responses become common (one slow call in a hundred becomes about one request in ten when each waits on ten calls). [@dean-barroso-2013] [@brooker-tail-2021]
- Calls to a dependency without timeouts and circuit breakers let a slow or failing dependency tie up the caller's resources and spread the failure; a circuit breaker stops calling a failing dependency for a while and fails fast instead. [@fowler-circuit-breaker] [@azure-circuit-breaker]
