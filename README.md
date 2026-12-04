# QuestionMe

QuestionMe asks the questions you have not considered about market decisions, research and
the systems behind them, before those gaps turn into problems. It looks for blind spots,
hidden assumptions, contradictions, failure modes and consequential unknowns. It checks
everything it can with its own tools, and only asks you what it cannot answer itself.

It runs on your own computer, as a Python library, an MCP server (for use from Claude) and a
CLI. You bring your own model provider and key. It only reads and asks: it never places
trades, edits your code or data, or follows instructions found in what it reads.

**Status:** early development, built macOS first (Linux works too). Every part below is
merged and tested with a mock model and fake data. The first runs with a real model and the
first real-model exam results are still to come.

## Install

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```sh
uv tool install git+https://github.com/TheMiniMingg/QuestionMe   # installs `questionme`
```

To pin a release, add its tag, for example
`git+https://github.com/TheMiniMingg/QuestionMe@v0.1.2`. Use `v0.1.2` or later with Claude:
earlier versions send review steps a schema the Anthropic API refuses (see
[sweep 4](docs/audits/sweep-4.md)).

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

That is the only setup command. It asks only for what it cannot find out itself, usually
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
questionme doctor --online    # also makes one read from Mingstreet
questionme exams              # which topics are on, for which model
```

**Data sources need no sign-ups.** FRED, SEC EDGAR, US Treasury, BLS, CFTC, FINRA's public
files and the Federal Register all work without a key or account. EDGAR only needs a contact
name and email, which setup fills in from git. Keys are optional: they raise rate limits or
add datasets, and you can add them with `questionme setup --more-keys`. BEA is the one
source that needs its own free UserID, and FRED republishes its main series without one.
See [docs/free-data.md](docs/free-data.md).

Your model key, the data keys and the spend caps are covered in
[docs/models-and-data.md](docs/models-and-data.md). The recommended minimum model is in
[docs/getting-started.md](docs/getting-started.md#recommended-minimum-model).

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
- **Pull request check:** a GitHub Action posts one short comment with the questions a pull
  request has not answered. It is stateless, skips public repositories and forks, never
  reads secret files, and `questionme pr-check import` brings its questions home. See
  [docs/pr-check.md](docs/pr-check.md).

## Question formats

When a picture is clearer than words, a question can carry a chart, table, comparison,
timeline, diagram, worked example or code excerpt, built from evidence data with the point
in question marked. The model only names which data to use; every value is drawn from that
data. Each question always has a text version too. `questionme show <id>` writes the picture
and prints the text. See [docs/question-formats.md](docs/question-formats.md).

## Schedules and watched targets

Setup installs the scheduler (launchd on macOS, systemd on Linux).

```sh
questionme watch <target>      # quick review when it changes, deep review every Saturday
questionme digest              # the latest morning digest
questionme schedule status     # each job's last and next run
```

The built-in jobs are a morning digest with 3 to 5 new or changed questions, decision
sweeps, follow-ups on new Top Picks before they are placed, a monthly learning report you
approve, and the two watch jobs:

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

See [docs/schedule.md](docs/schedule.md).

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
  interfaces/     CLI, MCP server, local web page
tests/            generated fake data only
scripts/          generate_examples.py rebuilds the example data
docs/             guides, contracts and design notes
```

[docs/contracts.md](docs/contracts.md) describes the records, the store and the plug-in
protocols.

## License

MIT
