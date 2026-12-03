# Trading journal (DEMO account)

This is my swing-trading journal for 2025. Every ticker here is a made-up DEMO or ZZ name and
every number is fake; it ships with QuestionMe as an example.

I trade a rules-based breakout system (see `rules.md`). Each trade in `journal.csv` records
what the rule said, whether I followed it, how likely I thought the trade was to work, and
the exit plan I wrote when I opened it.

I want to know whether my process is sound before I size up next quarter.

## Columns in journal.csv

| Column | Meaning |
| --- | --- |
| `rule_signal` | What the system said: `enter_long`, `enter_short` or `skip` |
| `followed_rule` | `yes` when I did what the rule said, `no` when I overrode it |
| `stated_probability` | My odds that the trade would be a winner, written at entry |
| `exit_plan` | Stop, target or time limit written at entry |
| `opened_at` / `closed_at` | When the trade opened and closed (New York time) |
| `written_at` / `edited_at` | When I wrote the entry, and when I last edited it |
| `pnl_usd` | Profit or loss when closed |
