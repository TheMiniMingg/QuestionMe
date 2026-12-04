# Focused audit: model providers and API calls (2026-12-04)

One of five focused audits MiniMe asked for before the first real run ("lets open 5 threads
each running audits on different parts them", run twice each). This one covers the model
layer only: the Anthropic, OpenAI and `openai_compatible` providers (DeepSeek, Gemini,
xAI, OpenRouter, Ollama and other local servers), request and response shapes, structured
output and its fallbacks, thinking and output-token limits, retries, timeouts, pricing,
cost records and spend caps, and exam gating per model.

[Sweeps 1 to 4](sweep-4.md) were read first, and what they fixed is not reported again.
Every request was checked against the providers' current documentation (sources and dates
below), not against memory. Only the mock model and fake servers were used; no keys.

## Pass 1

Baseline: main at `5fc3e3b`. ruff, ruff format and pyright clean; 4503 tests passed and 3
skipped (macOS only) on Linux.

### Fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | High | Cost (Gemini, xAI) | Gemini's and xAI's OpenAI-style APIs leave thinking tokens out of `completion_tokens` and count them only in `total_tokens`, yet bill them as output ([Gemini OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai), [Gemini forum: usage in OpenAI compatibility](https://discuss.ai.google.dev/t/question-with-usage-in-openai-compatibility/98760), [xAI chat completions](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions), checked 2026-12-04). Cost records took `completion_tokens` as all output. Gemini 3 thinks at a high level by default, so a step that thought 4,000 tokens and wrote 20 was recorded at 20 output tokens, about 1/200 of its output cost. The per-call reservation still held (`max_tokens` bounds thinking on Gemini), but the monthly spend recorded, which the monthly cap reads, ran far below the bill. | Output is the total minus the prompt when the total holds more than prompt plus completion; with no total, `completion_tokens_details.reasoning_tokens` is added when it exceeds the completion count. OpenAI's own counts (reasoning already inside `completion_tokens`) are unchanged. Tests cover Gemini, xAI, OpenAI and a server with no total, and a Gemini call costed end to end through `ModelClient`. |
| 2 | Medium | Cost (routers, local servers) | A cost was priced only by the name the server answered with. OpenRouter answers with the model its router picked, and a local server with the model it has loaded ([OpenRouter API overview](https://openrouter.ai/docs/api/reference/overview), checked 2026-12-04), so the price the user set for the model they asked for was never used: every call fell to the `openai_compatible` fallback of $60 in and $270 out per million tokens. A call worth $0.01 was recorded as about $1, and the monthly cap ran out within a few dozen calls. | A cost is priced for the model that answered when it has a price, else for the model asked for (marked an estimate), and only then at the fallback. Tests cover a router answering under another name and a priced answered name winning. |
| 3 | Medium | Requests (Gemini, gateways) | Review steps send `temperature: 0`. On Gemini, Google warns that "setting the temperature below 1.0 may lead to unexpected behavior, such as looping or degraded performance" ([Gemini 3 guide](https://ai.google.dev/gemini-api/docs/gemini-3), checked 2026-12-04), and a loop runs to the output limit, at full cost. OpenAI's reasoning models refuse `temperature`; the `openai` provider already left it out, but through a gateway (`openai/gpt-6.2-sol` on OpenRouter, an Azure deployment) it was still sent, and every call failed. | `openai_compatible` leaves `temperature` out for Gemini models and for OpenAI reasoning model names, read after the last `/` (`models/gemini-...`, `google/gemini-...`, `openai/o4-mini`). DeepSeek, Llama, gpt-oss and Grok still get it. Parametrized tests. |
| 4 | Medium | Retries (Anthropic) | An overload or server error that arrives inside a stream after its 200 reply is not retried by the SDK ("The SDK doesn't retry an error in a stream", [API errors](https://platform.claude.com/docs/en/api/errors), checked 2026-12-04). Every call streams, so a transient `overloaded_error` mid-answer failed the step outright, which at busy times is the likeliest failure on Claude. | `overloaded_error`, `api_error`, `timeout_error` and `rate_limit_error` arriving in a stream are retried as often as `max_retries` allows (2 by default), 2 then 5 seconds apart, and then reported as retryable. Other stream errors (`invalid_request_error`) and `max_retries=0` are not retried. Tests use a fake API that fails part-way. |
| 5 | Medium | Retries (Anthropic) | Found while checking #4: a connection that drops or stalls while a stream is read is raised by the SDK as a bare `httpx2.TransportError` ("A connection that drops or stalls mid-stream is raised as `httpx2.TransportError`", same page). It was neither retried nor turned into a `ModelError`, so it slipped past the step's error handling and failed the whole review, and no cost was recorded although the request had reached the API. On a laptop (Wi-Fi change, sleep) during a long thinking step this is likely. | Retried like #4; when retries run out it is a `ModelTransportError`, so the client records its worst case as an estimate and the step fails, not the review. `httpx2` is now a declared dependency (both SDKs already required it). Tests for a dropped connection, a read error and a read timeout, and a costed failure through `ModelClient`. |
| 6 | Medium | Exam gating | Exam passes are stored for the model that answered, and a review looks for passes by the name in settings. A router or local server that answers under another name (`openrouter/auto`, an LM Studio alias) therefore never had its passes count: `questionme exams` kept showing "not taken", and reviews asked nothing in any gated topic, with no message saying why. `is_version_of` already covers dated suffixes. | `setup --check` and `exams run` now say when the model answered under another name, and give the exact `questionme setup --model ...` line (with its prices) that makes the two match. CLI tests for both. |
| 7 | Low | Errors (OpenAI) | OpenAI's pro models (`gpt-5.5-pro`) are served only through the Responses API ([gpt-5.5-pro](https://developers.openai.com/api/docs/models/gpt-5.5-pro), checked 2026-12-04). Choosing one gave "openai returned HTTP 404 ... invalid_request_error" on the first call, with nothing saying why. | That refusal is recognized by its fixed phrase and reported as "served only through OpenAI's Responses API ... for example with `questionme setup --model gpt-6.2-sol`" ([gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) offers Chat Completions). The body is read only for that phrase and never shown, and a test checks prompt text is not echoed. |
| 8 | Low | Prices | `claude-opus-4-5` (deprecated, retires 2027-01-22) and `claude-mythos-5` had no entry. Opus 4.5 was costed at the Anthropic fallback, twice its price, and both were marked estimates. | Both added from the [pricing page](https://platform.claude.com/docs/en/about-claude/pricing) (checked 2026-12-04), which every Anthropic and OpenAI entry still matches. A test checks each Anthropic model the API serves has an entry. |
| 9 | Low | Docs | The README suggested "a cheaper one for the exams" through `step_models`. Exams always examine the review model (a pass counts only for the model that took it), so that setting did nothing, and following the advice would not have saved anything. | README and `models-and-data.md` say a review and its exams use one model, picked by `step_models["review"]`, and describe thinking tokens, sampling, stream retries and answered-under-another-name pricing. |

### Logged, not changed

| Area | Note |
| --- | --- |
| xAI output limit | xAI's docs say its token limit does not cover reasoning, so a call there can cost more than the worst case a cap reserved. The full cost is still recorded afterwards, so the next call sees it. A hard bound would need a provider-side setting xAI does not offer. |
| Retried attempts | Attempts the SDK retries after a timeout, and stream attempts that failed part-way, write no cost record of their own. Anthropic does not document billing for a stream that errored part-way; a timed-out OpenAI request may be billed. The record of the call that finally works covers only itself. |
| Offline connection failures | A call that fails to connect records its worst case as an estimate (sweep 3's choice, so a cap cannot be dodged by flaky networks). Offline, that adds phantom spend until the month rolls over. |
| Claude effort | Opus 5.5 defaults to medium effort; QuestionMe does not set it (logged in sweep 3). |
| Prompt caching | No `cache_control` is sent, so the long system prompts repeated across review steps are billed in full each time. A cost saving, not a fault. |
| Unverified until a live run | Whether Gemini accepts every step's `json_schema` as sent, Gemini's real usage numbers, and what name OpenRouter returns for a fixed slug (the docs do not say). Gemini 3 at its default high thinking may reach the 8,192-token output room more often, which the one retry with twice the room covers. |
| DeepSeek | Its `insufficient_system_resource` finish reason is treated like any cut-off answer, retried once with more room. |

### Checked and found sound

* Request shapes against the current docs: Anthropic streaming with `get_final_message()`,
  `output_config.format` with the rewritten schema, no `temperature`; OpenAI
  `max_completion_tokens` and `json_schema`; `openai_compatible` `max_tokens` and the
  DeepSeek `json_object` fallback ([DeepSeek create chat completion](https://api-docs.deepseek.com/api/create-chat-completion),
  models `deepseek-flash` and `deepseek-v4-pro`); Ollama's OpenAI compatibility
  ([docs](https://docs.ollama.com/api/openai-compatibility)).
* `gpt-6.2-sol`, the README's OpenAI example, offers Chat Completions. The README's Gemini
  base URL and DeepSeek model names are current.
* OpenAI and Anthropic price tables match their pricing pages exactly; OpenAI's cached
  tokens are moved out of `prompt_tokens` so input counts stay disjoint.
* Spend caps reserve the worst case (prompt counted high, full `max_tokens`) before a call,
  under a lock, and release it after; a transport failure records the worst case.
* Preserved-thinking rules do not apply: QuestionMe sends text-only assistant turns and no
  thinking blocks.
* Keys: the `openai_compatible` client always gets an explicit key (a placeholder when none
  is set), and base URLs never come from `ANTHROPIC_BASE_URL` or `OPENAI_BASE_URL`.

### Audit of the fixes

Read back after writing, against the same docs. The Anthropic retry first replaced the try
block in place and left its other `except` clauses unreachable; it was restructured into
`_stream()` with the loop in `complete()`. Re-reading the API errors page for #4 turned up
#5, fixed in the same PR. A body that drops part-way on the OpenAI side was checked too: the
OpenAI SDK reads non-streamed bodies inside its retry loop, so it is retried and reported as
a transport failure already. The notes in #6 were checked not to fire for a dated version
or the mock's own aliases. The stricter token counting in #1 at first read a count written
as a whole float (`18.0`), which the old code accepted, as zero; it accepts those again.
Tests were run with the fixes stashed: they fail, so they catch each finding. After the
fixes, rebased on main: 4,594 passed, 3 skipped; ruff, ruff format and pyright clean; CI
green on Linux and macOS. Merged as #51.

## Pass 2

A fresh look at the same area from the other end: what the first real run will do in
order (setup, the exams, then reviews), what it costs against the default caps, what a
local model on a Mac gets, and what leaves the machine. Pass 1's fixes were checked again
(below). Baseline: main at `568443e`.

### Fixed

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 10 | Medium | Exam gating | Any run that reached 80% passed its domain for good, however short. `exams run --items 1` with one right answer switched a topic on, although the packs' exams are 10 to 32 questions long. | A pass needs a full-length run (the pack's `items_per_run`) or the private held-out set. Shorter runs are saved and shown as "a try-out: only a full run of N items can pass". `ExamResult` records `items_required`, and its check enforces the rule; results saved before it are unchanged. |
| 11 | Medium | Cost (setup) | Setup counted only the exams not passed yet, but then started `exams run --yes` for every exam. Running setup again, as the README invites, paid for all of them again (about 435 questions) to fill one gap. | Setup passes the pack ids still to take. |
| 12 | Medium | Cost (exams) | Exams count toward the monthly cap ($50 by default) and nothing said so or showed a figure. On a thinking model a full first run (about 435 calls) can plausibly take a large share of the month; once the cap is reached the remaining exams stop and every review is refused until the month ends. | `exams run` shows this month's spend against the cap before it starts, with what happens if exams reach it, then each exam's cost and the total. |
| 13 | Medium | Local models | Ollama gives models a 4k-token context on computers with less than 24 GiB of GPU memory and its OpenAI-style API cannot raise it ("The OpenAI API does not have a way of setting the context size for a model", [OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility); "< 24 GiB VRAM: 4k context", [context length](https://docs.ollama.com/context-length), checked 2026-12-04). A review step's prompt plus 8,192 tokens of output room does not fit, so a local model on a typical Mac would work from a cut-down prompt. Nothing said so. | Setup prints how to raise it (`OLLAMA_CONTEXT_LENGTH=64000`, Ollama's own advice for agents and coding tools, or the app's slider) when the server is Ollama on this machine; README and `models-and-data.md` say it too. |
| 14 | Low | Privacy | The OpenAI SDK fills `OpenAI-Organization` and `OpenAI-Project` from `OPENAI_ORG_ID` and `OPENAI_PROJECT_ID`, and sent them to DeepSeek, OpenRouter or any other `openai_compatible` server (reproduced with a fake server). They are account ids, not keys, but they identify the user's OpenAI account to another company. | `openai_compatible` omits both headers; the `openai` provider still sends them to OpenAI. |
| 15 | Low | Review steps | A refusal (`refusal`; OpenAI's `content_filter`) or a full context window (`model_context_window_exceeded`) was treated as invalid JSON and asked again with "that output was invalid", which cannot change either, cost a call, and ended with a misleading "did not validate". Opus 5.5's broader classifiers make refusals likelier than before. | The step fails at once and says the model declined, or that the prompt and answer filled the context. A cut-off answer is still asked again with twice the room. |
| 16 | Low | Docs | A router's automatic choice (`openrouter/auto`) can never pass an exam (a run must come from one model version), and nothing said so. | `models-and-data.md` says to pick a fixed model, and describes the exam rules above. |

### Logged, not changed

| Area | Note |
| --- | --- |
| Exam passes | **Fixed in the follow-up below.** Any full-length pass counts for good: a later failed run of the same model version does not switch the domain off, and a failed exam can be re-run with new seeds until one passes. Pooling every full run's answers per model version would be the sturdier rule. A pass also outlives a new version of its pack: the pack audits of 2026-12-04 corrected some exam answers and moved packs to new versions, and a pass on the old exam would still count (no exam has been taken yet, so nothing is affected today). A design choice for MiniMe. |
| OpenRouter cost | OpenRouter returns each call's cost (`usage.cost`, "Cost in credits"; its FAQ says "the base currency is US dollars", [FAQ](https://openrouter.ai/docs/faq)). It could replace the estimate for routed calls once a live run confirms the unit. |
| `.localhost` | Names under `.localhost` count as this machine for `local_only` sources, as RFC 6761 reserves them. A resolver that answered them otherwise would defeat that; it needs the user to set such a URL. |
| JSON-mode fallback | Any 400 or 422 from an `openai_compatible` server on a schema request is retried once in JSON mode, including one about prompt length: one wasted call before the error. |
| Retry room near the end of a budget | A cut-off answer's retry with twice the room can be fitted back down to 4,096 tokens near the end of a review's budget (sweep 4's floor), so it may not help there. |
| PR check | The GitHub PR check calls its provider directly, not through the model client, so it has no worst-case check before a call (the review's meter stops after the budget is spent, so it can go over by one call), no cost for a call lost in transit, and a model with no known price is costed at $0, where the client would use the high fallback. On Claude, as the private repo's check is set up, only the one-call overshoot applies (about $0.20 on Opus 5.5 against its $1). An `openai_compatible` PR-check model would need a price in the check's config before its budget could limit spend, which the config cannot take yet. |

### Pass 1 checked again

* #1: Gemini, xAI, OpenAI and no-total usage shapes re-run, and whole-float counts (fixed
  before merge). #2: a priced answered name still wins; local servers stay free. #3: the
  name after the last `/` is what is matched, so `google/gemini-...` and `openai/o4-mini`
  are caught and `gpt-oss`, `grok` and `deepseek` are not. #4 and #5: three attempts, 2 then
  5 seconds apart, then a costed transport failure. #6: no note for dated versions or the
  mock. #7 to #9: unchanged on main.
* Opus 5.5, the default: thinking is always on and medium effort by default; QuestionMe
  sends no `thinking`, `tools`, `tool_choice` or sampling parameters, so none of its 400s
  apply. Exam answers use a closed schema and go through the same rewrite.
* Source policies: `local_only` content goes only to the mock or a loopback server.

### Audit of the fixes

Read back against the same docs. An assistant-turn change considered during the pass was
dropped because the API rule behind it could not be confirmed in the docs. The tests were
run with the source fixes stashed: 10 fail, one or more for each finding. The exam rule was
checked against every pack (31 exams, 10 to 32 questions, 435 in all), and the private
held-out path still passes. After the fixes, rebased on main: 4,628 passed, 3 skipped; ruff,
ruff format and pyright clean.

## Follow-up: exam passes tied to their exam

Pass 2 logged one design question about exam passes for MiniMe: a pass counted for good,
even after a later failed run, and even after a pack update corrected that exam. The pack
audits of the same day were editing exams (the math audit, #61, fixed the answer keys of
MA-EX-07 and PS-EX-03, one of them together with `macro.seasonal_check`, without a pack
version bump), so the decision was
to tie each pass to the exam it was taken on before the first real run, and to pool runs.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 17 | Medium | Exam gating | A pass outlived a change to its exam. Pack versions do not track exam changes (#61's answer-key fixes left them as they were), so nothing could tell a pass on the old exam from one on the current exam. | Each run stores `exam_version`, a fingerprint of the exam: its spec, generator modules and the helpers they import, the source of every calculation they call or that a `calc:` answer check names, the exam framework and the exam prompt (`questionme.exams.standing`). Runs on any other version stop counting; setup and `questionme exams` show only that topic as due. The fingerprint reads source text, so it is the same on every computer with the same QuestionMe. |
| 18 | Medium | Exam gating | Any one passing run switched a topic on for good: a later failed run did nothing, and a failed exam could be re-run with new seeds until one passed. | Every full-length run of one exact model version on the current exam is pooled, failed runs too; a topic is on while the pooled score reaches the pass mark. Reviews, setup, the doctor, `questionme exams`, learning proposals, the PR check export and the PR check itself use this one rule. |
| 19 | Low | Exam gating | Learning proposals checked exams for the default model, not the review model (`step_models["review"]`) that exams examine, and their note told the user to run `questionme exam`, a command that does not exist. | They use the review model and say `questionme exams run`. |

Choices made, logged here:

- Runs recorded before this change have no fingerprint and no longer count. No real exam had
  been taken yet; anyone who had will see those topics as due again.
- A comment-only edit to a generator module or a shared helper also asks for a new run.
  Hashing source text rather than syntax keeps the fingerprint the same across Python
  versions (the PR check runs on GitHub's Linux, exams run on the user's Mac). A
  calculation's own helpers and its input and output models are not part of the
  fingerprint: finding a class's source parses its whole module and took seconds.
- The PR check export now writes every full run on the current exams, failed ones too, and
  the PR check pools them against the packs it loads. Export from the QuestionMe version
  the PR check installs, and again after an update that changes an exam.
- Held-out runs record the public exam's fingerprint and pool with the public runs.

Audit of the change: 16 new tests in `tests/exams/test_standing.py` (fingerprint stable and
distinct for all 31 exams, follows the spec, a generator edit and a calculation edit only
for the exams that use them; pooling; try-outs, earlier versions and pre-fingerprint runs
left out; each model version pooled on its own; the review gate, setup, the PR check
export and loader, and learning proposals). Fingerprinting all 31 exams takes about 0.1 s
once the packs are loaded.
