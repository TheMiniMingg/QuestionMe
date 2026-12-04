# Audit: costs, settings and toggles (2026-12-04)

One of six audit threads MiniMe asked for after the Chinese update ("Costs are being
checked, download works, any sort of toggles work and are adhered"), run as five rounds.
This one covers money and switches: every spend limit and how it is enforced, the prices
behind it, and every setting and toggle, tested end to end (set it, run what reads it, check
the effect), not only that it is saved.

Only the mock model and fake servers were used; no keys. Baseline: main at `d9fffc6`
(after #81). ruff, ruff format and pyright clean; 7657 tests passed and 3 skipped (macOS
only) on Linux.

## Round 1: spend limits and prices

### Prices

Every Anthropic entry in `models/pricing.py` was checked against the
[pricing page](https://platform.claude.com/docs/en/about-claude/pricing) on 2026-12-04:
base input, output, cache reads (0.025x on Fable and Mythos 5.1 and 5.2, 0.05x on Opus 5.5
and Sonnet 5.5, 0.1x elsewhere), 5-minute cache writes (1.25x) and Haiku 5.5's tier above
100,000 prompt tokens. All match. Claude Sonnet 4.5 and Sonnet 4 (retired on Anthropic's
own API, still served by some clouds) were added at $3/$15; Opus 4 and 4.1 ($15/$75) were
left out on purpose, because the Anthropic fallback price must stay the highest listed one.
OpenAI's [pricing page](https://developers.openai.com/api/docs/pricing) on the same day
shows gpt-6.2-astra ($8/$0.40/$40), gpt-6.2-sol ($2/$0.10/$10), gpt-6-astra
($10/$1/$50) and gpt-6.1-sol ($2/$0.10/$10) as in the table; its long-context prices and
the older models were not shown on the page as fetched, so those entries were left as they
are.

### Fixed

Severity is the impact on a user before the fix.

| # | Sev | Limit | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | High | Per review you start | `questionme caps set review 0.50` (and `setup --review-cap`) was saved and shown by `questionme caps`, but no review used it: a review started in the terminal or by Claude always got the built-in $2.00 budget, because `create_review` fell back to `ReviewBudget()` and the model layer reads the stored review's budget. Checked end to end: after `caps set review 0.25`, the review's budget was still $2.00. | `service.user_review_budget(store)` reads `spend.per_review_usd` from the store's settings; `questionme review`, Claude's `review_target` and `question_decision` pass it. Tests for the CLI, both MCP tools, and unreadable settings. |
| 2 | High | Per pull request | The PR check called its provider directly, not through the model layer. `max_cost_usd` was only compared with what had already been spent, so the last call could take a pull request past it, and a model with no known price (most `openai_compatible` ones) was costed at $0, so the cap never stopped anything. Docs promised "checked before a call, against that call's worst case". | The check now runs every call through the model layer with `max_cost_usd` as the review's cap: each call is checked at its worst case before it is sent, shrunk to fit what is left, and costed at the model's price (the highest rate when it has none). New `[model] price_in` / `price_out` (both or neither) price a model QuestionMe does not know, and the comment says when they are missing. Tests: a cap below one call's worst case sends no call; costs are recorded at a price; the unpriced note; prices come in pairs. |
| 3 | Medium | Monthly, across programs | Calls in flight reserved their worst case only inside their own process. Claude's MCP server, the scheduler's review workers and a review started in the terminal each checked against recorded spend only, so near the cap they could together go past it by up to one call's worst case each. docs/costs.md said a cap is never overshot. | Reservations live in the store (`job_state`, one row per call in flight), and the check and the reservation run in one write transaction, so every process sees every other's calls. A reservation left by a process that died lapses after the call's longest possible run (timeout x attempts + 10 minutes); a failed clean-up only over-counts. Tests with two connections to one data folder, a lapsed reservation, and no row left behind. |
| 4 | Medium | Per review, after an interruption | A review interrupted by a stopped process is resumed by a new review with the same budget, not what was left of it, so one review could spend up to twice its cap. | The resumed review gets the budget less what the interrupted one recorded; one with nothing left is not resumed, and its error says the budget is spent. Tests for both. |
| 5 | Low | Per scheduled review | `queue_review(max_cost_usd=...)` (the plugin job interface) replaced the scheduled-review cap rather than staying under it, and a $0 budget was read as "not given". | A job may ask for less than `caps set scheduled-review`, never more; $0 stays $0. Test. |
| 6 | Low | Docs | docs/costs.md listed "the web page" as a way to start a review (it only shows and answers questions). | Fixed, and costs.md and pr-check.md describe items 2 to 4. |

### Checked, no change needed

* Exams (`questionme exams run`, and setup's background run) go through the model layer, so
  the per-call and monthly caps apply and their cost records count toward the month.
* Setup's test call goes through the model layer.
* Scheduled reviews get `review_cost_usd` as their budget, and `reviews-per-day` stops
  queueing at the cap (counted per ET day, scheduled reviews only).
* Every model call writes one cost record; `questionme data costs`, `questionme caps`,
  `questionme models` and the health line all read the same records.
* A settings change (`caps set ...`) takes effect at the next review without restarting
  Claude or the scheduler: the engine reads settings for every review.

## Round 2: schedule, pause and notification switches

Every field of `schedule.json` was traced to the code that reads it and switched end to end
with a fake Mingstreet (set it, tick, check what was queued, logged or sent). Eight switches
had no test of their own (`critical_at_once`, `desktop`, `include_watch`,
`review_new_trades`, `review_new_journal_calls`, `max_running_reviews`,
`first_lookback_days`, `wait_minutes`); each now has one, and each did what it says.

### Fixed

| # | Sev | Switch | Finding | Fix |
| --- | --- | --- | --- | --- |
| 7 | Medium | `postmortem.*` | The review switches also turned off the free problem log. With `"top_picks": false` a Top Pick that lost 60% was not logged; with `engine_loss_pct: -40` (which costs.md suggests for fewer postmortems) an engine trade at -31% was not logged although `log_problem_loss_pct` is -25%; and a `journal_outcomes` list without `wrong` stopped wrong calls being logged. The caught-before rate then missed them. | The switches choose which outcomes get a review; a loss past `log_problem_loss_pct` and a wrong call are recorded and logged either way, without a review. Tests for all three and the defaults. |
| 8 | Medium | `enabled` | A misspelt job name (`"top_pick": false`) switched nothing off, silently, so the job kept running and spending. Names cannot be checked when the file is read, because plugins add jobs. | `schedule jobs`, `schedule status` and `doctor` name it, with the closest real name. |
| 9 | Low | `sweep.sources`, `postmortem.journal_outcomes` | Any string was accepted, so `"owner-controls"` quietly stopped Owner-control sweeps and `"Wrong"` never matched. | Refused when the file is read, naming the allowed values; case and repeats are tidied. |
| 10 | Low | Pause | `questionme schedule run <job>` and `questionme digest --now` ran while paused. Reviews they queued did not start (the paused tick starts none) but did start, and spend, the moment the pause ended. | Refused while paused, saying how to resume; a review you start yourself still runs. |
| 11 | Low | `max_running_reviews` | A review whose worker had been started but had not claimed it yet was not counted, so a tick in that window could start one more than the limit. | It counts as running. Test. |

### Checked, no change needed

* `questionme pause`, `--days`, `--hours`, `--stop-running` and `resume`: a paused tick runs
  no job and starts no review, waiting scheduled reviews are cancelled, `--stop-running`
  stops running ones at their next step, and resumed jobs skip (not report) what they missed.
* Quiet hours hold back the desktop but not critical items or the files; `desktop: false`
  writes files only; `critical_at_once: false` stops the critical push;
  `data_problems_at_once: false` stops data-problem pushes.
* Disabled jobs record their slots as seen, so switching one back on reports nothing missed.
* `review_cost_usd`, `max_reviews_per_day`, `digest.max_questions`, `digest.copy_to`,
  `top_picks.max_questions`, `journal_authors`, `learning.min_questions` and
  `extra_closures` each reach the code that uses them (existing tests).
* The scheduler process shows text in the language saved in settings (it reads it per
  string), so a digest follows `questionme settings language`.
* Cancelled scheduled reviews still count toward `reviews-per-day`; the cap counts reviews
  queued, as documented.

## Round 3: settings.json switches

Each field of `settings.json` was traced to the code that reads it, then set with the CLI in
a scratch data folder and checked against a mock review: `questionme models set frame mock
mock-2` sent only the frame step to mock-2 (its cost record says so), `settings set
question-language zh-CN` reached the question-writing prompt, and `setup --review-cap 0.40`
gave the review a $0.40 budget (round 1's fix, now merged).

### Fixed

| # | Sev | Setting | Finding | Fix |
| --- | --- | --- | --- | --- |
| 12 | Medium | `source_policies` | A key that names no source (`"mcp:mingstret"`, `"fredd"`, or an MCP server that is not set up) matched nothing, so the content it was meant to keep from cloud models went to them, with no sign. | `questionme doctor` has a Source policies line: it lists the policies, and warns with the keys that name no source and what a source name looks like. |
| 13 | Low | Log redaction | docs/privacy.md says logs are redacted, but `install_log_redaction()` was never called. The scheduler's log (`logs/scheduler.log`) and the MCP server's (kept by the Claude app) were written unredacted; only URL keys were masked in the HTTP library's request log. | Both programs install it at start-up. Tests show a key-shaped value logged in each is replaced. |
| 14 | Nit | `questionme caps` | Spend under a cent showed as "$0.00 spent so far". | Shown to four places ($0.0042). |

### Checked, no change needed

* `step_models` and `default_model`: every review entry point (CLI, Claude's tools, the
  scheduler's workers) builds its engine from settings per review, so a change takes effect
  at the next review without a restart; a misspelt step is refused when the file is read;
  exams cover every model a review uses.
* `providers.*.timeout_s` and `max_retries` reach the provider adapters and size the spend
  reservation (round 1).
* `prices` overrides are used for the worst-case check and the cost record alike.
* `thresholds`, `priorities`, `question_style`, `display.question_language` and
  `sandbox.model_code` reach the engine (`default_engine_factory`), the trade checks and the
  digest ranking; the web page reads `display` on every request.
* `free_data.disabled` is validated against the source names and filters the engine's
  connectors.
* `connectors.*` allowlists: a target the settings do not allow gets a note before the review
  runs; `examples copy` adds its folder.
* `backup.every_hours` and `keep`: the hourly job backs up only when due and keeps the newest
  `keep`.
* Every model call outside the review loop (exams, setup's test call, the PR check) goes
  through the model layer.
