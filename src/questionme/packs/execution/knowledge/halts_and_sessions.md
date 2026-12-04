# Halts, circuit breakers and session times

Paraphrased notes. Each bullet cites its source.

- Market-wide circuit breakers halt trading for 15 minutes when the S&P 500 falls 7% (Level 1) or 13% (Level 2) from the prior close before 3:25 p.m. Eastern, and for the rest of the day at 20% (Level 3). [@investor-gov-circuit-breakers] [@nyse-mwcb-faq]
- Single stocks have Limit Up-Limit Down bands set around their average price over the preceding five minutes (5%, 10%, 20% or the lesser of $0.15 and 75%, by tier and price); trades cannot print outside the band, and if the price reaches the band and does not come back inside within 15 seconds, trading pauses for five minutes. The bands double in the last 25 minutes of the session for Tier 1 stocks (S&P 500, Russell 1000 and some exchange-traded products) and for Tier 2 stocks at or below $3.00. LULD applies only during regular trading hours, 9:30 a.m. to 4:00 p.m. Eastern, so pre-market and after-hours trades have no such bands. [@investor-gov-circuit-breakers] [@luld-plan]
- During a halt or pause, resting orders and stops cannot execute, and the first price afterwards can gap well past a stop level. [@investor-gov-circuit-breakers] [@investor-gov-order-types]
- On early-close days options trading ends early and the exercise decision deadline moves with it, so end-of-day jobs and expiry plans must use that day's real close. [@finra-2026-early-close-cutoff] [@cboe-hours-holidays] [@finra-rn-10-36]
- US exchanges publish their holiday and early-close calendars a year or more ahead, so session times can be read from a calendar rather than hard-coded. [@nyse-hours-calendars] [@nasdaq-holidays]
