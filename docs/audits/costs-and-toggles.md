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
* Every model call writes one cost record; `questionme costs`, `questionme caps`,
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
  string), so a digest follows `questionme settings set language`.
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

## Round 4: trade reading, free data, privacy, and an end-to-end run

A script drove the CLI in a scratch data folder with the mock model and checked 13 effects:
the setup and `caps set review` budgets reach the review, a step model is used and billed
under its own name, a monthly cap stops a review, `schedule run` and `digest --now` are
refused while paused and work after `resume`, a misspelt job or sweep source is named, a
policy that names no source is named by `doctor`, the language switch changes `caps`, and
trade reading is off on a new install. All 13 pass.

### Fixed

| # | Sev | Where | Finding | Fix |
| --- | --- | --- | --- | --- |
| 15 | Low | Cap refusals | A call refused by a cap said "Raise the cap in settings or lower max_tokens", which names no command and a setting a user cannot change. | Each cap says how to raise it: `questionme caps set call`, `caps set monthly` (or wait for the next month), or for a review's budget `caps set review`, `caps set scheduled-review` or the PR check's `max_cost_usd`. |

### Checked, no change needed

* Trade reading is off until `questionme trades enable`, which asks first; `disable` stops
  `trade_check` touching anything, `forget` deletes what was read, and `trade_check` calls no
  model and sends through the shared delivery path, so quiet hours and `desktop: false`
  hold (`tests/brokers/test_opt_in.py`).
* URL keys (FRED, IBKR Flex) are masked in the HTTP library's request log wherever it runs.
* `questionme export` and backups leave out `logs/`; `questionme bundle` redacts.
* The SEC EDGAR contact taken from git settings is announced at setup, with how to change it.
* Every place that creates a review was listed (the CLI, Claude's two tools, scheduled jobs,
  the PR check, replays); each now gets a budget from the matching cap.

## Round 5: the whole matrix again, and what a review really costs

Every test file in the settings matrix below (29 files, 859 tests) and the 13-check run of
the real CLI were run again on main after rounds 3 and 4 (#91, #94) and the review preview
(#83) merged. All pass.

### Fixed

| # | Sev | Where | Finding | Fix |
| --- | --- | --- | --- | --- |
| 16 | Medium | Cost estimate | docs/costs.md assumed a review makes 12 to 25 model calls and reads 40,000 to 200,000 tokens. A replay of a past Mingstreet review with every pack (run by the understanding audit, someone answering each step as the model) made 73 calls and read about 470,000 tokens, 70% of it the `investigate` step. On Opus 5.5 that is $0.80 to $2.60 a review, so scheduled reviews, with a $1 budget, will usually stop at it. | The estimate in costs.md is rewritten from the measurement (Opus about $30 a month, not $18) and says plainly that Opus scheduled reviews will reach their budget, what that costs in coverage, and the two ways to let them finish. The review preview's first-run estimate (`review/preview.py`, added in #83) uses the same range. |
| 17 | Low | `--depth quick` | costs.md listed `--depth quick` as a way to spend less, and the preview estimated a quick review at about a third of a standard one. Depth only changes how many questions are shown (`review/attention.py`); no model prompt or step count depends on it. | Replaced by narrowing what a review covers (`--skip-domain`, `--only`, `settings set skip-domains`), which does cut the work. Every depth gets the same estimate. |
| 18 | Low | `questionme caps` | Nothing showed how often a limit cut reviews short; a cap set too tight was visible only as "stopped: budget" on each review. | `caps` counts the reviews of the last 30 days that a limit stopped early, by who started them and why (spend, time or tool calls), and names the command that gives them more. Tests. |

### Missed by this audit

* Exports and backups held the broker sign-in token and the trades read from the broker.
  Round 4 checked only that they leave out `logs/`. The roadmap audit found and fixed it
  (#95).

### Follow-ups, not done here

* **Prompt caching.** Each of a review's ~29 `investigate` calls lists the same tested
  calculations (about 27,000 characters) after the concern being investigated, so no
  provider can cache it. Putting the unchanging list first and marking it for Anthropic's
  prompt cache would bill those repeats at $0.20 instead of $4 per million tokens on Opus
  5.5. It changes the prompt layout the understanding audit is shrinking now, so it waits
  for that to settle.
* **The 15-minute and 200-tool-call limits** on a review are fixed in code. If `questionme
  caps` shows reviews stopping at them after the first live week, they could become
  settings.

## Settings matrix

Every setting and switch, where you change it, what reads it, and the tests that set it and
check the effect. Round 5 runs all of these again on the merged code.

### Spend

| Setting | Change it with | Read by | Checked by |
| --- | --- | --- | --- |
| `spend.monthly_usd` | `caps set monthly`, `setup --monthly-cap` | model layer, before every call, across programs | `tests/review/test_model_gateway.py`, `tests/test_costs_toggles_audit.py`, `tests/interfaces/cli/test_caps_cli.py` |
| `spend.per_review_usd` | `caps set review`, `setup --review-cap` | every review you start (CLI, Claude) | `tests/test_costs_toggles_audit.py` |
| `spend.per_call_usd` | `caps set call` | model layer | `tests/review/test_model_gateway.py` |
| `review_cost_usd` (schedule.json) | `caps set scheduled-review` | scheduled reviews; a job may ask for less | `tests/test_costs_toggles_audit.py`, `tests/interfaces/cli/test_caps_cli.py` |
| `max_reviews_per_day` (schedule.json) | `caps set reviews-per-day` | `queue_review` | `tests/schedule/test_builtin_jobs.py` |
| `max_running_reviews` (schedule.json) | `schedule.json` | the tick's review starter | `tests/schedule/test_toggles_audit.py` |
| `prices` | `models set --price-in --price-out`, `setup --price-in --price-out` | worst-case checks and cost records | `tests/models/test_pricing.py`, `tests/review/test_step_models.py` |
| PR check `max_cost_usd`, `price_in`, `price_out` | `questionme-pr-check.toml` | the PR check, through the model layer | `tests/test_costs_toggles_audit.py`, `tests/prcheck` |

### Models

| Setting | Change it with | Read by | Checked by |
| --- | --- | --- | --- |
| `default_model`, `step_models` | `setup`, `models set`, `models reset` | every review engine, exams | `tests/review/test_step_models.py` |
| `providers.*` (base URL, timeout, retries) | `setup --base-url`, `models set --base-url` | provider adapters, spend reservations | `tests/models/test_providers.py`, `tests/models/test_client.py` |
| `sandbox.model_code` | `settings.json` | engine and sandbox | `tests/review/test_model_code_tool.py` |

### What questions look like

| Setting | Change it with | Read by | Checked by |
| --- | --- | --- | --- |
| `display.language` | `settings set language`, `setup --language`, the web page | every command, the digest, notifications, the web page | `tests/i18n`, `tests/config/test_display.py`, `tests/interfaces/test_web_settings.py` |
| `display.question_language` | `settings set question-language` | the question-writing steps, trade checks | `tests/config/test_display.py`, `tests/brokers/test_trades_chinese.py` |
| Theme, font, size, spacing, width, contrast, details | `settings set`, the web page | the web page, per request | `tests/interfaces/test_web_settings.py` |
| `priorities` | `settings.json` | engine, quality gate, digest ranking, trade checks | `tests/config/test_priorities.py`, `tests/review/test_quality.py` |
| `question_style` | `settings.json` | question-writing prompts | `tests/review/test_focused_review_loop_pass2.py` |
| `thresholds` | `thresholds set`, `thresholds reset` | packs in every review, `doctor` | `tests/packs/test_thresholds.py`, `tests/interfaces/cli/test_thresholds_cli.py` |

### What QuestionMe may read and send

| Setting | Change it with | Read by | Checked by |
| --- | --- | --- | --- |
| `connectors.*` allowlists | `setup`, `examples copy`, `settings.json` | the connector registry | `tests/connectors` |
| `source_policies` | `settings.json` | model layer, the policy guard, `doctor` | `tests/review/test_focused_data_privacy.py`, `tests/review/test_step_models.py`, `tests/test_settings_toggles_audit.py` |
| `free_data.disabled` | `settings.json` | the engine's free-data sources | `tests/connectors/free_data` |
| `sec_edgar` | `setup --sec-name --sec-email` | SEC EDGAR requests | `tests/connectors/free_data` |
| `trades.*` (off by default) | `trades enable`, `disable`, `forget`, `plans` | trade reading and `trade_check` | `tests/brokers/test_opt_in.py` |
| Log redaction | always on in the scheduler and MCP server | their logs | `tests/privacy`, `tests/test_settings_toggles_audit.py` |

### Schedule

| Setting | Change it with | Read by | Checked by |
| --- | --- | --- | --- |
| `questionme pause` (`--days`, `--hours`, `--stop-running`), `resume` | the commands | every tick, `schedule run`, `digest --now`, `doctor` | `tests/schedule/test_pause.py`, `tests/schedule/test_toggles_audit.py` |
| `enabled.<job>` | `schedule.json` | every tick; unknown names named by `schedule jobs`, `status`, `doctor` | `tests/schedule/test_runner.py`, `tests/schedule/test_toggles_audit.py` |
| `schedule install`, `uninstall` | the commands | launchd or systemd | `tests/schedule/test_install_and_cli.py` |
| `digest.*` | `schedule.json` | the digest | `tests/schedule/test_delivery_digest.py` |
| `notifications.*` | `schedule.json` | every delivery and push | `tests/schedule/test_delivery_digest.py`, `tests/schedule/test_toggles_audit.py` |
| `top_picks.*` | `schedule.json` | the Top Picks job | `tests/schedule/test_builtin_jobs.py`, `tests/schedule/test_toggles_audit.py` |
| `sweep.*` | `schedule.json` | the decision sweep | `tests/schedule/test_builtin_jobs.py`, `tests/schedule/test_toggles_audit.py` |
| `postmortem.*` | `schedule.json` | sweeps and postmortems | `tests/schedule/test_builtin_jobs.py`, `tests/schedule/test_toggles_audit.py` |
| `learning.*`, learning approvals | `schedule.json`, `learning approve`, `apply`, `revert` | the learning report, ranking | `tests/schedule/test_learning.py` |
| `extra_closures` | `schedule.json` | the market calendar | `tests/schedule/test_calendar_cadence.py` |
| `watch` (`--no-changes`, `--no-weekly`, `--min-hours`), `unwatch` | the commands | the watch jobs | `tests/schedule/test_watch.py` |
| Backups (`folder`, `every_hours`, `keep`) | `setup --backup-dir`, `backup schedule`, `unschedule` | the backup job | `tests/data/test_archive_backup.py` |
