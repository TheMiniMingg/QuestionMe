# Full sweep audit 1 (2026-12-03)

The first of the two full-repo audits MiniMe asked for once the roadmap was built. Scope:
`TheMiniMingg/QuestionMe` (main and every branch) and the private
`TheMiniMingg/questionme-mingstreet`. The second sweep should read this log, re-check the
fixes, and spend its time on the areas listed under "Not covered in depth".

Baseline: main at `4fcee87`. ruff, ruff format and pyright were clean; 4329 tests passed and
4 failed locally on Linux (the sandbox bug below); CI on main was green on both OSes.

## Findings and what was done

| # | Severity | Area | Finding | Status |
| --- | --- | --- | --- | --- |
| 1 | Medium | Sandbox (Linux) | Model-written code could not start in strict mode when the virtual environment's `python` points through a symlink inside a hidden folder. uv does exactly that: `.venv/bin/python -> ~/.local/share/uv/python/cpython-3.12-<platform>/bin/python3.12`, where `cpython-3.12-<platform>` is a link to the exact version's folder. The hide plan bound kept folders by their real path only, so the link vanished under the tmpfs and `setpriv` failed with "No such file or directory". Every model-written calculation failed on such a Linux machine. CI did not see it because the runner's Python layout differs. | Fixed: `linux_hide_plan` now recreates every symlink met on the way to a kept path (and to the Python executable) inside the hidden folder (`L` lines in the plan). Regression test `test_linux_hide_plan_recreates_symlinks_on_the_way`; the 4 failing tests pass. Only links are recreated, so nothing hidden becomes readable. |
| 2 | Low | Exams | `build_item` gave each family 5 draws to find a valid item. Several generators reject about a third of their draws, so whole exams failed now and then: 5 failures in 9,300 exam builds (SI-EX-05 twice, BT-EX-03, FA-EX-01, OP-EX-01), and IC-EX-04 in another run. A failure aborts the exam run on the Mac. | Fixed: `MAX_ATTEMPTS` is 20. Same 300 seeds x 31 packs: 0 failures. Seeds that already worked give the same items. |
| 3 | Low | Exams | MR-EX-03's `hedge_failed_in_sample` flag was true on every draw (the second regime always had a positive correlation), so the flag tested nothing. | Fixed: the second regime's correlation is drawn from -0.6 to 0.6; the flag is now true on about 58% of draws. Grading is all-or-nothing across an item's answers, so this never let a wrong model pass. |
| 4 | Low | Docs | `docs/calc.md` said 147 functions and listed only wave 1 areas; main has 258 functions in 34 areas and `rates` has 8, not 4. | Fixed. |
| 5 | Medium | Roadmap (W8) | The replay harness (rebuild a past Mingstreet state and run a review on it) was never built. The private repo's PR #1 left "Replay on at least one past date" unchecked. Rebuilding past states from Mingstreet's git history needs Mingstreet's code repository, which QuestionMe must not touch until MiniMe points it there. | Open. Needs MiniMe: build it against the Mingstreet MCP's dated datasets now, or wait until the code repo is allowed. |
| 6 | Medium | Release | The private repo installs QuestionMe from `v0.0.1` (`6f6e4ec`), and its PR-check workflows pin the Action to the same commit. That tag predates PRs #12 to #34, so the private repo runs none of the wave 1 to 3 exams, the model-written sandbox, watch, web or the setup work. Checked: the private repo's 35 tests pass against current main except the test that requires installing from a tag. | Open. Needs a new tag after sweep 2 (MiniMe published `v0.0.1`), then bump the private repo's `pyproject.toml`, `uv.lock`, both `uses:` pins and `tests/test_install.py`. |
| 7 | Low | Exams | Some flag and pick answers are lopsided across draws: DV-EX-02 and EE-EX-05 `assignment_likely` (true 92%), GB-EX-04 `round_above_twice_chance` (false 92%), DI-EX-05 `runs_before_open` (empty about 90%). Not wrong, and grading is all-or-nothing, so a guess alone cannot pass. | Logged only. |
| 8 | Info | Dead code | Unused outside tests: `GitHubClient.head_repo_matches` (fork detection uses the event instead), `connectors.snapshots.snapshot_target` and `snapshot_manifest` (the review loop stores snapshots itself), `connectors.untrusted.scan_for_instructions` and `quote_untrusted` (the review uses `review/untrusted.py`), `memory.staleness.stale_counts`. Harmless; candidates for removal or wiring in. | Logged only. |
| 9 | Info | Branches | All 34 branches on the public repo and `ws8-private-repo` on the private repo belong to merged pull requests. Two tips were not a PR head: `ws7-packs` (only a later merge of main) and `exams-generator-framework` (commit `1f11c52`, whose changes reached main through #20). | Deleted after this audit's PR merged (list in the PR). |

## Checked and found sound

* **Math.** 40 reference checks against independent formulas or statsmodels: Black-Scholes
  price and all Greeks (calls and puts, with dividends), Black-76, implied vol round trip,
  CRR American put, put-call parity, expected move, bond price, Macaulay and modified
  duration, convexity, DV01, exact 100bp shock, YTM solve, Kelly (binary and continuous,
  growth rate), Wilson and Clopper-Pearson intervals, Holm/Bonferroni/BH, Merton (equity and
  equity-vol identities, PD, spread), WACC, DCF (end and mid year), gambler's ruin, odds
  overround, crypto liquidation price, margin call price, Taylor rule, Fisher, risk-neutral
  probability above and barrier touch, breakeven win rate, drawdown, Newey-West SE. All match.
* **Calc names.** The registry refuses a name declared twice at import, so collisions across
  waves cannot ship. `portfolio.liquidation_horizon` and `regimes.liquidation_horizon` are two
  different calculations (normal vs stressed), each named by its own pack.
* **Exam keys.** 300 seeds of every pack's exam build and grade their own keys; numeric keys
  must be the cited calculation's output (enforced by the framework).
* **Secrets and private data.** Pattern scan of every commit on every branch (Anthropic,
  OpenAI, GitHub, AWS, Slack, Google keys, private keys): nothing. No Mingstreet data in the
  public repo; pack content tests ban Mingstreet names. Nothing references or fetches
  Mingstreet's code repository (the private eval cases cite its PR numbers as evidence only).
* **Read-only.** No connector has a write path. The MCP client drops write-like tool names
  even when allowlisted. The only POST is FINRA's query/token request. The PR check skips
  fork PRs.
* **Prompt injection.** Fetched text is sanitized, quoted inside a random fence, and the
  quality gates reject questions that copy instruction-like or long fetched text.
* **Design rules.** Questions an own tool could answer go back to investigation
  (`QualityGate.SELF_ANSWERABLE`); MCP `respond` only records a proposal, and the user's own
  confirmation (app form, web page or CLI) makes it count.
* **Local web page.** Loopback only, Host check, login token to an HttpOnly SameSite=Strict
  cookie, CSRF token on every form, Origin check, body size cap.
* **Market calendar.** NYSE holidays, observed-day rules (including no Friday observance for
  a Saturday New Year's Day) and early closes checked for 2021 to 2027.
* **Docs.** All 126 `questionme ...` commands and flags in the README and `docs/` exist in
  the CLI.

## Not covered in depth (for sweep 2)

* Review loop internals: iteration budget and stop rules, ranking by stake, the coverage
  line, and how findings and questions are split, read end to end.
* Memory: dedup, resume, stale propagation and reopen thresholds.
* Scheduler: launchd catch-up after sleep, missed-run notices, the digest's timing.
* Free-data connectors against live hosts (the cloud session gets 403 from government data
  hosts; the first live run on the Mac confirms them).
* Wave 2 and 3 calculation math beyond the functions listed above (fx, tax, sector, flows,
  policy, display, ops).
* Choice and flag answer keys: their logic was spot-checked, not read for every family.
* macOS strict sandbox on a real Mac with a uv-managed Python (CI covers the runner's
  layout only).
