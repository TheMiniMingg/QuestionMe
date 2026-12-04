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
as a whole float (`18.0`), which the old code accepted, as zero; it accepts those again. Tests were run with the fixes stashed: they fail, so they catch
each finding. After the fixes: 4,537 passed, 3 skipped; ruff, ruff format and pyright clean.
