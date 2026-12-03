# Reliability of chained services

Paraphrased notes. Each bullet cites its source.

- A service cannot be more available than the critical dependencies it needs, so its availability is bounded by theirs combined. [@treynor-et-al-2017]
- Retries at several layers of a call stack multiply: each layer retrying a few times can turn one failing call into hundreds of attempts at the bottom. [@brooker-retries]
- Exponential backoff with random jitter spreads retries out so clients do not retry in synchronised waves. [@brooker-retries]
- The slowest few percent of operations grow with scale and dominate the time of work that waits on many parts. [@dean-barroso-2013]
- Integration points without timeouts and circuit breakers let a slow or failing dependency spread failure to its callers. [@nygard-2018]
