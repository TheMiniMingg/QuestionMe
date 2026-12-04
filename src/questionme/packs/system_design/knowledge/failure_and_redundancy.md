# Failure, redundancy and degraded modes

Paraphrased notes. Each bullet cites its source.

- A complex system always runs with some latent faults; failures come from several small faults lining up, so asking which single component's failure stops an output is a necessary but not sufficient test. [@cook-1998] [@reason-2000]
- Reliability design starts by finding the components whose failure stops a critical output, then adds redundancy, a fallback or at least a fast alert for each; a dependency with no fallback is a single point of failure. [@aws-well-architected-reliability] [@beyer-et-al-2016-sre]
- Each integration point (a call to another service, feed or database) is a place a system can hang or fail; it needs a timeout, and repeated failures should trip a circuit breaker so callers stop waiting on a dead dependency. [@nygard-2018] [@fowler-2014-circuit-breaker] [@azure-circuit-breaker]
- When a dependency is down, the system should do something chosen in advance: stop, or carry on with stale, alternate or reduced results that are marked as such. Doing neither by design means the behaviour is whatever the code happens to do. [@nygard-2018] [@aws-well-architected-reliability] [@ulrich-2016-cascading-failures]
- Retries without a limit, backoff and jitter can turn a brief outage into an overload, because every client retries at once. [@brooker-2019-backoff] [@ulrich-2016-cascading-failures]
