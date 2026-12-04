# Schedules, clocks and calendars

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- A time zone's offset from UTC changes during the year where daylight saving applies, so on the change days some local times never happen and others happen twice; a fixed UTC schedule therefore runs at different local times in summer and winter. [@python-zoneinfo] [@pep-495]
- US equity regular trading runs from 9:30 a.m. to 4:00 p.m. Eastern time; the exchanges are shut on market holidays and close early, at 1:00 p.m., on some days such as the day after Thanksgiving and Christmas Eve. [@nyse-hours] [@nasdaq-trader-holidays]
- Alerts should fire on symptoms that need a person to act, such as work that did not get done, rather than on every possible cause, and every page should be actionable. [@ewaschuk-sre-monitoring] [@prometheus-alerting]
- Work that may run twice, through a retry or a duplicate trigger, should be idempotent: a client-supplied request identifier lets the server recognise the repeat and return the original result instead of acting again. [@featonby-2021] [@stripe-idempotency]
