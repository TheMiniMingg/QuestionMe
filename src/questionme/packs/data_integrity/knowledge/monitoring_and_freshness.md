# Monitoring, freshness and silent failure

Paraphrased notes. Each bullet cites its source.

- Monitoring should alert on symptoms users would notice (wrong or missing output, latency, errors, saturation), not only on causes, and every alert should need a person to act. [@beyer-et-al-2016-sre] [@limoncelli-et-al-2014]
- A system that only reports errors it raises will miss failures that produce no error, such as a feed that keeps returning yesterday's file; freshness (time since the data last changed) needs its own check. [@beyer-et-al-2016-sre] [@polyzotis-et-al-2019]
- Timeliness is one of the dimensions data consumers judge quality by, next to accuracy, completeness and consistency; data can be accurate and still useless if it is out of date for the decision. [@wang-strong-1996] [@batini-et-al-2009]
- Carrying the last known value forward is a common way to fill gaps, but a carried value displayed with the time of the latest fetch looks fresh when it is not; each value needs its own as-of time. [@wang-strong-1996] [@polyzotis-et-al-2019]
- Data providers throttle clients; the SEC, for example, caps automated EDGAR access at 10 requests per second, asks clients to declare a User-Agent, and may block clients that exceed the limit. A throttled or blocked request must be recorded as a failure, not as "no new data". [@sec-edgar-access] [@sec-developer-resources]
- A check that reads the same source, cache or code path as the thing it checks shares its failures, so it can pass while both are wrong; independent checks use a separate source or path. [@breck-et-al-2017] [@sculley-et-al-2015] [@knight-leveson-1986]
