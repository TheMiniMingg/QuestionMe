# Full sweep audit 4 (2026-12-04)

The last of the four full audits, and the second of the two MiniMe asked for before the
first real use ("Do 2 more audits of everything. Then I want to start actually using
QuestionMe"). Scope: `TheMiniMingg/QuestionMe` (main and every branch) and the private
`TheMiniMingg/questionme-mingstreet`. Sweeps [1](sweep-1.md), [2](sweep-2.md) and
[3](sweep-3.md) were read first; their fixes hold (their regression tests pass) and they are
not re-reported. The angle this time: what the first real run on a Mac will actually send
to a real provider, checked against the providers' current documentation rather than the
mock, plus small budgets, math spot checks and the README read literally. Only the mock
model and canned HTTP replies were used; no keys.

Baseline: main at `b9f5075` (version 0.1.1). ruff, ruff format and pyright clean; 4452 tests
passed and 3 skipped (macOS only) on Linux. After the fixes: 4480 passed, 3 skipped.

## Fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Critical | Models (Anthropic) | Every review step sent pydantic's own JSON Schema as `output_config.format`. Anthropic's structured outputs take only a subset of JSON Schema: every object must say `additionalProperties: false`, and "if you use an unsupported feature, you'll receive a 400 error" ([structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs), checked 2026-12-04). None of the 16 step schemas closed their objects, and the ask step's free-form `presentation.request` had no type at all. The SDK rewrites a schema only when it is given a pydantic type, not a raw `output_config`. So on Claude (the default provider) every review, PR check and Claude-started review would have failed at its first step. Exams were not affected (their answer schema is already closed). The mock and every test passed the schema through untouched, so nothing could show it. | `anthropic_schema()` rewrites each schema with the SDK's `transform_schema` before sending (closes objects, moves length, range and default keywords into descriptions, `oneOf` to `anyOf`); a value with no type is asked for as JSON text and decoded on the way back. The answer is still checked against the original schema. A schema that still cannot be rewritten is left out with a warning instead of failing the call. A test checks every step schema against the documented rules and limits (24 optional and 16 union-typed parameters), and a whole review now runs through the real Anthropic adapter against a fake API that answers 400 the way the real one does. |
| 2 | Critical | Models (Anthropic) | Behind #1: a plan step's calculation `inputs` is a map with open keys (`dict[str, JSONValue]`). Closed by the rewrite with no listed keys, "Claude can only return `{}` for it" (same page, "Objects with arbitrary keys"). Every calculation the model planned would have run with no inputs and failed, so investigation could never settle anything with code on Claude. | Open maps are asked for as JSON text and decoded (`decode_json_text`); the schema test refuses an object with no keys, and the whole-review test checks that a calculation runs with the model's inputs. |
| 3 | High | Review budget | Every call is checked against the review's cap at its worst case: the prompt counted high plus the full 8,192 tokens of output, about $0.17 to $0.30 a step on Claude Opus 5.5. Investigation stops with 20% left, which on a $1 review (the private repo's PR check) is $0.20, less than one ask's worst case. The ask was refused, and the refusal also halted the review, so it ended with no questions at all although the money it would actually use was there. Reproduced: a $0.80 review priced like Opus 5.5 investigated, then logged "Refused: this call could cost up to $0.1904, and this review's spend is $0.6480 of a $0.80 cap" and asked nothing. | Near the end of a review's budget a call's output room is lowered to what is left (`fit_to_review_budget`, not below 4,096 tokens), and a refusal by the review's own cap ends the investigating but no longer the asking. A user spend cap (monthly, per call) still halts everything. |
| 4 | Medium | Models (OpenAI) | Each call's timeout was a fixed 120 seconds (`ModelRequest.timeout_s`), overriding the provider timeout in settings (600 by default), which therefore did nothing. OpenAI calls are not streamed, so a reasoning model writing up to 8,192 tokens (16,384 on the retry for a cut-off answer) sends nothing until it finishes; a long think timed out, was retried twice by the SDK (each possibly billed) and failed the step. Sweep 3 logged the risk. | A call uses the provider's configured `timeout_s` unless it names its own (setup's test call keeps 60 seconds). |
| 5 | Low | Scheduler (macOS) | `launchctl bootout` returns before launchd has let go of the old agent, so the `bootstrap` straight after it (running `questionme setup` a second time, which the README invites) can fail with "5: Input/output error" and leave the scheduler unloaded. | Bootstrap is tried up to 3 times, 1 and 2 seconds apart, before the failure is reported. |
| 6 | Low | Calculations | `risk.drawdown` reads `values` as returns by default. An equity curve near 1.0 sent without `kind="equity"` (an easy model slip) compounded into a finite, plausible and wrong drawdown; price levels overflowed into a pydantic error. | It refuses returns below -100% and values whose median size is 0.5 or more ("these look like equity or price levels; pass kind='equity'"). |
| 7 | Low | Docs | The README told users to pin `v0.1.1`, a tag that does not exist. `getting-started.md` skipped step 2 and said "Not every domain has an exam yet" (all 31 have one). The model docs did not mention timeouts or the Anthropic schema rewrite. | README points at `v0.1.2` and says why it matters on Claude; steps renumbered; the exam sentence corrected; `models-and-data.md` and `review.md` describe timeouts, the schema rewrite and the fitted output room. |
| 8 | Info | Release | The fixes need a version of their own to tag (0.1.1 is untagged and has #1 to #4). | `pyproject.toml` and `uv.lock` say 0.1.2. |

Private repo (`questionme-mingstreet`), separate PR:

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 9 | High | It pins QuestionMe and the PR-check Action to `b9f5075`, which has #1 to #4. Its PR check runs on `claude-opus-5-5` with a $1 cap, exactly the case in #1 and #3. | Re-pinned to the merge of this sweep. |

### Audit of the fixes

Read back after writing, with these corrections before merge: the output-room fitting first
ran outside the step's error handling, so a provider that is not set up would have failed
the whole review with a traceback instead of failing the step (moved inside); and the first
schema rewrite fixed `presentation.request` but closed `CallOut.inputs` to `{}`, which the
whole-review test caught once its fake API answered the way the real grammar does (that is
#2).

## Checked and found sound

* **Sweeps 1 to 3** hold: their regression tests pass on this branch.
* **Anthropic request shape** against the current docs: streaming with
  `get_final_message()`, no `temperature` (refused on every model from API version
  2026-10-21), no `thinking` sent (Opus 5.5 cannot turn it off; omitting it runs adaptive),
  no fallbacks, refusals and `max_tokens` stops handled. Exam answer schemas fit the subset
  as they are. Step schemas after the rewrite stay well inside the documented limits (the
  ask step has 13 optional and 3 union-typed parameters; the limits are 24 and 16). No
  schema property asks for the model's reasoning, which the docs say can draw a
  `reasoning_extraction` refusal. Enum casing (not guaranteed by the grammar) is harmless:
  exam grading compares case-insensitively and step enums are lower-case single words.
* **Math spot checks** outside sweeps 1 and 2's lists, against scipy and statsmodels:
  historical, normal and Cornish-Fisher VaR and ES; Kupiec and Christoffersen backtests;
  Sharpe standard error (Mertens); deflated Sharpe (Bailey and López de Prado); exact
  binomial test; Brier score and its decomposition; Ornstein-Uhlenbeck half-life; Ljung-Box;
  minimum-variance hedge ratio; Monte Carlo European put against Black-Scholes; beta-binomial
  posterior; Welch's t-test; effective sample size; t-test power. All match.
* **Logs.** Optional data keys in query strings (FRED, for example) are masked in httpx's
  request log lines before they reach the scheduler log (checked by running the connector
  with logging at INFO).
* **Replay.** Prompts carry no current date; no step reads the clock into a prompt; the
  docs already say a model trained after the moment may know the outcome.
* **Privacy.** No Mingstreet data, private names or keys in the public repo (pattern scan
  of the tree); the data folder and logs are created 0700.
* **Branches.** No new unmerged work on either repository; the merged branches listed in
  sweep 3 remain (cloud sessions cannot delete branches).

## Logged, not changed

* **Exams take a while.** `exams run` asks one item at a time: 31 exams, about 435 calls.
  On Opus 5.5 at medium effort that is very roughly 30 minutes to 2 hours, and the
  $10 to $30 estimate from sweep 3 stands. Setup offers to run them in the background.
* **A fitted call can still be cut off.** A step whose output room was lowered near the end
  of a budget, then cut off by a long think, gets the usual one retry, fitted again to what
  is left, which may be cut off too. The hard cap holds either way.
* **OpenAI structured output is not strict** (`strict: false`), so the model is guided by
  the schema but not held to it; every answer is still validated in code.
* Everything in sweep 2's and sweep 3's "Logged, not changed" lists still stands, except the
  120-second timeout (fixed here, #4).

## Needs MiniMe

* Tag `v0.1.2` on the merge of this sweep. `v0.1.0` (and any tag before this sweep) cannot
  run a review on Claude.
* Delete the merged branches, or turn on "Automatically delete head branches".
* The eval labels (`labelling.xlsx`) are still open.
