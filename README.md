# QuestionMe

QuestionMe asks the questions you have not considered about your market decisions, research
and the systems behind them, before those gaps turn into problems.

## Install

On macOS or Linux, paste this into a terminal:

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
```

It installs everything and then walks you through setup. All you need ready is a key for one
of the [supported model providers](#supported-model-providers), or a model running on your
own computer. Run the same line again to update. Windows (through WSL) and other ways to
install are under [More install options](#more-install-options).

## What it does

- **Asks before you hit the problem.** It looks for blind spots, hidden assumptions,
  contradictions, failure modes and unknowns that matter, in trades, theses, backtests,
  journals and code.
- **Checks first, asks second.** It checks everything it can with its own tools and tested
  calculations, and only asks you what it cannot answer itself. Its numbers come from
  tested code or cited sources, never from the model.
- **Any model you like.** Claude, OpenAI, or any OpenAI-compatible service (DeepSeek, Gemini,
  OpenRouter, a local model in Ollama, and more), with your own key.
- **Private and read-only.** It runs on your own computer, keeps keys in your keychain and
  your data outside every git repository. It never places trades, edits your code or data,
  or follows instructions found in what it reads.
- **Your real trades, if you allow it.** Off until you turn it on: it reads your broker's
  trades (Webull, Interactive Brokers, Schwab, Fidelity, Robinhood, E*TRADE, tastytrade,
  Alpaca, OFX/QFX exports, or any CSV) read-only, and asks about trades that differ from
  your plans, signals or journal. See [Your trades against your plans](#your-trades-against-your-plans).
- **Use it where you work.** From Claude (it adds itself to Claude Code and the desktop app),
  the command line, a local web page, a pull request check, or as a Python library. The free
  data sources need no sign-ups. Open source (MIT).

## Quick start

Try it on a made-up backtest with problems planted in it:

```sh
questionme examples copy backtest-repo ~/qm-examples/backtest-repo
# run the review command that `copy` prints, then:
questionme questions          # what it asks, most severe first
questionme respond 1 up       # answer with one tap: up, down, good or dismiss
questionme examples answers backtest-repo    # what was planted, to compare
```

A review asks only about topics whose exam your model has passed. Setup starts the exams in
the background; `questionme exams` shows where they stand, and a review names the topics it
skipped for that reason. Let them finish before your first review.

For your own work, ask Claude to review it with QuestionMe, or run
`questionme review <folder | owner/repo | URL>`. The first time, it tells you the one
setting that lets it read that folder or site. To have it keep looking on its own,
`questionme watch <folder | owner/repo | URL>` (as many as you like): a quick review when
it changes and a deep one every Saturday. Pointed at nothing and without Mingstreet, it
reviews only what you ask; `questionme doctor` says what it watches.

**Status:** early development, built macOS first (Linux works too). Every part is merged and
tested with a mock model and fake data. The first runs with a real model and the first
real-model exam results are still to come.

## Example questions

These come from the three example projects that ship with QuestionMe: made-up companies and
fake data, with problems planted on purpose (see
[Try it on an example](#try-it-on-an-example)). Each problem below is really in those files,
and every number is computed from them (a test checks each one). The wording is a sample,
since the review model writes each question.

> **1. backtest.py scores each stock on a quarter's EPS growth from the day the quarter
> ends, but every one of those quarters was filed 26 to 48 days later. Did you mean to
> trade on results you could not have seen yet, and if not, should the backtest wait for
> the filing date before this goes live?**
>
> _critical · logic flaw · timing_ · `backtest-repo`
>
> **Why it matters:** the look-ahead is a large part of the edge. Joined on the filing date, the
> Sharpe ratio falls from 2.10 to 1.38 and the annual return from 43.0% to 24.4%. The lower
> numbers are what could really have been traded.
>
> **What would settle it:** join fundamentals on `filed_at`, rerun, and decide whether the
> strategy still clears your bar.
>
> **Computed by tested code:** quarters used before they were filed = 192 of 192; Sharpe as
> written = 2.10; Sharpe on filing dates = 1.38

> **2. When a quarter's EPS growth is blank, `load_fundamentals` turns it into 0, so a
> stock with unknown growth is ranked as if growth were flat. Should a missing value drop
> the stock for that month, or stop the run?**
>
> _critical · data integrity · edge case_ · `backtest-repo`
>
> **Why it matters:** a zero looks like a real reading. A stock whose real growth was
> negative moves up the ranking, one whose growth was strong can fall out of it, and nothing
> in the results shows that it happened.
>
> **What would settle it:** keep missing values distinct from zero, with a stated rule for
> what each one does to the score.
>
> **Computed by tested code:** blank EPS growth values = 3 of 192 quarters

> **3. The thesis says gross margin expanded every quarter for two years, but its own
> `financials.csv` shows it fell from 45.2% to 43.3% in 2025Q2. Is the position being sized
> on the claim as written, and does "pricing power is real" still hold if margins can drop
> like that in one quarter?**
>
> _high · logic flaw · assumption_ · `thesis`
>
> **Why it matters:** the valuation case (earnings double by 2027, so 30x is cheap) rests on
> margins that keep expanding. If they can fall, the stock is expensive on the thesis's own
> terms.
>
> **What would settle it:** correct the claim to match the data, and rerun the earnings case
> with margins that can fall as well as rise.
>
> **Computed by tested code:** quarters where gross margin fell = 1 of 8

> **4. The hedge counts on ZZQS returning three times the sector's fall over a whole year,
> but it resets daily. Over the first half of the data the sector fell 23.5%, a true 3x
> would have gained 70.5%, and ZZQS gained 55.7%. Is the hedge sized on the 3x promise, and
> should it use a shorter hold or a different instrument?**
>
> _high · assumption · risk_ · `thesis`
>
> **Why it matters:** the gap grows with volatility, so the hedge covers less of a ZZQM
> loss than the thesis counts on, and in a choppy year it can lose money even when the
> sector ends slightly lower.
>
> **What would settle it:** a hedge plan stated in the fund's own day-by-day terms, or holds
> short enough that the gap stays small.
>
> **Computed by tested code:** sector return = -23.5%; 3x target = +70.5%; ZZQS = +55.7%;
> shortfall against target = -14.8 points; sector volatility over that half = 34.6% a year

> **5. The plan builds ZZQM to 12% of the account with no stop, and adds if it falls. What
> is the most this one position may lose as a share of the account, and at what price does
> adding stop?**
>
> _high · risk · edge case_ · `thesis`
>
> **Why it matters:** with no loss limit, every add raises the stake exactly when the thesis
> may be breaking, so one company's bad quarter can take a large part of the account.
>
> **What would settle it:** a maximum loss for the position, enforced before each add.

> **6. You overrode your entry rule on about half of the trades after a loss but on one in
> twenty after a win, and 13 of the 15 overrides lost money. Were those overrides based on
> new information about the trade, or on the last result, and should an override after a
> loss need a written reason or a waiting period?**
>
> _high · process · logic flaw_ · `trade-journal`
>
> **Why it matters:** the rule said skip on every one of those trades, so following it would
> have saved $3,148.50. Sizing up now would scale that cost as well.
>
> **What would settle it:** a written reason for each override and a cooling-off rule after
> losses, then the override rate re-measured on new trades.
>
> **Computed by tested code:** override rate after losses = 51.9%; after wins = 5.0%;
> overrides that lost = 13 of 15; value added by overrides = -$3,148.50 (only 15 overrides,
> so treat it as rough)

When QuestionMe settles a problem itself, such as the margin claim contradicting
`financials.csv`, it records a finding and never asks whether it is true. It asks only the
judgement the problem leaves to you, as in question 3. `questionme examples answers <name>`
lists every problem planted in an example.

## More install options

The one-line install installs [uv](https://docs.astral.sh/uv/) if you don't have it, and uv
fetches Python 3.12 if you don't have that either. It needs no `sudo` and no git, and it
runs `questionme setup` at the end (see [Set up](#set-up)).

**Windows:** install WSL first (run `wsl --install` in PowerShell, restart, open Ubuntu),
then paste the same line into the Ubuntu window.

**Other ways:** if you already use uv, pipx or pip, any of these works, followed by
`questionme setup`:

```sh
uv tool install --python 3.12 git+https://github.com/TheMiniMingg/QuestionMe@v0.1.2
pipx install --python python3.12 git+https://github.com/TheMiniMingg/QuestionMe@v0.1.2
```

Use `v0.1.2` or later with Claude: earlier versions send review steps a schema the
Anthropic API refuses (see [sweep 4](docs/audits/sweep-4.md)).
[docs/install.md](docs/install.md) has the details: installer options, reading the script
before running it, pip, WSL notes, updating, uninstalling and troubleshooting. To remove
it, `questionme uninstall` takes out the scheduler and the Claude entries and keeps your
data, then `uv tool uninstall questionme` removes the command.

For development, clone it instead:

```sh
git clone https://github.com/TheMiniMingg/QuestionMe && cd QuestionMe
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run pyright
```

## Set up

```sh
questionme setup
```

The one-line install runs this for you. It is the only setup command. It asks only for what it cannot find out itself, usually
just your model key, and then:

- stores the key in the system keychain (never a file), with spend caps;
- connects Mingstreet if you use it, reading its address from Claude Code and signing you in
  once in the browser (the token stays in the keychain);
- adds QuestionMe to Claude Code and the Claude desktop app;
- installs the background scheduler;
- offers to take the exams in the background, which decide the topics your model may ask
  about;
- ends with a health check.

Run it again any time: each step notices what is already done. Skip a step with
`--no-mingstreet`, `--no-claude`, `--no-schedule` or `--no-exams`, or point it at Mingstreet
with `--mingstreet-url`.

```sh
questionme doctor             # checks everything and names one fix per problem
questionme doctor --online    # also checks for a newer release and reads Mingstreet once
questionme exams              # which topics are on, for which model
questionme thresholds list    # the numbers checks fire on; `thresholds set` changes one
questionme models             # which model each review step uses, and what each cost
```

Every number a check fires on, most of them judgement calls, is listed with
its reasoning in [docs/thresholds.md](docs/thresholds.md), and you can set your own.

**Data sources need no sign-ups.** FRED, SEC EDGAR, US Treasury, BLS, CFTC, FINRA's public
files and the Federal Register all work without a key or account. EDGAR only needs a contact
name and email, which setup fills in from git. Keys are optional: they raise rate limits or
add datasets, and you can add them with `questionme setup --more-keys`. BEA is the one
source that needs its own free UserID, and FRED republishes its main series without one.
See [docs/free-data.md](docs/free-data.md).

Your model key, the data keys and the spend caps are covered in
[docs/models-and-data.md](docs/models-and-data.md). The recommended minimum model is in
[docs/getting-started.md](docs/getting-started.md#recommended-minimum-model).

## Supported model providers

QuestionMe is not tied to Claude. Bring a key for any of these:

| Provider | `--provider` | Server URL (`--base-url`) |
| --- | --- | --- |
| Anthropic (Claude) | `anthropic` | not needed |
| OpenAI (the ChatGPT API) | `openai` | not needed |
| DeepSeek | `openai_compatible` | `https://api.deepseek.com` |
| Google Gemini | `openai_compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` |
| OpenRouter (hundreds of models) | `openai_compatible` | `https://openrouter.ai/api/v1` |
| Groq | `openai_compatible` | `https://api.groq.com/openai/v1` |
| Mistral | `openai_compatible` | `https://api.mistral.ai/v1` |
| xAI (Grok) | `openai_compatible` | `https://api.x.ai/v1` |
| Together AI | `openai_compatible` | `https://api.together.xyz/v1` |
| Ollama, on your computer | `openai_compatible` | `http://localhost:11434/v1` |
| LM Studio, on your computer | `openai_compatible` | `http://localhost:1234/v1` |
| vLLM or llama.cpp server | `openai_compatible` | your server's `/v1` address |

`openai_compatible` works with any service that offers an OpenAI-style Chat Completions API,
so other services like these work the same way. Services without one, such as Amazon
Bedrock, are not supported yet.

```sh
questionme setup --provider anthropic                     # asks for your key
questionme setup --provider openai --model gpt-6.2-sol
questionme setup --provider openai_compatible --base-url https://api.deepseek.com \
  --model deepseek-v4-pro --price-in 0.5 --price-out 2     # example prices: use theirs
questionme setup --provider openai_compatible --base-url http://localhost:11434/v1 \
  --model llama3.3                                          # local: no key, costs $0
```

Things worth knowing:

- **Set the price for hosted OpenAI-compatible models.** QuestionMe has a price list for
  Anthropic and OpenAI models only. For any other paid model, pass your provider's price
  per million tokens with `--price-in` and `--price-out` (setup asks for it when run
  interactively). Without a price, QuestionMe assumes a very high rate so your spend caps
  still hold, and most review steps go over the $2 per-call cap. Local models cost $0.
- **Keys stay in your keychain.** Setup asks for the key, or reads one piped in with
  `--key-stdin`. A key in `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` is used as it is. The
  `openai_compatible` key can also come from `QUESTIONME_OPENAI_COMPATIBLE_API_KEY`, and it
  is never taken from `OPENAI_API_KEY`, so your OpenAI key is never sent to another server.
- **Structured answers.** QuestionMe asks every model to answer in a set JSON format. When a
  service refuses that request (DeepSeek's API does), QuestionMe switches to that service's
  JSON mode and puts the format in the prompt instead.
- **Each model takes the exams.** A model may ask questions only in the topics whose exam it
  has passed (`questionme exams run`), so a weaker or smaller model asks about fewer topics
  rather than asking wrong questions. All its full runs of an exam are scored together,
  and when an update changes a topic's exam only that topic is taken again. Exams count
  toward your monthly spend cap, and `exams run` shows the month's spend before it starts
  and each exam's cost.
- **Local models need a big enough context.** Ollama gives models only 4k tokens of
  context on computers with less than 24 GiB of GPU memory, too little for a review; start
  it with `OLLAMA_CONTEXT_LENGTH=64000` (see [docs/models-and-data.md](docs/models-and-data.md)).
- **A model per step, if you want.** Every review step uses your model unless you give it
  another: `questionme models set investigate anthropic claude-haiku-5-5` sends the
  lookups to a cheaper model, and `questionme models` shows which step uses what and what
  each cost this month. A review inspects a topic only when every model it uses has passed
  that topic's exam, so a model you add takes the exams too (`questionme exams run`). The PR
  check names its own model. Only one OpenAI-compatible server can be set up at a time
  ([docs/models-and-data.md](docs/models-and-data.md#a-model-per-step)).
- **Check the name the server answers with.** Setup's test call shows the exact model that
  answered. If a service answers under another name than the one you set (a router such as
  OpenRouter can), setup says so: run it again with that name, or exam passes will not
  count for your reviews.
- **Tested so far against simulated servers.** Like the rest of QuestionMe (see Status),
  these providers are tested against simulated servers. First runs against real
  services are still to come.

## Try it on an example

Three example projects with fake data and planted problems ship with QuestionMe: a trade
journal, a backtest repo and an investment thesis.

```sh
questionme examples                                       # list them
questionme examples copy backtest-repo ~/qm-examples/backtest-repo
questionme review ~/qm-examples/backtest-repo ...         # the command `copy` prints
questionme examples answers backtest-repo                 # what was planted
```

[docs/getting-started.md](docs/getting-started.md) walks through it step by step.

## How a review works

A review is an iterative, evidence-driven loop, not a pipeline:

1. **Frame:** read the target with read-only tools, snapshot it and map it into claims.
2. **Hypothesize:** propose blind spots, assumptions, contradictions and failure modes, from
   the topic packs' checks and from the model's own reasoning.
3. **Investigate:** check the most consequential ones first, with connectors and tested
   calculations. Every number comes from code, not the model.
4. **Revise:** a hypothesis is settled only by evidence a tool produced. Settled ones become
   findings. Whether a finding is true is never asked, but when a topic pack's check finds a
   problem, the judgement it leaves you (intended or not, acceptable or not) is asked, with
   the finding shown as evidence.
5. **Ask:** only what stays unresolved and matters, plus those judgements. A question its own tools could answer
   goes back to investigation instead of to you. Quick reviews ask 3 to 5 questions.

Questions come labelled and categorized (logic flaw, edge case, assumption, data quality,
missing context, alternative) and sorted by severity. You answer with one tap:

```sh
questionme questions                        # numbered, most severe first
questionme respond 2 up                     # addressed, no action needed
questionme respond 2 down                   # addressed, needs work
questionme respond 2 good                   # good question (!)
questionme respond 2 dismiss --reason "…"   # bad question
questionme respond --accept all             # accept Claude's pending proposals
```

A question can be named by its number in the list or by any unique part of its id.

Your responses tune what it asks next time. Details: [docs/review.md](docs/review.md) and
[docs/memory.md](docs/memory.md).

## Where you use it

- **From Claude (main interface):** setup adds QuestionMe to Claude Code and the desktop
  app, so you can just ask Claude to review something. Where the app supports forms, a
  response shows a confirm form, and your click counts as your own response. Otherwise
  Claude's response stays a proposal until you accept it.
- **CLI:** `questionme review <path | owner/repo | URL>`, `questionme reviews`,
  `questionme questions`. Run `questionme --help` for every command.
- **Local web page:** `questionme open` opens a page on your own computer for reading
  questions and responding to them. It reuses a page that is already running, or starts one
  that stops after 30 minutes unused. On macOS, clicking a notification about new questions
  opens it too. It listens on 127.0.0.1 only and needs the link's session token. See
  [docs/web.md](docs/web.md).
- **In English or Simplified Chinese (简体中文):** one click on the page's header, or
  `questionme settings set language zh-CN`, switches the page, digest, notifications, the
  command line and new questions. The page also has fonts, text size, line spacing, dark
  mode and width. See [docs/display-and-language.md](docs/display-and-language.md).
- **Pull request check:** a GitHub Action posts one short comment with the questions a pull
  request has not answered. It is stateless, skips public repositories and forks, never
  reads secret files, and `questionme pr-check import` brings its questions home. See
  [docs/pr-check.md](docs/pr-check.md).

## Question formats

When a picture is clearer than words, a question can carry a chart, table, comparison,
timeline, diagram, worked example or code excerpt, built from evidence data with the point
in question marked. The model only names which data to use; every value is drawn from that
data. Each question always has a text version too. `questionme show <number or id>` writes the picture
and prints the text. See [docs/question-formats.md](docs/question-formats.md).

## Schedules and watched targets

Setup installs the scheduler (launchd on macOS, systemd on Linux).

```sh
questionme watch <target>      # quick review when it changes, deep review every Saturday
questionme digest              # the latest morning digest
questionme schedule status     # each job's last and next run
questionme pause --days 7      # no scheduled job or review until then, or `questionme resume`
questionme caps                # every spend limit, and this month's spend
```

The built-in jobs are a morning digest with 3 to 5 new or changed questions, decision
sweeps, follow-ups on new Top Picks before they are placed, a monthly learning report you
approve, a trade check (skipped until you turn trade reading on), and the two watch jobs:

- **Change triggers** look at watched targets every 15 minutes. When a change has settled,
  they queue a quick review aimed at the changed files, at most once every few hours per
  target.
- **The weekly deep review** runs on Saturday morning and sends one report.

A target is reviewed on change only after its first review, because changes are measured
from that review's snapshot.

It stays quiet by default:
- a fresh install doesn't backfill past runs;
- a repeated failure is reported once a day;
- jobs whose source isn't connected are skipped;
- a digest with nothing new is saved without a pop-up.

See [docs/schedule.md](docs/schedule.md). What it costs to run, every way to spend less,
and how to turn it off or remove it are in [docs/costs.md](docs/costs.md).

## Your trades against your plans

Off until you turn it on. Point QuestionMe at your broker's trade exports (or a read-only
Webull, Alpaca or Interactive Brokers connection) and at your plans, and it asks about each
trade that differs from its plan: a different strike or expiry, a larger size, a price
outside the planned range, an entry after the plan's deadline or against your own signal,
a trade with no plan or no journal note, an exit that missed its plan.

```sh
questionme trades enable mybroker --path ~/Downloads/exports   # shows what it reads, asks first
questionme trades plans add myplans --path ~/trading/plans.toml
questionme trades check
questionme trades disable          # off again; `questionme trades forget` deletes what it read
```

It never places, changes or cancels an order. Trades stay in your data folder. See
[docs/brokers.md](docs/brokers.md).

## Topic packs

Packs hold cited knowledge, checks and an exam for one topic. QuestionMe only asks in topics
whose exam your model has passed. 31 packs ship today, in three waves:

- **Wave 1, the foundations:** core reasoning; probability and statistics; math and
  numerical methods; data integrity; backtesting; derivatives; market structure and
  execution.
- **Wave 2, markets and systems:** portfolio risk; your own process; earnings and events;
  options flow; fixed income; macro; policy and regulation; market regimes; game theory and
  behavioral finance; modeling and model risk; system design; software and security; AI and
  LLM engineering; data engineering; machine learning.
- **Wave 3, stocks and operations:** fundamentals and accounting; valuation; flows and
  sentiment; sector dynamics; international and currency; broker, account and tax; other
  markets; infrastructure and cost; UI and quality of life.

Private packs (for example, knowledge about your own systems) live in your own private repo
and load beside these. See [docs/packs.md](docs/packs.md) and [docs/exams.md](docs/exams.md).

## Replay: would it have asked in time?

Replay reviews a past moment with only the data that existed then (reads are answered as of
that moment and later data is refused), then scores the questions against what actually
happened: was the problem named, and how long before it surfaced? See
[docs/replay.md](docs/replay.md).

## Where your data lives

Your questions, answers, snapshots and logs live in a data folder outside every git
repository: `~/Library/Application Support/questionme` on macOS and
`~/.local/share/questionme` on Linux. Set `QUESTIONME_DATA_DIR` to move it. QuestionMe
refuses any data folder inside a git working tree, so private data never sits where git can
see it. `questionme export`, `import` and `backup` move it around, and `questionme bundle`
packages a redacted bug report.

## Layout

```
src/questionme/
  schemas/        Pydantic records: Target, Snapshot, Decision, Claim, Hypothesis, Evidence,
                  Finding, Question, Response, Review, ReviewIteration, ExamResult, CostRecord
  store/          SQLite store (WAL mode) and migrations
  config/         settings and the data folder location
  review/         the iterative review loop
  models/         model providers, costs and spend caps
  connectors/     read-only sources, including the free data sources
  sandbox/ calc/  isolated calculations and tested math
  packs/ exams/   per-topic knowledge, checks and exams
  present/        question formats (charts, tables, diagrams...)
  prcheck/        the pull request check
  examples/       example projects with fake data (answer keys outside project/)
  schedule/       scheduler, digest, watched targets, notifications, learning report
  brokers/        your broker trades (opt-in, read-only) compared with your plans
  interfaces/     CLI, MCP server, local web page
tests/            generated fake data only
scripts/          generate_examples.py rebuilds the example data
docs/             guides, contracts and design notes
```

[docs/contracts.md](docs/contracts.md) describes the records, the store and the plug-in
protocols.

## License

MIT
