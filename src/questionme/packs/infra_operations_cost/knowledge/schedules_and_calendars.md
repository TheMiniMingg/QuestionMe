# Schedules, clocks and calendars

Paraphrased notes. Each bullet cites its source.

- A time zone's offset from UTC changes during the year where daylight saving applies, and some local times are skipped or occur twice on the change days. [@python-zoneinfo]
- The New York Stock Exchange's regular session closes at 4:00 p.m. Eastern time; the exchange is shut on its holidays and closes early on some days. [@nyse-hours]
- Alerts should fire on symptoms that matter, such as work that did not get done, rather than on every possible cause. [@beyer-2016]
- Work that may run twice, through a retry or a duplicate trigger, should be idempotent so the second run leaves the same result. [@kleppmann-2017]
