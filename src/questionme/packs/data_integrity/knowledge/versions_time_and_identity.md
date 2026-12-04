# Versions, time and identity

Paraphrased notes. Each bullet cites its source.

- Machine learning and data systems accumulate hidden dependencies: when an upstream input or configuration changes, downstream consumers change behaviour without any code change of their own. [@sculley-et-al-2015] [@amershi-et-al-2019]
- Records should carry the version of the rule or code that produced them, so that results can be split by version and a change in behaviour traced to its cause. [@sculley-et-al-2015] [@breck-et-al-2017] [@w3c-prov-dm-2013]
- Timestamps without a time zone are ambiguous, and fixed offsets break across daylight saving changes; IANA zone names (for example America/New_York) handle these transitions, and the zone rules themselves change, so the tz database must be kept current. [@python-zoneinfo] [@iana-tz]
- US exchanges close on set holidays and close early on some days (typically 1:00 p.m. ET for equities); a schedule that assumes every weekday is a full session will run on closed days and mis-time early closes. [@nyse-hours-calendars] [@nasdaq-holidays]
- Processing the same input twice should give the same result (idempotence); with at-least-once delivery, duplicates are expected and must be removed by a stable key. [@kleppmann-2017] [@aws-sqs-at-least-once]
- Economic data are revised after first release, and vintage archives keep each published version so that a value can be read as it was known on a given date. [@alfred] [@croushore-stark-2001]
