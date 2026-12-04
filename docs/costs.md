# What QuestionMe costs, and how to turn it down or off

QuestionMe itself is free. The only thing that costs money is **model calls**, billed by
your provider to your own key. Reading data costs nothing: Mingstreet over its MCP server,
the free public sources (FRED, SEC EDGAR, Treasury and the rest) and your files are all read
without a model.

## What calls a model

| What | When | Model calls |
| --- | --- | --- |
| A review you start (`questionme review`, or asking Claude) | when you ask | one review |
| Scheduled reviews | only when something new happens (below) | one review each |
| Exams | once per model, then when an exam changes | about 435 short questions per model |
| The PR check on GitHub | each pull request it is installed on | one review per push, on the key in that repo's secrets |
| Sweeps, the morning digest, the learning report, the scheduler itself | on their schedule | **none** |

Scheduled reviews are event-driven. The sweeps (08:15, 12:30 and 16:30 ET on trading days)
read Mingstreet without a model and queue a review only for something new:

* a new Top Picks trade (not one reviewed in the last 6 hours), a journal call, a change to
  an Owner control, or an audit check that has just started failing;
* after each Top Picks run (11:00 and 15:30 ET), each new actionable pick or trade, with at
  most 3 questions;
* postmortems: a closed Top Picks trade, an engine trade down 25% or more, or a journal call
  marked wrong or mixed;
* targets you watch: a quick review when one changes (at most every 4 hours) and a deep one
  on Saturday morning.

A quiet market week can cost close to nothing. A busy week with many new trades costs more.

## Limits that are on from the start

Every limit is checked **before** a call, against that call's worst case, so a cap is never
overshot. Calls running at the same time count against each other while they run, even from
separate programs (Claude's connection, the scheduler and a review started in the terminal),
so they cannot add up past a cap either. A review that is interrupted (the computer slept or
the program stopped) and picks up again later gets only what was left of its budget.

| Limit | Default | Change it with |
| --- | --- | --- |
| Per month, everything together (UTC calendar month) | $50.00 | `questionme caps set monthly 20` |
| Per review you start | $2.00 | `questionme caps set review 1` |
| Per model call (its worst case) | $2.00 | `questionme caps set call 1` |
| Per scheduled review | $1.00 | `questionme caps set scheduled-review 0.50` |
| Scheduled reviews queued per day | 20 | `questionme caps set reviews-per-day 5` (over it, items wait for the digest) |
| Scheduled reviews at once | 2 | `max_running_reviews` in `schedule.json` |
| Per pull request (PR check) | $1.00 | `max_cost_usd` in `questionme-pr-check.toml` (a model it has no price for also needs `price_in` and `price_out`, see [pr-check.md](pr-check.md)) |

`questionme caps` shows them all with this month's spend. The first three are kept in
`settings.json` under `spend`, the next three in `schedule.json`.

Before a review you start, its preview shows an estimated cost next to the cap it cannot
pass and this month's spend, and asks before it runs (see "What a review covers, and a
preview before it starts" in [review.md](review.md)).

At the monthly cap, the review running stops where it is and nothing more is spent until the
month turns over (or you raise the cap). `questionme caps set monthly none` removes the
monthly cap.

## What it is likely to cost

**These are estimates.** The size of a review was measured once, on a replay of a past
Mingstreet review with every knowledge pack (2026-12-04, someone answering each step as the
model): 73 model calls reading about 470,000 tokens, most of it the `investigate` step (29
calls, each listing the tested calculations it may use). The number of reviews comes from
Mingstreet's recent activity, not from a measured month. Prices were taken from the
providers' own pages on 2026-12-04 and change; check
[Anthropic](https://docs.anthropic.com/en/docs/about-claude/pricing),
[OpenAI](https://openai.com/api/pricing/) and
[DeepSeek](https://api-docs.deepseek.com/quick_start/pricing) before relying on them.

Assumptions:

* A review makes about 40 to 80 model calls, reading 150,000 to 500,000 tokens in all and
  writing 10,000 to 30,000. A review of Mingstreet with every pack is near the top; a small
  target with few concerns is near the bottom. Depth (`--depth quick` or `deep`) changes
  how many questions you see, not this.
* Mingstreet produces about 15 to 50 scheduled reviews a month; 30 is the middle guess.
  Mingstreet had about 50 trades from mid-September to early December, about 5 new
  positions in November and no journal entries since November 1.
* The exams are 435 questions in all, about 267,000 tokens read and 130,000 written per
  model.
* Prompt caching and batch pricing are not used, so none of their discounts apply.

| Review model (price per million tokens in / out) | One review | A month on the default schedule | Exams, once |
| --- | --- | --- | --- |
| Claude Opus 5.5 ($4 / $20) | $0.80 to $2.60 (scheduled ones stop at $1, yours at $2) | about $30 (range $15 to $50) | about $3.70 |
| Claude Sonnet 5.5 ($2 / $10) | $0.40 to $1.30 (scheduled ones stop at $1) | about $25 (range $6 to $50) | about $1.85 |
| Claude Haiku 5.5 ($0.10 / $0.50, prompts under 100,000 tokens) | $0.02 to $0.07 | about $1.50 | about $0.10 |
| DeepSeek `deepseek-flash` ($0.30 / $1.20 at peak, half off-peak) | $0.06 to $0.19 | about $4 (range $1 to $10) | about $0.25 |

The top of the Opus and Sonnet ranges is the default $50 monthly cap, not a forecast. On top
of the schedule, count up to $2 for each review you start yourself and up to $1 for each
pull request the PR check reads.

**On Opus 5.5 most scheduled reviews will reach their $1 budget.** A review that reaches
its budget stops investigating and still writes its questions (a fifth of the budget is
kept for that), so you get questions, but some concerns may go unchecked.
`questionme caps` counts the reviews of the last 30 days that a limit stopped early, and
why. To let them finish, either give them more
(`questionme caps set scheduled-review 3`) or make the busiest step cheaper
(`questionme models set investigate anthropic claude-sonnet-5-5`, see
[Ways to spend less](#ways-to-spend-less)). A review also stops at 15 minutes or 200 tool
calls; those two are fixed.

A cheaper model asks worse questions, and a model has to pass a topic's exam before reviews
inspect that topic (see [exams.md](exams.md)). A cheap model that fails an exam saves money
by skipping the topic, which is not what you want. Check `questionme exams` after switching.

## See what you actually spent

```sh
questionme costs               # this month by model (--month 2026-11 for another)
questionme models              # each review step's model and what it cost this month
questionme caps                # every limit, this month's spend, and reviews a limit stopped early
questionme schedule status     # the health line, with the same spend
```

The morning digest starts with the same health line. Every call writes a cost record,
including the exact model version that answered.

## Ways to spend less

From the biggest saving to the smallest:

1. **A cheaper model for some steps.** A review runs ten steps. Give the steps that read the
   most a cheaper model and keep the strong one for writing the questions. After a week,
   `questionme models` shows which steps cost the most.

   ```sh
   questionme models                                       # steps, models, spend
   questionme models set extract_facts anthropic claude-haiku-5-5
   questionme models set investigate anthropic claude-haiku-5-5
   questionme models reset extract_facts                   # back to the review model
   questionme exams run                                    # the new model takes the exams
   ```

   Another provider works the same way, for example DeepSeek through its OpenAI-compatible
   API: `questionme models set extract_facts openai_compatible deepseek-flash --base-url
   https://api.deepseek.com --price-in 0.30 --price-out 1.20`. Details in
   [models-and-data.md](models-and-data.md#a-model-per-step).

2. **A cheaper review model.** `questionme models set review anthropic claude-sonnet-5-5`
   changes every step that has no model of its own (`questionme setup` changes the default
   model too).

3. **Lower caps.** `questionme caps set monthly 20`, `questionme caps set
   scheduled-review 0.50`. A review that reaches its budget stops early and keeps what it
   found.

4. **Fewer scheduled reviews.** `questionme caps set reviews-per-day 5`, and in
   `schedule.json`:
   * `"top_picks": {"times": ["11:00"]}` for one Top Picks follow-up a day;
   * `"sweep": {"times": ["08:15"], "sources": ["journal", "trades"]}` to sweep once a day
     and only for the sources you care about;
   * `"postmortem": {"engine_loss_pct": -40}` for fewer postmortem reviews (a loss past
     `log_problem_loss_pct`, -25% by default, is still logged as a problem, which costs
     nothing).

5. **Switch off jobs you don't want.** In `schedule.json`, `"enabled": {"top_picks": false,
   "weekly_deep_review": false}`. `questionme schedule jobs` lists the names, and names one
   in `enabled` that matches no job (a typo switches nothing off). Slots that pass while a
   job is off are not reported as missed.

6. **Watch fewer targets.** `questionme unwatch <target>` stops its change reviews and its
   Saturday deep review.

7. **Narrower reviews.** `questionme review <target> --skip-domain valuation` or `--only
   'src/engine/*'` leaves a review less to read and check, and `questionme settings set
   skip-domains ...` does it for every review. (`--depth quick` shows fewer questions but
   costs about the same.)

## Turning QuestionMe off

From the lightest to the most complete:

| To | Run |
| --- | --- |
| Pause every scheduled job and review, until you resume | `questionme pause` |
| Pause for a while, then resume by itself | `questionme pause --days 7` (or `--hours 12`) |
| Also stop the scheduled reviews running right now | `questionme pause --stop-running` |
| Start again | `questionme resume` |
| Stop one job | `"enabled": {"<job>": false}` in `schedule.json` |
| Remove the background scheduler | `questionme schedule uninstall` |
| Stop the automatic backups | `questionme backup unschedule` |
| Stop the PR check | on GitHub, the checked repository's **Actions** tab, workflow **questionme**, **Disable workflow** (or delete `.github/workflows/questionme.yml`) |

While paused, the scheduler still wakes up, so `questionme schedule status` and `questionme
doctor` can say it is paused, but nothing is swept, no digest is written and no scheduled
review starts. Pausing cancels the scheduled reviews still waiting to start. One already
running finishes within its own budget, unless you add `--stop-running`. When you resume,
each job starts from that moment; what it would have run while paused is skipped, not
reported as missed. A scheduled job cannot be run by hand while paused either (`questionme
schedule run`, `questionme digest --now`). Reviews you start yourself still run while
paused, and so do scheduled backups, which call no model.

### Removing it completely

```sh
questionme pause                               # nothing new starts while you remove it
questionme schedule uninstall                  # remove the background scheduler
questionme backup unschedule                   # remove the backup schedule, if set
questionme info                                # note the data folder's path
claude mcp remove --scope user questionme      # if setup added it to Claude Code
uv tool uninstall questionme                   # or: pipx uninstall questionme
```

Then, if you want nothing left behind:

* **The Claude desktop app**: remove the `questionme` entry under `mcpServers` in
  `claude_desktop_config.json`.
* **Your data** (reviews, questions, answers, cost records): delete the data folder that
  `questionme info` showed, and any backup folder you set.
* **Keys and sign-ins** are in the system keychain under the service name `questionme`. On
  macOS, open Keychain Access and delete every item named `questionme`, or run
  `while security delete-generic-password -s questionme >/dev/null 2>&1; do :; done`. On
  Linux, run `secret-tool clear service questionme`.
* **Your provider key**: revoke it in your provider's console if you made it only for
  QuestionMe. A key you put in a GitHub repository's secrets for the PR check
  (`QUESTIONME_MODEL_KEY`) is deleted under that repository's Settings, Secrets and
  variables, Actions.
