# Full sweep audit 3 (2026-12-04)

The third of four full audits, and the first of the two MiniMe asked for once everything was
built ("Do 2 more audits of everything. Then I want to start actually using QuestionMe").
Scope: `TheMiniMingg/QuestionMe` (main and every branch) and the private
`TheMiniMingg/questionme-mingstreet`. Focus: what is newest (the replay harness, PR #38's
pack-check questions) and readiness for the first real run on MiniMe's Mac (setup, doctor,
a review on a real provider, the scheduler, Mingstreet sign-in). Only the mock model was
used; no keys. Sweep 4 runs independently after this one.

Baseline: main at `8ec58ec` (version 0.1.1). ruff, ruff format and pyright clean; 4442 tests
passed and 3 skipped (macOS only) on Linux.

## Fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | High | Models | Thinking counts against `max_tokens`, and Claude Opus 5.5 (the default model) cannot turn thinking off. Exams sent 1,024 tokens of room and review steps 4,096. A long think cut the JSON answer off: an exam item with no answer grades as wrong (so domains fail and reviews skip them), and a review step was told its cut-off output was "invalid" and failed on the second cut. The setup test call had 64 tokens, which a thinking model can spend before it says "OK". The mock and CI cannot show this. | Review steps and exams get 8,192 tokens (`STEP_MAX_TOKENS`, `EXAM_MAX_TOKENS`); a reply cut off at the limit (`max_tokens`, or OpenAI's `length`) is asked once more with twice the room, and both calls are recorded. The setup test call gets 1,024. 8,192 keeps an ask step's worst case (about $0.32 on Opus 5.5) inside the 20% of a $2 review kept for asking. |
| 2 | High | Models (OpenAI) | `temperature` (0 for reviews and exams) was sent to every OpenAI model. OpenAI's reasoning models (o-series, GPT-5, GPT-6, including the default `gpt-6.2-sol`) refuse `temperature` unless reasoning is off, so every review step and exam item on the default OpenAI model would fail. | Not sent to o-series or GPT-5-and-later models on the official API; local servers still get it. |
| 3 | Medium | Replay | Bare dates were compared as UTC days. An evening moment in New York (after 19:00 ET) is already the next UTC day, so a row dated the next New York day passed the rules and the leak scan as "the moment's own day", `clip_day` asked for the next day's archive, and `clip_until` let the next day in. No current case is affected (MS-EVAL-010/011 are 15:33 ET; bare-day moments are 18:59 ET), but an evening case would leak a day. | `ReplayInput.day_tz` (default UTC) names the zone the sources' bare dates are days of; the wrapper reads bare dates and zone-less times in it, and `clip_day`, `clip_until`, `day_ends`, the leak scan and context facts follow it. The private repo sets `America/New_York`. |
| 4 | Low | Replay | `keep_rows("")` and `only_keys("")` did nothing to a payload that is itself the list, so undated rows (later marks, outcomes) stayed. No current rule uses an empty path. | Both filter a root list. |
| 5 | Low | Doctor | A scheduler file installed long ago that never ran (a failed `launchctl bootstrap`, or no systemd user session) showed "installed, has not run yet" forever, with no fix. | After 20 minutes it says it has never run and is probably not loaded, with `questionme schedule install`. |

Private repo (`questionme-mingstreet`), separate PR:

| # | Sev | Finding | Fix |
| --- | --- | --- | --- |
| 6 | Medium | It pinned QuestionMe to `5e3cf3c`, before PR #38 (pack-check questions) and these fixes. | Pinned to the merge of this sweep. |
| 7 | Low | Mingstreet replays used UTC days. | Cases set `day_tz="America/New_York"`. |
| 8 | Low | `_trade_as_of` read a bare `entryDate` or `exitDate` as the start of its day, so a trade that closed later on the moment's day would show as closed with its result. Mingstreet writes full timestamps today, so no current read is affected. | A bare entry or exit date counts only once its New York day is over (an exit not yet over leaves the trade open, an entry not yet over leaves it out). |
| 9 | Low | `ci.yml` used tag refs for `checkout` and `setup-uv` (sweep 2 logged it). | Pinned to the SHAs the public workflows use. |

## Checked and found sound

* **Sweep 1 and 2 fixes hold.** Their regression tests pass, and the fence was tried again
  with 19 closing-tag variants (zero-width, soft hyphen, word joiner, combining marks,
  full-width and small-capital letters, spaces, tabs, newlines, attributes): none closes it.
* **PR #38.** A triggered pack check is asked as a judgement with its finding first under
  what was checked and quoted in the prompt; it skips the self-answer gate; INFO-stake
  checks are not asked; a resumed review carries the finding and its hypothesis together.
* **Replay leak-safety.** The answer key cannot reach `run_replay` (type check); context
  facts after the moment are held back; reads without a rule are refused before the source
  is called; refusal reasons never quote the later value; titles and listed locators with
  later dates are dropped; `generated_at` is removed and rebuilt items are stamped with the
  moment; each replay runs in its own empty store with only passed exams copied in; no
  calculation reads the clock (`calc/` has no `now()`); model-written code is off unless
  asked. MS-EVAL-010/011 rebuild with no later value (the private tests check 12 tokens).
* **Mingstreet's `entry_date`** is a full ISO timestamp (`2026-12-02T16:09:18.084Z`, read
  live from the Mingstreet MCP), so the Top Picks follow-up's "opened by this run" path
  works. This closes sweep 2's open item.
* **First-run flow (Linux, mock, fresh home and data folder):** `setup --yes --provider
  mock` stores settings, registers with Claude Code, reports the scheduler failure in a
  container without a user bus, and ends with a health check in which every problem names
  its fix (a scheduler that has not ticked yet is expected to within 5 minutes); `examples copy`, `exams run` and `review` run end to end.
* **OAuth.** The SDK internals QuestionMe overrides (`_initialize`,
  `_handle_refresh_response`, `token_expiry_time`, `auth_server_url`) exist in the locked
  `mcp` 1.30.0; tokens go to the keychain; background reads never open a browser.
* **Anthropic provider** matches the current API: streaming with `get_final_message()`,
  `output_config.format` for JSON, no sampling parameters, no fallback models, refusals
  reported as `stop_reason="refusal"`.
* **Branches.** All 37 branches besides `main` on the public repo are heads of merged pull
  requests except `ws7-packs` and `exams-generator-framework` (explained in sweep 1). The
  private repo's `replay-harness` and `ws8-private-repo` are merged. Nothing is left
  unmerged; deleting them needs MiniMe (cloud sessions cannot).

## Logged, not changed

* **Effort on Claude Opus 5.5.** QuestionMe sends no `effort`, so Opus 5.5 runs at its
  default, `medium` (Opus 5 defaulted to `high`). Medium keeps exams and reviews cheaper;
  `high` may pass more exams. Worth a setting if the first exam run scores low.
* **Exam cost on a real model.** 31 exams, 435 calls. On Opus 5.5 each answer is a short
  prompt plus thinking, so expect very roughly $10 to $30 for a full run (an estimate, not
  measured); the $50 monthly cap applies and `exams run <domain>` takes a subset.
* **`uv tool install` does not use `uv.lock`.** A fresh install resolves the newest `mcp`
  below 2, and QuestionMe's OAuth code overrides private SDK methods. If sign-in breaks
  after an `mcp` release, `uv tool install --with "mcp==1.30.0" ...` pins it.
* **Timeouts.** A model call times out at 120 seconds. Streaming (Anthropic) keeps the
  connection alive while the model thinks; OpenAI calls are not streamed, so a long think on
  a slow reasoning model could time out (the SDK retries twice).
* **macOS keychain prompts.** Keys and tokens are stored by the Python that ran `setup`; the
  scheduler uses the same Python, so no prompt. After `uv python upgrade` or a reinstall,
  macOS may ask once whether the new Python may read them: choose "Always Allow".
* **`claude mcp get` parsing** splits `Args:` on spaces, so a QuestionMe installed under a
  path with a space is re-registered on every setup (harmless).
* Everything in sweep 2's "Logged, not changed" list still stands.

## Needs MiniMe

* Tag `v0.1.2` on the merge of this sweep (or later) once sweep 4 is done; `v0.1.0` predates
  sweep 2 and PR #38.
* Delete the merged branches, or turn on "Automatically delete head branches".
* The eval labels (`labelling.xlsx`) are still open; replay and eval scores stay
  provisional until they are in.
