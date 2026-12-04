# Full sweep audit 2 (2026-12-04)

The second of the two full-repo audits MiniMe asked for once the roadmap was built, done
independently of [sweep 1](sweep-1.md) and from different angles: end-to-end flows as a new
user, failure modes, adversarial inputs, data safety and time, the review loop and pack
quality against the design rules, the wave 2 and 3 calculations, and dependencies.
Scope: `TheMiniMingg/QuestionMe` (main and every branch) and the private
`TheMiniMingg/questionme-mingstreet`. Only the mock model was used; no keys.

Baseline: main at `9056504`. ruff, ruff format and pyright clean; 4334 tests passed on Linux.
After the fixes: 4406 passed, 3 skipped (macOS only).

Not re-opened from sweep 1: the replay harness (now its own thread) and the private repo's
`v0.0.1` pin, which still needs a new tag.

## Fixed

Severity is the impact on a user before the fix.

### Review loop and packs

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 1 | High | A pack fact of the wrong type failed the whole review: FIN-FA-004's `recurring_categories` is a list compared with a number, so running `fundamentals.adjusted_vs_reported` raised `TypeError` and the review ended FAILED. Model-written code returning text for a number did the same. | Calc outputs are type-checked against the fact; a trigger error is an unresolved verdict, not a crash. The calc gained `recurring_category_count`. |
| 2 | High | A malformed or refused reply in the self-answer gate escaped the loop and failed the review, and a budget error there was reported as "budget spent before the target was mapped". | Handled inside the gate. |
| 3 | High | No budget was kept for asking. A mock review with all 31 packs at $2 ended with 14 unresolved hypotheses and 0 questions. | The loop stops investigating at 80% of the time and money and keeps 20% for writing and screening questions (same run: 8 questions). The hard cap is unchanged. `docs/review.md` says so. |
| 4 | Medium | Investigation guidance named pack capabilities (`dcf_value`), none of which is a runnable function name. | Guidance maps capabilities to function names. |
| 5 | Medium | The numbers gate dropped pack questions whose premise quotes the check's own threshold (78 of 347 trigger texts have digits). | The check's own threshold is allowed in a labelled premise. |
| 6 | Medium | A pack check missing its tool facts but citing unrelated verified evidence was asked as if its premise were verified, with no hypothetical label. | Asked as a labelled hypothetical. |
| 7 | Medium | 14 question patterns asked the user for a value the check's own calculation computes (design rule: never ask what it can answer itself): IC-004, OM-003, OM-006, OF-004, OF-007, OF-009, SI-004, SI-009, MR-003, MR-010, VA-003, FA-002, UI-004, TX-010. | Reworded to ask for the judgement; versions bumped. A test now refuses digits in question patterns (TX-005 and TX-007 had them, so the numbers gate dropped those questions). |
| 8 | Medium | A bet that wipes out capital has no finite log growth, so FIN-PS-024 read the most dangerous case as unknown. | New `wipes_out_capital` fact; the check fires. |
| 9 | Low | FIN-IO-005 and FIN-FA-009 could never clear (the calc returns no value when the budget is never passed or the company is not burning cash). | Facts added so they clear. |
| 10 | Low | On a budget stop, unreached domains showed as "checked clear"; a kept self-answerable question said "Tried" when nothing was tried; the second look overwrote a budget or iteration-cap stop reason. | Each now says what happened. |
| 11 | Low | MN-EX-07 keyed its answers on unrounded errors while the prompt shows 5 places (3 contradictions in 300 draws); MO-EX-05 never named Welch's test and kept p next to 0.05; ML-EX-04 kept draws where the interval method decides the flag. | Keys follow the shown data; boundary draws are rejected. |

### Prompt injection and untrusted output

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 12 | Medium | The untrusted-data fence is a fixed `<untrusted_data>` tag (sweep 1 called it random; the random fence in `connectors/untrusted.py` is unused). Only the exact tag name was neutralised: a zero-width or bidi character, a Cyrillic or full-width letter, or `</untrusted data>` got through, and PR diffs, PR bodies and MCP results never went through the character cleaning. | `clean()` drops hidden and bidi characters; `quote()` neutralises look-alike tags in linear time (timing test). |
| 13 | Medium | Outside any fence: the target line of every step prompt (the PR title in the PR check, the relayed summary for decisions), the known-locator list (file names from the diff, which can hold newlines), evidence summaries and investigator notes. | All quoted. An end-to-end test plants a marker in a PR title and a file name and checks every occurrence in every prompt is fenced. |
| 14 | Low | PR-check import skipped the instruction-text gate, though imported questions reach Claude through MCP `list_questions`. | Applied on import. |
| 15 | Low | Terminal escape sequences (ESC, OSC 52 clipboard) in an imported PR title, figure values, proposed notes and `questionme show`; bidi and zero-width characters in the PR comment; markup in Linux desktop notices (a clickable `<a href>`). | Stripped or escaped. |
| 16 | Info | The web page's `back` value could carry CR/LF or non-ASCII into the Location header (behind the CSRF token, so only the page's own user). | Refused. |

### New-user flows and failure modes

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 17 | Medium | OpenAI answers `gpt-4o` as `gpt-4o-2024-08-06`; only `-YYYYMMDD` and `@YYYYMMDD` counted, so for an OpenAI model every exam showed "not taken" and every review skipped every domain. The mock had the same gap (`mock` vs `mock-1.0.0`). | Dashed dates and the mock's alias count. |
| 18 | Medium | An invalid or non-UTF-8 `settings.json`: doctor said "run setup", and setup failed on the same file. | The error names the file and the way out. |
| 19 | Medium | `questionme review ~/proj` (or a URL, or owner/repo) reads nothing for a new user unless the folder is allowed, and nothing said why. | A note names the locator and the allowlist setting. |
| 20 | Medium | `schedule run top_picks` (or `decision_sweep`) before Mingstreet is connected stored a FAILED run, queued a failure notice and turned health to Attention for 24 hours, then exited 0. | Says the source is not connected (exit 2); a failed manual run exits 1. |
| 21 | Low | Tracebacks instead of a message: data folder inside git or not writable, `pr-check import` with a bad repo or missing file, Ctrl-C while a review starts (also exited 0), Mingstreet connection failures ("ExceptionGroup"), a reshaped Treasury reply, `questionme web` on a taken port, `backup run` to an unwritable place, an unreachable model mid-review. `questionme open` on a headless machine printed no link. | Each gives one clear line and a non-zero exit. |

### Data safety and time

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 22 | Medium | 31 or more fresh critical questions built a push over the 30-question limit; the tick raised before `last_tick` moved, so every tick failed the same way and nothing else was delivered. | A push carries the top 30 and says how many more. |
| 23 | Medium | `sweep.times` and `top_picks.times` were not checked: "3:30pm" or "25:00" loaded, then failed the job at every tick with no run record, and `schedule status` crashed. | Checked and normalised to HH:MM when read. |
| 24 | Medium | A digest that failed (disk full, folder not writable) had already removed the sweeps' sections (decisions, postmortems, data health), so they were lost. | Cleared only after the digest is sent. |
| 25 | Low | Switching a disabled job back on reported its days off as missed runs and turned health to Attention. | A disabled job's last-seen time moves with each tick. |
| 26 | Low | With no model set up, `change_triggers` failed every 15 minutes even when nothing was watched (96 failed runs a day, health on Attention). | Watch jobs check for a model only when they queue a review. |
| 27 | Low | A damaged or truncated database raised a bare `sqlite3.DatabaseError` and leaked the connection. Nothing was lost. | `DatabaseDamagedError` says nothing was changed and how to recover. |

### Calculations

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 28 | Medium | `tax.wash_sale_scan` counted the unsold rest of the same purchase as replacement shares (Rev. Rul. 56-602 says it is not): buy 200 at 50, sell 100 at 40 gave a 1,000 disallowed loss instead of 0. | Fixed; a separate buy in the window is still caught, including when the sale draws from that buy too (the loss stays averaged per share across the lots sold). |
| 29 | Medium | FINRA [Regulatory Notice 26-10](https://www.finra.org/rules-guidance/notices/26-10) replaced the pattern day trader rule with intraday margin standards from 2026-06-04 (brokers may phase in until 2027-10-20). `account.pattern_day_trader`, FIN-TX-007 and the margin notes stated the old rule as current. | The calc warns for dates from 2026-06-04; the check asks whether the broker still applies it; the notes cite the notice. |
| 30 | Low | `options.no_arbitrage_bounds` discounted the vertical-spread bound for American options too, flagging valid quotes. | Not discounted for American style. |

### Other

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 31 | Low | `ci.yml` and `pr-check-action.yml` used tag refs (`checkout@v4`, `setup-uv@v6`) while the other workflows pin SHAs, and `ci.yml` persisted checkout credentials. | Pinned to the SHAs `guards.yml` and the Action already use; credentials not persisted. |
| 32 | Low | Docs did not say a Linux systemd user timer needs a session bus and lingering. | `docs/schedule.md`. |

### Audit of the fixes

An independent review of this branch found three regressions in the fixes, all corrected
before merge: the first wash-sale fix skipped every purchase a sale drew from, so selling
across two lots hid a real wash sale; the import gate screened evidence lines the PR check
itself does not screen, so a question citing `rm -rf` in a shell script was refused (the
import now screens the same fields as a local review and drops only an instruction-like
evidence line); and the hidden-character cleaning removed the zero-width joiner and
non-joiner, breaking Persian spelling and emoji sequences in displayed text (display keeps
them now; prompts still drop every hidden character). Linux notices swap angle brackets for
look-alikes instead of HTML-escaping, so servers without markup do not show `&lt;`.

## Logged, not changed

Judgement calls and design choices for MiniMe or a later change.

* **Review design.** A triggered pack check becomes a Finding and its judgement question is
  never asked; `docs/packs.md` and `docs/review.md` disagree on which should happen. Once the
  budget is spent, self-answerable questions are still asked rather than held back. Any
  verified evidence counts as a verified premise, even from another hypothesis. The framer
  parses `can_tools_find` but never uses it. Findings settled by model-written code carry no
  "model-written" label. Premises of model-written hypotheses with numbers are still dropped.
* **Packs.** Near-duplicate checks: PS-010/UI-001, AI-012/ML-007, FA-006/SI-008,
  FI-010/VA-004, PS-006/OP-011. Partly computable question patterns remain in FS-006,
  MA-003/007/008/009, IO-001/002/004/009, UI-009, IC-007, GB-007, PP-012. Checks whose calc
  can return no value stay "insufficient context" (PS-025, FI-007, OM-009, MR-009, SI-003).
* **Store.** Adding a record field does not bump the schema version, so an older QuestionMe
  reading a newer database gets a validation error rather than `SchemaTooNewError`. WAL with
  `synchronous=NORMAL` can lose the last commits on power loss (no corruption), and a data
  folder on a synced drive is not refused. Job runs are never pruned, so `schedule status`
  slows over time (change triggers add 96 a day).
* **Scheduler.** No whole-tick watchdog: a plugin job that blocks synchronously stalls ticks
  (the health line does show it). After the clock jumps back, one tick can miss pushing
  critical questions (the digest still has them). `Persistent=true` does nothing on the Linux
  timer. `state_set` sorts keys, so "keep the last 3000" keeps the alphabetically last ids.
  Manual `schedule run` takes no lock, so a digest item could be lost if it races a tick.
* **Mingstreet.** `top_picks.parse_time` reads a bare date as midnight ET; if `entry_date` is
  a bare date, the "opened by this run" path never fires. Check the format on the Mac.
* **CLI wording.** Health says the scheduler "has never run" right after install; `watch`
  accepts targets that cannot be read; `owner/repo@ref` is not turned into `github:`;
  `setup --yes` skips the model test call; blocked free-data hosts take about 15 seconds each
  to fail.
* **Calculations.** Degenerate inputs (zero volatility, constant series, zero maturity) raise
  a Python error or NaN instead of a `CalcError` in about 20 functions; the sandbox turns
  each into an error result, so no wrong number reaches a question. `implied_density`'s
  `total_probability` is 1 by construction. `credit.maturity_wall` names fields `*_24m`
  whatever the window. The perpetuity in `rates.time_value_of_money` ignores
  `payment_timing="begin"`. PBO counts a logit of exactly 0 as overfit.
* **Exams.** AI-EX-04, DV-EX-07, MA-EX-06, MA-EX-09, PR-EX-02 compare against a cut-off with
  no margin; keys are computed from exactly the data shown.
* **Packs and the private repo** follow symlinks when loading knowledge (trusted input). An
  injected model can still put data in query strings or tool arguments, only to hosts and
  tools the user allowlisted.
* **Dependencies.** `anyio` is imported directly but only arrives through `httpx` and `mcp`.
* **Private repo.** Its `ci.yml` uses tag refs for `checkout` and `setup-uv`.

## Checked and found sound

* **Dependencies and licences.** `pip-audit` on the locked runtime set (78 packages): no known
  vulnerabilities. Licences are MIT, BSD, Apache-2.0, ISC, PSF, NCSA (`arch`) and MPL-2.0
  (`certifi`, unmodified), all compatible with MIT. `uv.lock` matches `pyproject.toml`.
* **Concurrency.** 6 processes with 3 threads each opening a fresh database at once: safe
  migration race, 1,080 inserts and 1,080 optimistic counter updates exact, 0 lock errors.
  4 processes ticking while 2 respond to the same questions: each slot ran once (145/145).
  3 reviews, an exam run, 2 ticks and a respond at once all completed.
* **Store.** WAL, 30 s busy timeout, `BEGIN IMMEDIATE` for writes, each migration in one
  transaction, newer databases refused, atomic file writes.
* **Time.** DST spring forward and fall back with runs at 01:30 and 02:30, monthly day 31,
  weekly across the change, early closes; slots compared in UTC; `flock` tick lock.
* **Memory.** Stale propagation, resume, one-to-one dedup and reopen thresholds read end to
  end.
* **Sandbox (Linux strict).** No network; the child's environment holds only HOME, PATH,
  PWD, QM_PLAN and LC_CTYPE; home, `/tmp` and `/run` hidden; other processes' `/proc`
  entries denied; CPU, file size, open files and memory limits set.
* **Web page, PR comment, payload import, Action workflows, file writes and secrets** held up
  against the attacks tried (escaping, CSP, Host and Origin checks, CSRF, zip slip, `${{ }}`
  only through `env:`, no `pull_request_target`, keys scrubbed from the scheduler log).
* **Calculations.** About 150 functions outside sweep 1's list match independent references
  (scipy, statsmodels, brute force, Monte Carlo or published rules), including all of tax,
  account, betting, crypto, operations, display, fx, sector, flows, policy and macro.
* **Exam keys.** All 182 flag, choice and pick keys read; none inverted or wrongly
  conditioned.
* **Branches.** All 35 branches besides `main` on the public repo are still there (cloud
  sessions cannot delete branches). Each tip is the head of a merged pull request, except
  `ws7-packs` and `exams-generator-framework`, which sweep 1 explained. The private repo's
  `ws8-private-repo` is merged. Nothing unmerged is left behind; MiniMe can delete them on
  GitHub or turn on "Automatically delete head branches".
