# State, ordering, retries and latency

Paraphrased notes. Each bullet cites its source.

- Clocks on different machines drift, so wall-clock timestamps from different sources cannot be trusted to order events closer together than the clock skew; logical clocks or a single sequencer give a safe order. [@lamport-1978] [@kleppmann-2017]
- Messages and calls can be delivered more than once even when sent once, so any operation that may be retried must be idempotent (doing it twice has the same effect as once), or be de-duplicated by a key. [@hohpe-woolf-2003] [@kleppmann-2017]
- An update written in several steps without a transaction or an atomic swap lets readers see a half-written state; publish by writing elsewhere and switching a pointer in one step (a transaction or an atomic rename). [@kleppmann-2017] [@postgresql-transactions-docs] [@posix-rename]
- When one request fans out to many calls, rare slow calls dominate: with 100 calls each slow 1% of the time independently, about 63% of requests wait on at least one slow call, so the 99th percentile of the whole request depends on the 99.99th percentile of each call. [@dean-barroso-2013] [@jalaparti-et-al-2013]
