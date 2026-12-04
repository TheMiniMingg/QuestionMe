# Models, keys, spend and your data

This page covers workstream W2: the model layer, secrets, settings, and the `setup`,
`export`, `import`, `backup`, `bundle` and `costs` commands.

## Setup

```sh
questionme setup
```

Setup asks only for what it cannot find out itself:

- **Provider and key.** A key already in `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`, or already
  in the keychain, is used without asking. A local model server that is running (Ollama on
  port 11434, LM Studio on 1234) is offered. Otherwise it asks once and stores the key in
  the system keychain (the macOS Keychain on a Mac).
- **SEC EDGAR contact** name and email, which EDGAR asks every automated client to send.
  The contact defaults to your git `user.name` and `user.email`. No other data source needs
  a sign-up (see [free-data.md](free-data.md)); `questionme setup --more-keys` also asks for
  the optional FRED, BLS, BEA and FINRA keys, which only add limits and datasets.
- **Backup folder.** Refused if it is inside any git working tree or inside the data folder.
- **Test call.** One short call that shows its exact model version and cost. If the
  provider refuses the key (HTTP 401), setup asks for the right one and tests again;
  `questionme setup --replace-key` replaces a stored key at any time.

Run it again any time to change something. For scripts and CI:

```sh
echo "$KEY" | questionme setup --yes --provider anthropic --key-stdin --check
questionme setup --yes --provider openai_compatible --base-url http://localhost:11434/v1 --model llama3.3
```

Keys are never accepted as command-line arguments (they would land in shell history). A key
piped with `--key-stdin` replaces the stored one.

## Where things live

| What | Where | In exports, backups, bundles? |
| --- | --- | --- |
| Model keys, optional data keys, tokens | Keychain (service `questionme`) or environment variables | Never |
| Settings (no secrets) | `settings.json` in the data folder | Exports and backups; bundles get only its shape |
| Records, cost log | `questionme.db` in the data folder | Exports and backups; bundles get counts and structure |
| Review run logs, delivered digests, scheduler output | `review-logs/`, `deliveries/`, `logs/` in the data folder | Exports and backups (not `logs/`); never bundles |
| Copies of what each review read (secrets removed), replays you kept | `blobs/`, `replays/` in the data folder | Exports and backups; never bundles |
| Broker trades you imported, the Webull sign-in token | `trades/` in the data folder | Never |

Secrets are read in this order: `QUESTIONME_<NAME>` (for example
`QUESTIONME_ANTHROPIC_API_KEY`), then the provider's usual variable (`ANTHROPIC_API_KEY`,
`OPENAI_API_KEY`, `FRED_API_KEY`, `GITHUB_TOKEN`), then the keychain. Set
`QUESTIONME_NO_KEYRING=1` to skip the keychain (containers, CI). The settings file refuses
anything shaped like a key, so a key pasted into the wrong prompt is never written there.

## Model layer

Code calls models through one client, `questionme.models.ModelClient` (build it with
`build_client(store, settings)`):

```python
call = await client.ask("map", "Describe this repository", sources=["git:engine"])
call.response.text  # the output
call.response.model  # the exact model version that answered
call.cost.cost_usd  # dollars, computed by code from the provider's usage report
```

- **Providers:** `anthropic` (official SDK, streaming, structured output through JSON
  Schema, no sampling parameters, no server-side fallback to another model), `openai` and
  `openai_compatible` (Chat Completions; any OpenAI-style API: hosted ones such as DeepSeek,
  Gemini, OpenRouter, Groq, Mistral and xAI, and local servers such as Ollama, LM Studio and
  vLLM), and `mock` (deterministic and offline, for tests and cloud sessions). The README's
  [supported model providers](../README.md#supported-model-providers) table lists their
  server URLs. When an `openai_compatible` server refuses a `json_schema` response format
  (DeepSeek's API takes only `json_object`), the provider retries once in JSON mode with
  the schema written into the system prompt, and keeps using JSON mode for that server.
- **Which model.** `default_model` in settings, and `step_models`: `review` for every
  step of a review, `review:<step>` for one step (see [A model per step](#a-model-per-step)),
  or another purpose or a prefix ending in `:`. `exams run` examines every model a review
  uses, because a pass switches domains on only for the model that took the exam; an entry
  such as `exam:` does not apply. A provider is set up on first use, so one missing its key
  fails only the calls routed to it.
- **Endpoints.** Anthropic and OpenAI calls go to their official endpoints unless
  settings name another; `ANTHROPIC_BASE_URL` and `OPENAI_BASE_URL` are ignored. An
  `openai_compatible` server never gets `OPENAI_API_KEY`, nor the `OpenAI-Organization` and
  `OpenAI-Project` headers the SDK would fill from `OPENAI_ORG_ID` and `OPENAI_PROJECT_ID`.
- **Exams.** A topic is on while every full-length run (the pack's `items_per_run`, 10 to
  32 questions) of one model version on the current exam, pooled, scores 80%;
  `exams run --items N` with fewer is a try-out that is saved but never counts. Each run
  stores a fingerprint of its exam, so a QuestionMe update that changes an exam (an answer
  key fixed in a generator or a calculation, say) asks for that topic only to be taken
  again ([exams.md](exams.md#which-topics-are-on)). Setup takes only the exams not on yet. `exams run` shows this month's spend against the cap
  before it starts (exams count toward it) and what each exam cost. All answers in a run must
  come from one model version, so a router's automatic choice (`openrouter/auto`) cannot
  pass: pick a fixed model.
- **Local servers need room.** A review step's prompt plus its 8,192 tokens of output room
  must fit the model's context. Ollama gives models 4k tokens of context on computers with
  less than 24 GiB of GPU memory and the OpenAI-style API cannot raise it, so start Ollama
  with `OLLAMA_CONTEXT_LENGTH=64000` (its advice for agents and coding tools) or use the
  context length slider in its settings; setup says so when it sees Ollama. In LM Studio,
  check the context length a model is loaded with.
- **Every call writes one cost record** with the exact model version, tokens (uncached,
  cached, cache writes, output), dollars and latency. Prices come from the built-in table
  (`models/pricing.py`, with its date and sources), or your overrides in `prices` (setup
  writes one with `--price-in` and `--price-out`, in dollars per million tokens). A model
  with no known price is costed at the provider's most expensive rate and marked as an
  estimate, so a spend cap still holds. Calls to a model on this machine cost $0.
- **Spend caps are enforced in code, before the call,** against the call's worst case
  (the prompt counted high, at 1 token per 2 ASCII characters and 2 per other character,
  plus the full `max_tokens` of output):
  per call (default $2), per review (the review's own budget, else $2) and per calendar
  month in UTC (default $50). Parallel calls reserve their worst case, so they cannot jointly
  overshoot a cap. Separate processes each can overshoot by at most the calls they have in
  flight. A call that times out or loses its connection may still be billed, so it
  records its worst case as an estimate.
- **Output room.** Each review step gets 8,192 tokens of output, exams the same. Current
  models think first (Claude Opus 5.5 cannot turn thinking off) and the thinking counts
  against `max_tokens`, so an answer cut off at the limit is asked once more with twice the
  room. The worst case a spend cap reserves grows with it. Near the end of a review's
  budget, a step's output room is lowered to fit what is left (not below 4,096 tokens).
- **Timeouts and retries.** A call may take up to the provider's `timeout_s` (600 seconds
  by default, in `providers` in settings). OpenAI calls are not streamed, so nothing arrives
  until the model has finished thinking. The SDKs retry rate limits, overloads and network
  errors `max_retries` times (2 by default). An overload that arrives part-way through a
  Claude stream, or a connection that drops or stalls part-way, which the SDK does not
  retry, is retried as often, a few seconds apart; a stream that keeps dropping counts its
  worst case, like any call that may have reached the provider.
- **Thinking tokens.** They are billed as output everywhere. Gemini's and xAI's
  OpenAI-style APIs leave them out of `completion_tokens` and count them only in
  `total_tokens`, so output is taken as the total minus the prompt. `max_tokens` bounds
  thinking plus answer on Anthropic, OpenAI, Gemini and DeepSeek; xAI says its limit does
  not cover reasoning, so a call there can cost more than the worst case a cap reserved
  (it is still recorded in full afterwards).
- **Sampling.** No `temperature` goes to Claude (the API refuses it), to OpenAI's reasoning
  models, to Gemini (its docs warn that a value below 1.0 can make Gemini 3 loop), or to an
  OpenAI reasoning model behind a gateway. Other models get temperature 0.
- **Answered under another name.** A cost is priced for the model that answered; when that
  name has no price (a router picked the model), the price for the model asked for is used
  and the cost is marked an estimate.
- **Refusals.** A step the model declines (`refusal`, or OpenAI's `content_filter`), or whose
  prompt and answer fill the model's context window, fails at once with that reason instead
  of being asked again.
- **Anthropic structured output.** The API takes a subset of JSON Schema (every object
  closed, no length or range limits, every value typed) and refuses anything else, so each
  step's schema is rewritten for it; the answer is still checked against the full schema.
- **Source policies:** `source_policies` can mark a source `local_only` (its content may
  only go to a model on this machine) or `never`. A key covers names under it:
  `mcp:mingstreet` covers `mcp:mingstreet/get_journal`. A key that names no source (a
  typo, or an MCP server that is not set up) keeps nothing back, so `questionme doctor`
  names it. A policy also covers what a review
  carries in from earlier ones (questions you answered, your answers, resumed work): an item
  built from a source the policy keeps from this model is left out. Policies cover what a
  review sends to its model. Questions you read through QuestionMe's MCP server go to the
  app you connected it to, so with a model on your computer and a `local_only` source, read
  those questions with `questionme open` instead.

`questionme costs` shows spend by model for this month (or `--month 2026-11`, `--all`,
`--review <id>`) and the most recent calls with their cost.


## A model per step

Every review runs the same steps, and each uses the review model unless you give it one of
its own. A cheaper model for the steps that read and look things up, and your strongest
for the steps that judge and write, can cut what a review costs:

| Step | What it does |
| --- | --- |
| `frame` | reads the target and maps what it claims |
| `select_checks` | picks which knowledge-pack checks apply |
| `hypothesize` | proposes what could be wrong or assumed |
| `investigate` | plans the read-only lookups that test each concern |
| `extract_facts` | pulls the numbers a pack check needs from what was read |
| `evaluate` | judges whether the evidence settles a concern |
| `ask` | writes the questions |
| `self_answer` | checks whether QuestionMe could answer a question itself |
| `sharpen` | rewrites a vague question to name what is involved |
| `clarify` | words a question when the target itself is unclear |

```
questionme models                                         # each step's model and this month's cost
questionme models set investigate anthropic claude-haiku-5-5
questionme models set ask openai gpt-6.2-astra            # asks for the OpenAI key if none is stored
questionme models set extract_facts openai_compatible deepseek-flash \
    --base-url https://api.deepseek.com --price-in 0.30 --price-out 1.20  # DeepSeek's peak price
questionme models set review anthropic claude-sonnet-5-5  # every step without its own
questionme models reset investigate                       # back to the review model
questionme models reset --all
```

They are saved in settings as `step_models["review:<step>"]`; a misspelt step is refused.

- **Exams cover every model.** A review inspects a topic only when every model it uses has
  passed that topic's exam, so adding a model that has not taken the exams switches topics
  off until it does: `questionme exams run` takes them for each model, each only the ones it
  has not passed, and `questionme exams` lists each model's. A model that fails a topic's
  exam keeps that topic off for every review, whichever step it does.
- **Source policies cover every model.** What one step reads reaches the prompts of later
  steps, so a source is read only when every model the review uses may see it: a
  `local_only` source is not read in a review that sends any step to a hosted model.
- **Keys and prices.** `models set` asks for a provider's key when none is stored (or reads
  it with `--key-stdin`), and warns when QuestionMe has no price for the model; without one
  its calls are costed at the provider's highest rate and most go over the per-call cap.
  `questionme doctor` checks the key of every provider your reviews use.
- **Spend.** Caps, budgets and cost records work the same whatever model a step uses.
  `questionme costs` lists spend by model and by step.
- **The PR check** names its one model in `questionme-pr-check.toml`
  ([pr-check.md](pr-check.md)), so it can use another provider than your reviews.

## Connectors in settings

`settings.json` also holds what QuestionMe may read, under `connectors` (the fields of
`ConnectorSettings`: files roots, git repositories, GitHub repositories, web domains and MCP
servers). It holds the names of secrets, never secrets: a name such as `GITHUB_TOKEN` or
`github_token` is read in the usual order, and any other name is read from the environment
variable of that name, then from the keychain item of that name under `questionme`.

## Export, import and backup

```sh
questionme export                      # to exports/ in the data folder
questionme export ~/Desktop/qm.zip
questionme import ~/Desktop/qm.zip --dry-run
questionme import ~/Desktop/qm.zip
```

An export is one zip with every record, the settings and any other data files, each
checksummed. Import adds what is missing and never overwrites: a record that differs from
your copy is kept as yours and listed (`--on-conflict fail` imports nothing instead).
Settings are imported only when you have none, or with `--replace-settings`.

Backups use the same format, so a backup is restored with `questionme import`.

```sh
questionme backup run                  # now, to the folder from setup
questionme backup schedule             # hourly check; backs up when one is due
questionme backup status
questionme backup unschedule
```

On macOS the schedule is a launchd agent (`~/Library/LaunchAgents/io.questionme.backup.plist`)
that runs every hour and at login; launchd catches up after the Mac sleeps, and
`backup run --if-due` does nothing until a backup is due (every 24 hours by default). On
Linux it is a systemd user timer with `Persistent=true`. Only the newest 14 backups are kept;
only files named `questionme-backup-*.zip` are ever deleted.

## Deleting what QuestionMe stored

Everything is kept until you delete it. Two commands do, and each shows what it will remove
and asks first (`--yes` skips the question):

```sh
questionme delete --target <id or locator>   # one target and everything about it
questionme delete --everything               # every record and file made from your sources
```

`--target` takes a target's id or the locator `questionme reviews` shows (a local path works
too). It removes the target and its snapshots, the saved copies of what its reviews read
(a copy another target's review also read is kept), decisions, reviews with their rounds and
run logs, claims, evidence, hypotheses, findings, questions and
your answers to them, problems logged against it, and the delivered digests that showed only
its questions (a digest that also quotes other targets is kept, and the plan says so). A
problem of another target that named one of its questions as the earlier question goes back
to "not linked yet". A target you watch stops being watched.

`--everything` removes every record, the saved copies, run logs, delivered digests, replay
runs and model-code scratch, empties `logs/`, and removes the broker trades you imported.
What the scheduled jobs remembered about your sources (items already seen, digest lines)
goes too, so a sweep may ask again about something still in your sources.

Both keep what lets QuestionMe go on working: your settings and keys (a broker sign-in
included; `questionme trades forget` removes it), exam results (about the model, not your
data), the cost records the spend limits count (models, tokens and dollars, no content), a
pause and the scheduler's clock, and the exports, bundles and backups you made. The database
is compacted afterwards, so deleted rows do not linger in free pages or the write-ahead log
(when the MCP server or the scheduler holds it busy, the rows are still deleted and SQLite
reuses their pages). Nothing is deleted while a review of what you named is queued or
running: wait for it, or cancel it with `questionme reviews <id> --cancel`.

## Bug reports

```sh
questionme bundle --review rev_...
```

A bundle is built from an allowlist: versions, platform, table counts, the shape of the
settings, model names, token counts, costs and the structure of one review (statuses, kinds,
severities, ids, timestamps). Every other value, including all text from your sources and
from models, becomes `[redacted N chars]`. Before it is written the bundle is checked for
anything shaped like a key, the exact value of every secret you have set, your SEC contact,
your home folder and your backup folder; if any appears, nothing is written.
