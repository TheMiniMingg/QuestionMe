# International sleeve: ADR gap trades and Japan holdings

As of 2026-11-30.

**ADR gap trades.** `gap.py` compares each ADR's US close with the value of
the home shares it represents (home close x ratio / exchange rate). When the
ADR is more than 2% away from that value we trade the ADR toward it and
close the trade when the gap is gone. We only trade the ADRs; the account
cannot trade in Hong Kong. Today's run (27 November closes) says buy ZZHK,
50% cheap, and sell ZZJP, 2.7% rich.

**Japan sleeve.** Six Tokyo-listed stocks held through a Tokyo broker. See
`ytd_report.md` for this year's results and the December plan.
