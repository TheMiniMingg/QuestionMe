# Halts, circuit breakers and session times

Paraphrased notes. Each bullet cites its source.

- Market-wide circuit breakers halt trading for 15 minutes when the S&P 500 falls 7% (Level 1) or 13% (Level 2) from the prior close before 3:25 p.m. Eastern, and for the rest of the day at 20% (Level 3). [@investor-gov-circuit-breakers]
- Single stocks have Limit Up-Limit Down bands around their recent average price; if the price stays outside the band for 15 seconds, trading pauses for five minutes, and the bands double in the last 25 minutes for some stocks. [@investor-gov-circuit-breakers]
- During a halt or pause, resting orders and stops cannot execute, and the first price afterwards can gap well past a stop level. [@investor-gov-circuit-breakers] [@investor-gov-order-types]
- On early-close days options trading ends early and the exercise decision deadline moves with it, so end-of-day jobs and expiry plans must use that day's real close. [@finra-2026-early-close-cutoff]
- US exchanges publish their holiday and early-close calendars a year or more ahead, so session times can be read from a calendar rather than hard-coded. [@nyse-hours-calendars]
