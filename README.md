# QuestionMe

QuestionMe asks the questions you have not considered about your market decisions, research
and the systems behind them, before those gaps turn into problems.

**简体中文：** 中文说明在英文之后，见 [简体中文](#简体中文)。

## Install

There are two ways to install, and both give you the same QuestionMe. All you need ready is
a key for one of the [supported model providers](#supported-model-providers), or a model
running on your own computer.

**Mac app, no terminal (macOS 13 or later).** Download
[QuestionMe.dmg](https://github.com/TheMiniMingg/QuestionMe/releases/latest/download/QuestionMe.dmg),
drag QuestionMe into Applications and open it. The app installs QuestionMe, walks you
through setup in a window, shows your questions and whether QuestionMe is running, lets you
point it at a folder, repository or web page, and keeps every setting on one page (see
[The Mac app](#the-mac-app)). The app is not signed by
Apple yet, so the first time macOS stops it: open System Settings, Privacy & Security,
click **Open Anyway** next to QuestionMe, and enter your password. See
[docs/mac-app.md](docs/mac-app.md) for each step, settings, updating and uninstalling.

**Terminal, on macOS or Linux.** Paste this into a terminal:

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
```

It installs everything and then walks you through setup. Run the same line again to update.
Windows (through WSL) and other ways to install are under
[More install options](#more-install-options).

## What it does

QuestionMe in 30 seconds (sound on; the reviews shown are of its bundled example projects):

https://github.com/user-attachments/assets/c4d1d458-2080-422b-9cd6-e377e1406cbc

- **Asks before you hit the problem.** It looks for blind spots, hidden assumptions,
  contradictions, failure modes and unknowns that matter, in trades, theses, backtests,
  journals and code.
- **Checks first, asks second.** It checks everything it can with its own tools and tested
  calculations, and only asks you what it cannot answer itself. Its numbers come from
  code or cited sources, never from the model: tested calculations first, and when none
  fits, a short calculation it writes and runs in a sandbox, labelled "computed ad hoc".
- **Says what it could not read.** Before any model is asked, a free check tries every source
  the review needs. A sign-in that expired, a wrong key, a server that is down or data that
  stopped updating becomes the first question ("I couldn't read X, so Y went unchecked"),
  with the fix, so a gap never hides behind a review that looks complete.
- **Points at the exact place.** Every question says where to look: the file and line, the
  page or the data series it is about. On the local web page each place opens with the
  lines around it, as the review read them, and a link that opens your editor at the line.
- **Any model you like.** Claude, OpenAI, or any OpenAI-compatible service (DeepSeek, Gemini,
  OpenRouter, a local model in Ollama, and more), with your own key.
- **Private and read-only.** It runs on your own computer, keeps keys in your keychain and
  your data outside every git repository. It never places trades, edits your code or data,
  or follows instructions found in what it reads.
- **Your real trades, if you allow it.** Off until you turn it on: it reads your broker's
  trades (Webull, Interactive Brokers, Schwab, Fidelity, Robinhood, E*TRADE, tastytrade,
  Alpaca, OFX/QFX exports, or any CSV) read-only, live or paper, and asks about trades
  that differ from your plans, signals or journal. See [Your trades against your plans](#your-trades-against-your-plans).
- **Spending you control.** Every model call is costed and checked against your caps (per
  call, per review and per month) before it is made. `questionme caps` shows them all with
  this month's spend, and `questionme pause` stops scheduled work. See
  [docs/costs.md](docs/costs.md).
- **Use it where you work.** From Claude (it adds itself to Claude Code and the desktop app),
  the command line, a local web page, a pull request check, or as a Python library, in
  English or Simplified Chinese (简体中文). The free data sources need no sign-ups. Open
  source (MIT).

## Quick start

Try it on a made-up backtest with problems planted in it:

```sh
questionme examples copy backtest-repo ~/qm-examples/backtest-repo
# run the review command that `copy` prints, then:
questionme questions          # what it asks, most severe first
questionme respond 1 up       # answer with one tap: up, down, good or dismiss
questionme examples answers backtest-repo    # what was planted, to compare
```

A review asks only about topics whose exam your model has passed. **On Claude Opus 5.5,
Sonnet 5.5 or Haiku 5.5 through Anthropic's API, you take no exams:** the maintainer took
them once, and the signed results ship with QuestionMe and count as yours (every question and
answer is in [docs/exam-results/](docs/exam-results/)). Sonnet 5.5 missed one topic, sector
and industry, so setup offers that one exam (10 questions, about $0.30); without it, only
that topic stays off.

On any other model, take the exams once. **Why:** each topic's exam checks, against answers
worked out by tested code, that your model gets that topic's math and logic right (pricing an
option, a backtest's returns, a valuation). Reviews question your work only in topics it
passed, so a model that would get a topic wrong stays quiet there instead of asking you
wrong questions. With no exam passed, a review can only ask about context it is missing.
Setup offers to take them in the background and says what they will cost first (a one-time
cost: about $25 on a model priced like Claude Opus 5.5, most of it the model's thinking); the
answer is no unless you say yes, and a pass never expires. `questionme exams` shows where
they stand, and a review names the topics it skipped for that reason.

For your own work, ask Claude to review it with QuestionMe, or run
`questionme review <folder | owner/repo | URL>`. The first time, it tells you to let it
read that folder or site with `questionme allow <folder | owner/repo | URL>` (in the Mac app,
choosing it is your permission). Before each review it shows what it will
read, which topics it may question and the estimated cost, and asks (`--yes` skips that).
To have it keep looking on its own,
`questionme watch <folder | owner/repo | URL>` (as many as you like): a quick review when
it changes and a deep one every Saturday. Pointed at nothing, it reviews only what you
ask; `questionme doctor` says what it watches. Not sure what to point it at?
`questionme scan` lists everything it can see (your folders and the projects in them,
repositories, websites, connected tools), each with about what a review of it costs, and
watches the ones you pick. Scanning is free: it makes no model call.

**Status:** early development, built macOS first (Linux works too). Every part is merged and
tested with a mock model and fake data. Signed exam results for Claude Opus 5.5, Sonnet 5.5
and Haiku 5.5 ship with it ([docs/exam-results/](docs/exam-results/)), and the first
reviews with a real model have run.

## The Mac app

The same QuestionMe in one window, for anyone who would rather not use a terminal:

- **A light that says whether it runs.** Green while QuestionMe works on its own (with its
  next check), yellow while it starts or is paused, red when it is off, stopped, at its
  monthly limit or something failed, with one button to fix it. Under it: what it runs on
  (this Mac, and which model).
- **Your questions, with the one you picked beside them.** Sorted most serious first (or
  newest first, by what each is about, by topic), each with its chart, evidence and the
  exact lines it is about. A source that could not be read comes first. **Export** on each
  question (and **Export all** above the list) saves it as Markdown, PDF or JSON to hand to
  Claude. Back and forward arrows in the title bar (⌘[ and ⌘]) take you back to where you
  were.
- **Point it at your work.** **Review something…** takes a folder on your Mac, a GitHub
  repository or a web page, reviews it now, and keeps watching it if you like. Each one shows
  its open questions and last review (and why, if it failed), with Review now. **Review now
  shows** picks Quick (up to 5 questions), Standard (8) or Deep (30). **Scan…** beside it
  lists everything QuestionMe can see, each with about what a review of it costs, so you
  tick what to watch instead of adding things one at a time (scanning makes no model call).
- **Every setting on one page.** Model (a list of models with their prices), spending and
  what it went to, background work, notifications with a test button, the morning digest,
  each scheduled job, display, what QuestionMe may read, thresholds, backups, trade reading
  (a Webull source with its key and secret, **Sign in to Webull** and live or paper trading
  keys) and the rest, with an index at the top.
- **Help, in English and 简体中文.** Under Settings in the sidebar (⌘4): a manual of the
  whole workflow, what each part and command does, setting up (Webull's live and paper keys
  too), costs, how to get the most from QuestionMe, and what to do when something goes
  wrong, with contents and a search. The local web page has the same manual at `/help`.

<img src="docs/images/mac-app/window-questions.png" alt="The QuestionMe window: open questions sorted most serious first, with a source that could not be read at the top; the picked question has Export links and a chart computed ad hoc of what a position and its hedge would have done to the account" width="760">

<img src="docs/images/mac-app/window-watching.png" alt="Watching: the green light, Review something and Scan, Review now shows Quick, Standard or Deep, and each folder, repository or page with its last review" width="760">

<img src="docs/images/mac-app/scan-sheet.png" alt="Scan: folders and GitHub repositories, each new, reviewed before or watched with about what a review costs, two ticked, and what they cost a month" width="560">

<img src="docs/images/mac-app/window-settings.png" alt="Settings: every setting on one page, with an index at the top" width="760">

<img src="docs/images/mac-app/window-help.png" alt="Help: the manual in English and 简体中文, with Contents and a search, under Settings in the sidebar" width="760">

Download, the first run and every screen: [docs/mac-app.md](docs/mac-app.md).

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

> **5. The plan builds ZZQM to 12% of the account with no stop, and adds if it falls. In
> the thesis's own price data ZZQM fell 56.5% from its 2025 high. What is the most this one
> position may lose as a share of the account, and at what price does adding stop?**
>
> _high · risk · edge case_ · `thesis`
>
> **Why it matters:** with no loss limit, every add raises the stake exactly when the thesis
> may be breaking, so one company's bad year can take a large part of the account. The hedge
> covers only part of the fall.
>
> **What would settle it:** a maximum loss for the position, enforced before each add.
>
> **Computed by tested code:** ZZQM's worst fall from a peak = -56.5%
>
> **Computed ad hoc** (code the review wrote and ran in the sandbox, since no tested
> calculation fits): 12% position, as a share of the account = -6.8%; 4% ZZQS hedge = +4.1%;
> share of the loss the hedge covered = 60%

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

In the Mac app and on the local web page, question 5 looks like the first picture under
[The Mac app](#the-mac-app): its chart of the position and the hedge through 2025 is drawn
from those ad hoc numbers and says so.

**When a source can't be read, that comes first.** Before any model is asked, the source
check tries every read a review needs, and a read that fails becomes a question of its own,
written by code (no model, no cost) and listed above the rest. This sample is a read of
FRED that timed out while the backtest was reviewed:

> **I couldn't read FRED (it did not answer in time), so what this review tried to read
> from it (fred:DTB3) went unchecked. Is it working again, or does it need fixing?**
>
> _source could not be read · medium · data integrity_ · `backtest-repo`
>
> **Why it matters:** The rest of this review's questions rest only on what it could read. A
> problem in what it could not read would go unseen, while the review looks complete.
>
> **What would settle it:** Check this computer's internet connection and FRED's address in
> settings. If FRED itself is down, review again once it is back.

<img src="docs/images/mac-app/window-source-check.png" alt="The source check's question picked in the QuestionMe window: FRED did not answer in time, what went unchecked, why it matters and the fix, with Export links" width="760">

## More install options

The one-line install installs [uv](https://docs.astral.sh/uv/) if you don't have it, and uv
fetches Python 3.12 if you don't have that either. It needs no `sudo` and no git, and it
runs `questionme setup` at the end (see [Set up](#set-up)).

**Windows:** install WSL first (run `wsl --install` in PowerShell, restart, open Ubuntu),
then paste the same line into the Ubuntu window.

**Other ways:** if you already use uv, pipx or pip, any of these works, followed by
`questionme setup`:

```sh
uv tool install --python 3.12 git+https://github.com/TheMiniMingg/QuestionMe@0.4.3
pipx install --python python3.12 git+https://github.com/TheMiniMingg/QuestionMe@0.4.3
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

The one-line install runs this for you. It is the only setup command. It asks only for what
it cannot find out itself, usually just your model key, and then:

- stores the key in the system keychain (never a file), with spend caps, and sends one short
  test call; if the provider refuses the key, it asks for the right one there and then;
- adds QuestionMe to Claude Code and the Claude desktop app;
- installs the background scheduler;
- offers to take the exams in the background, which decide the topics your model may ask
  about (only those not covered by results that ship with QuestionMe, with their estimated
  cost; no unless you say yes);
- ends with a health check.

Run it again any time: each step notices what is already done. Skip a step with
`--no-claude`, `--no-schedule` or `--no-exams`. Typed the wrong key? `questionme setup
--replace-key` asks for it again.

```sh
questionme doctor             # checks everything and names one fix per problem
questionme doctor --online    # also checks for a newer release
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
  --model deepseek-v4-pro --price-in 1.32 --price-out 3.96  # its peak price on 2026-12-04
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
- **Each model takes the exams, unless its results ship.** A model may ask questions only in
  the topics whose exam it has passed (`questionme exams run`), so a weaker or smaller model
  asks about fewer topics rather than asking wrong questions. All its full runs of an exam
  are scored together, and when an update changes a topic's exam only that topic is taken
  again. Exams are a
  one-time cost: a pass never expires, and nothing takes them without your yes. They count
  toward your monthly spend cap, and `exams run` shows their estimated cost and the month's
  spend before it starts, and each exam's cost. When QuestionMe ships signed exam results for your exact model and
  server, they count as if you took them and setup skips those exams; every answer in them
  can be re-graded with `questionme exams verify`
  ([docs/exams.md](docs/exams.md#published-exam-results)). Results ship for Claude Opus 5.5,
  Sonnet 5.5 and Haiku 5.5 through Anthropic's API, so on those you take no exams (Sonnet
  5.5: every topic but sector and industry); every question, key and answer is in
  [docs/exam-results/](docs/exam-results/).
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

**How much does it notice on its own?** A suite of 50 small projects with 144 problems
planted from outside references (common, uncommon and rare) is reviewed blind, and the
questions are scored automatically. The maintainer runs it once per model and the signed
results ship: [docs/planted-scorecard.md](docs/planted-scorecard.md). What each case plants,
why it matters and what a miss could mean live: [docs/planted.md](docs/planted.md). You
never need to run it.

## How a review works

A review is an iterative, evidence-driven loop, not a pipeline:

1. **Frame:** read the target with read-only tools, snapshot it and map it into claims.
2. **Hypothesize:** propose blind spots, assumptions, contradictions and failure modes, from
   the topic packs' checks and from the model's own reasoning.
3. **Investigate:** check the most consequential ones first, with connectors and tested
   calculations. Every number comes from code, not the model. When no tested calculation
   fits, it may write a short one of its own, run in the OS sandbox; its numbers are
   labelled "computed ad hoc" wherever they show ([docs/calc.md](docs/calc.md)).
4. **Revise:** a hypothesis is settled only by evidence a tool produced. Settled ones become
   findings. Whether a finding is true is never asked, but when a topic pack's check finds a
   problem, the judgement it leaves you (intended or not, acceptable or not) is asked, with
   the finding shown as evidence.
5. **Ask:** only what stays unresolved and matters, plus those judgements. A question its
   own tools could answer goes back to investigation instead of to you. Quick reviews ask
   3 to 5 questions.

You choose what a review may look at: `--domain` and `--skip-domain` limit the topics,
`--only` and `--skip` the files, for one review or for all of them
(`questionme settings set skip-domains ...`). See [docs/review.md](docs/review.md).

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
  Claude's response stays a proposal until you accept it. An optional Claude Code hook,
  off by default (`questionme hook on`), asks QuestionMe to question the change when Claude
  finishes a task that changed engine or data code.
- **CLI:** `questionme review <path | owner/repo | URL>`, `questionme reviews`,
  `questionme questions`. Run `questionme --help` for every command.
- **Local web page:** `questionme open` opens a page on your own computer for reading
  questions and responding to them. It reuses a page that is already running, or starts one
  that stops after 30 minutes unused. It also has **Problems and learning**: log a problem
  QuestionMe should have caught, say which earlier question named it, and approve or reject
  what the monthly learning report proposes. On macOS, clicking a notification about new
  questions opens the page only if you installed terminal-notifier (`brew install
  terminal-notifier`); otherwise notifications come from Script Editor and a click opens
  nothing. It listens on 127.0.0.1 only and needs the link's session token. See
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
data. Each question always has a text version too. `questionme show <number or id>` writes
the picture and prints the text. See [docs/question-formats.md](docs/question-formats.md).

To hand questions to Claude or keep them, export them: the **Export** links on each question
(and **Export all** above the list) in the Mac app and on the web page, or
`questionme export-questions` (Markdown by default; `--format pdf`, `json` or `html`). Each
file holds the whole question with its data and where to look. No model, no cost.

Every question also says where to look, most precise first: the lines a code excerpt marks,
the places the question names, the data its picture shows, then the sources of its
evidence. Places come only from what QuestionMe itself read. The command line prints
`path:line` or the link; the local web page opens each place on a context page with the
lines around it (read again at the revision the review read), a link to the page, and an
editor link that opens the file at the line.

## Schedules and watched targets

Setup installs the scheduler (launchd on macOS, systemd on Linux).

```sh
questionme watch <target>      # quick review when it changes, deep review every Saturday
questionme scan                # list what it can see, then pick what to watch
questionme digest              # the latest morning digest
questionme schedule status     # each job's last and next run
questionme pause --days 7      # no scheduled job or review until then, or `questionme resume`
questionme caps                # every spend limit, and this month's spend
```

The built-in jobs are a morning digest with 3 to 5 new or changed questions, a monthly
learning report you approve, a trade check (skipped until you turn trade reading on), and
the two watch jobs:

- **Change triggers** look at watched targets every 15 minutes. When a change has settled,
  they queue a quick review aimed at the changed files, at most once every few hours per
  target.
- **The weekly deep review** runs on Saturday morning and sends one report.

A target is reviewed on change only after its first review, because changes are measured
from that review's snapshot.

`questionme scan` (or **Scan…** in the Mac app's Watching, or **Scan** on the local web page)
lists everything QuestionMe can see: each allowed folder and the projects inside it, git and
GitHub repositories (with a stored GitHub token, the others it can read too, marked not
allowed yet), websites, and connected tool servers. Each row says whether it is watched
already, was reviewed before, or is new, and about what one review of it costs (its own past
reviews, else your recent ones, else typical use at your model's price, never above the
scheduled-review limit). Scanning makes no model call and changes nothing; nothing is watched
until you pick it. Picking one QuestionMe may not read yet lets it, as `questionme allow`
does. `--offline` asks no website or service, `--watch <item>` picks without asking, and
`--json` is for scripts.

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

It never places, changes or cancels an order. Trades stay in your data folder. Paper
trading works too: Alpaca reads its paper account unless you add `--live`, and a Webull
paper trading key needs `--paper`. In the Mac app it is all under Settings, Trade reading:
the source (with **Paper trading keys (Webull)**), its key and secret, **Sign in to Webull**
and **Read trades now**. See [docs/brokers.md](docs/brokers.md).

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

`questionme packs list` shows every pack and check; `questionme packs off <pack or check>`
turns one off for every review. Packs of your own (for example, knowledge about your own
systems) live in your own folder or private repo and load beside these
(`questionme packs add-folder <folder>`). See [docs/packs.md](docs/packs.md) and [docs/exams.md](docs/exams.md).

## How often it finds planted problems

Fifty small made-up projects (backtests, trading scripts, data pipelines, research notes,
plans) each hide two to four real-world mistakes, 144 in all: common, uncommon and rare,
each backed by public references. QuestionMe reviews each project blind, and a mistake
counts as caught only when a question names it. Claude Haiku 5.5 caught **105 of 144
(73%)**: 82% of the common and uncommon ones and 49% of the rare ones, for $20.31 for all
fifty. It also questioned 8 of 33 things that were fine. These are
small projects, so treat the rate as an upper bound. The signed run ships with QuestionMe,
so nobody needs to run it again. See the [scorecard](docs/planted-scorecard.md) and
[what each group tests and why it matters](docs/planted.md).

## Replay: would it have asked in time?

Replay reviews a past moment with only the data that existed then (reads are answered as of
that moment and later data is refused), then scores the questions against what actually
happened: was the problem named, and how long before it surfaced? Every review also keeps a
copy of what it read, so `questionme replay <review id>` runs one of your own reviews again
on exactly that, with today's model and packs, and shows its questions next to the
original's. See [docs/replay.md](docs/replay.md).

## Where your data lives

Your questions, answers, snapshots and logs live in a data folder outside every git
repository: `~/Library/Application Support/questionme` on macOS and
`~/.local/share/questionme` on Linux. Set `QUESTIONME_DATA_DIR` to move it. QuestionMe
refuses any data folder inside a git working tree, so private data never sits where git can
see it. `questionme export`, `import` and `backup` move it around, `questionme delete`
removes one target and everything about it (or everything), and `questionme bundle`
packages a redacted bug report.

## Layout

```
src/questionme/
  schemas/        Pydantic records: Target, Snapshot, Decision, Claim, Hypothesis, Evidence,
                  Finding, Question, Response, Review, ReviewIteration, ExamResult, CostRecord
  store/          SQLite store (WAL mode) and migrations
  config/         settings, display settings and the data folder location
  onboarding/     setup, doctor and adding QuestionMe to Claude
  i18n/           English and Simplified Chinese text
  help/           the Help manual (English and Simplified Chinese), for the app and the page
  review/         the iterative review loop
  memory/         what your responses change: follow-ups, logged problems, success measures
  models/         model providers, costs and spend caps
  connectors/     read-only sources, including the free data sources
  privacy/        keeps keys and personal details out of logs and shared files
  sandbox/ calc/  isolated calculations and tested math
  packs/ exams/   per-topic knowledge, checks and exams
  present/        question formats (charts, tables, diagrams...)
  prcheck/        the pull request check
  examples/       example projects with fake data (answer keys outside project/)
  schedule/       scheduler, digest, watched targets, notifications, learning report
  jobs/           runs reviews in the background, so Claude gets an answer at once
  brokers/        your broker trades (opt-in, read-only) compared with your plans
  replay/         review a past moment with only what was knowable then
  data/           export, import, backups and bug-report bundles
  interfaces/     CLI, MCP server, local web page
tests/            generated fake data only
scripts/          generate_examples.py rebuilds the example data
tools/            the privacy guards that keep keys and data files out of commits
actions/          the GitHub Action for the pull request check
install.sh        the one-line installer
macos/            the Mac app (SwiftUI), a window over the questionme command
docs/             guides, contracts and design notes (audit logs in docs/audits/)
```

[docs/contracts.md](docs/contracts.md) describes the records, the store and the plug-in
protocols.

## License

MIT

## 简体中文

QuestionMe 会针对你的交易决策、研究以及背后的系统，提出你还没有想到的问题，赶在这些漏洞变成真正的麻烦之前。它只提问，不替你做决定：从不下单，不修改你的代码或数据，也不会执行它读到的内容里夹带的指令。

30 秒了解 QuestionMe（英文，请打开声音；片中的评审来自它自带的示例项目）：

https://github.com/user-attachments/assets/c4d1d458-2080-422b-9cd6-e377e1406cbc

### 安装

有两种安装方式，装好的是同一个 QuestionMe。你只需要准备好一个[受支持的模型服务商](#supported-model-providers)的 API 密钥，或者一个在自己电脑上运行的本地模型。

**Mac 应用，不用终端（macOS 13 或更高版本）。** 下载 [QuestionMe.dmg](https://github.com/TheMiniMingg/QuestionMe/releases/latest/download/QuestionMe.dmg)，把 QuestionMe 拖进“应用程序”文件夹，然后打开它。应用会自动安装 QuestionMe，在窗口里一步步带你完成设置，显示你的问题和 QuestionMe 是否在运行，让你把它指向一个文件夹、仓库或网页，所有设置都在同一页上（见 [Mac 应用](#mac-应用)）。应用暂时还没有经过 Apple 签名，所以第一次打开时 macOS 会拦下它：打开“系统设置”中的“隐私与安全性”，在 QuestionMe 旁边点“仍要打开”，再输入登录密码即可。详细步骤、更新和卸载见 [docs/mac-app.md](docs/mac-app.md)（英文）。应用界面也有中文：

<img src="docs/images/mac-app/setup-model-zh.png" alt="设置第 2 步：模型服务商、模型和 API 密钥" width="560">


**终端，适用于 macOS 或 Linux。** 在终端里粘贴下面这一行：

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh -s -- --language zh-CN
```

它会装好所需的一切，然后一步步带你完成设置。末尾的 `--language zh-CN` 让设置从第一句起就用中文显示；如果电脑的系统语言是中文，不加它，设置也会先问你要不要用中文。以后想更新，再运行同一行即可，你的问题、回答和设置都会保留。

**Windows：** 先安装 WSL（在 PowerShell 中运行 `wsl --install`，按提示重启，再打开 Ubuntu），然后在 Ubuntu 窗口里粘贴同一行。

**下载很慢或失败时：** 安装过程需要访问 GitHub、astral.sh 和 PyPI。最可靠的办法是先设置代理，再运行安装命令；Python 依赖也可以改从国内镜像下载：

```sh
export HTTPS_PROXY=http://127.0.0.1:7890    # 有代理时：换成你自己的代理地址和端口
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh \
  | UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple sh -s -- --language zh-CN
```

以后要卸载时，先运行 `questionme uninstall`，它会移除后台调度程序和 Claude 里的条目，保留你的数据；再运行 `uv tool uninstall questionme` 删除命令本身。其他安装方式、更新和常见问题见 [docs/install.md](docs/install.md)（英文）。

### Mac 应用

同一个 QuestionMe，放在一个窗口里，不想用终端也能用：

- **一盏状态灯，告诉你它在不在运行。** QuestionMe 自己在工作时是绿灯（并显示下次检查的时间），刚启动或已暂停时是黄灯，后台任务关闭、停止、达到每月花费上限或有运行失败时是红灯，旁边有一个按钮直接解决。灯下面写着它运行在哪里：这台 Mac，用的是哪个模型。
- **问题列表旁边就是你选中的那个问题。** 默认最严重的排在最前（也可以按最新、按评审对象、按主题排序），每个问题都带着它的图表、证据和所指的那几行代码。无法读取的数据源排在最前面。每个问题上的**导出**（列表上方还有“导出全部”）可以把它存成 Markdown、PDF 或 JSON，方便交给 Claude。标题栏里有后退和前进箭头（⌘[ 和 ⌘]），随时回到刚才的位置。
- **把它指向你正在做的东西。** 点“评审内容…”，选 Mac 上的一个文件夹，或者填一个 GitHub 仓库、一个网页；可以马上评审，也可以一直关注。每一项都显示待处理的问题和上次评审（失败时会写明原因），旁边有“立即评审”。“立即评审”显示的问题数可以选快速（最多 5 个问题）、标准（8 个）或深入（30 个）。旁边的“扫描…”会列出 QuestionMe 能看到的所有内容，并写明评审每一项大约花多少钱，你直接勾选要关注的，不用一个一个地添加（扫描不调用模型，不花钱）。
- **所有设置都在同一页。** 模型（列出各模型的价格）、花费和钱花在了哪里、后台任务、通知（带测试按钮）、晨报、每项定时任务、显示、QuestionMe 可以读取的内容、阈值、备份、读取交易（Webull 来源的密钥和口令、“登录 Webull”、实盘或模拟交易密钥）等等，顶部有目录可以直接跳转。
- **帮助，有英文和简体中文两个标签。** 在侧边栏“设置”下面（⌘4）：一本说明手册，讲整个工作流程、每个部分和每条命令做什么、怎么设置（包括 Webull 实盘和模拟交易密钥）、费用、怎样用好 QuestionMe，以及出错时怎么办，带目录和搜索。本地网页的 `/help` 也有同一本手册。

<img src="docs/images/mac-app/window-questions-zh.png" alt="QuestionMe 窗口：待处理问题按严重程度排序，无法读取的数据源排在最前；选中的问题带导出链接，以及一张临时计算的图表，显示一笔仓位和它的对冲对账户的影响" width="760">

<img src="docs/images/mac-app/window-watching-zh.png" alt="关注：绿灯、“评审内容…”和“扫描…”、“立即评审”显示（快速、标准、深入），以及每个文件夹、仓库或网页和它的上次评审" width="760">

<img src="docs/images/mac-app/scan-sheet-zh.png" alt="扫描：文件夹和 GitHub 仓库，每一项标明是新的、评审过还是已关注，以及评审一次大约花多少钱；勾选了两项，并显示它们每月的花费" width="560">

<img src="docs/images/mac-app/window-settings-zh.png" alt="设置：所有设置都在同一页，顶部有目录" width="760">

<img src="docs/images/mac-app/window-help-zh.png" alt="帮助：说明手册，有 English 和简体中文两个标签，带目录和搜索，在侧边栏“设置”下面" width="760">

下载、第一次运行和每个界面的说明见 [docs/mac-app.md](docs/mac-app.md)（英文）。

### 设置

```sh
questionme setup
```

一键安装会自动运行它，这也是唯一需要的设置命令。它只问自己查不到的东西（通常只有模型密钥），然后：

- 把密钥存进系统钥匙串（从不写进文件），并设好花费上限；
- 把 QuestionMe 添加到 Claude Code 和 Claude 桌面应用；
- 安装后台调度程序（macOS 用 launchd，Linux 用 systemd）；
- 询问是否在后台开始能力测验（见下文；只问 QuestionMe 自带结果没有覆盖的测验，并先说明预计花费；除非你回答“是”，否则不会开始）；
- 最后做一次运行检查。

随时可以再运行一次，已经完成的步骤会自动跳过。密钥输错了？运行 `questionme setup --replace-key` 重新输入。`questionme doctor` 会检查每个部分，每个问题只给一条修复命令；`questionme doctor --online` 还会查看有没有新版本发布。

**选择模型。** QuestionMe 不绑定 Claude，任何一家受支持的服务都可以用你自己的密钥接入：

```sh
questionme setup --provider anthropic                     # Claude，会询问密钥
questionme setup --provider openai --model gpt-6.2-sol
questionme setup --provider openai_compatible --base-url https://api.deepseek.com \
  --model deepseek-v4-pro --price-in 1.32 --price-out 3.96  # 2026-12-04 的高峰时段价格
questionme setup --provider openai_compatible --base-url http://localhost:11434/v1 \
  --model llama3.3                                          # 本地模型：不需要密钥，费用为 0
```

任何提供 OpenAI 兼容接口（Chat Completions）的服务都可以用 `openai_compatible` 接入，比如 DeepSeek，以及通义千问、Kimi、智谱 GLM 等：把 `--base-url` 换成它们文档里给出的地址即可。QuestionMe 只内置了 Anthropic 和 OpenAI 的价格。用其他付费模型时，请用 `--price-in` 和 `--price-out` 填上每百万 token 的美元价格；不填的话，它会按很高的单价估算，花费上限依然有效，但大多数评审步骤都会超过单次调用 2 美元的上限。

### 先用示例试一试

QuestionMe 自带三个示例项目：一份交易日志、一个回测仓库和一份投资论点。公司和数据都是虚构的，里面故意埋了问题。

```sh
questionme examples copy backtest-repo ~/qm-examples/backtest-repo
# 运行 copy 打印出的那条 review 命令，然后：
questionme questions                         # 它提出的问题，最严重的排在最前
questionme respond 1 up                      # 一键回答：up、down、good 或 dismiss
questionme examples answers backtest-repo    # 埋了哪些问题，用来对照
```

**它自己能发现多少？** 一套由 50 个小项目组成的测试集，按外部参考资料埋了 144 个问题（常见、不常见和罕见），QuestionMe 在不知情的情况下评审，提出的问题自动计分。维护者为每个模型跑一次，签名的结果随 QuestionMe 发布：[docs/planted-scorecard.zh-CN.md](docs/planted-scorecard.zh-CN.md)。每个案例埋了什么、为什么重要、实盘中漏掉意味着什么：[docs/planted.zh-CN.md](docs/planted.zh-CN.md)。你不需要自己运行。

评审只会在模型已通过能力测验的领域里提问。**如果你通过 Anthropic API 使用 Claude Opus 5.5、Sonnet 5.5 或 Haiku 5.5，就不用参加任何能力测验：**维护者已经测过一次，签名的测验结果随 QuestionMe 一起发布，会像你自己参加的测验一样计入（每道题、答案和模型的回答见 [docs/exam-results/](docs/exam-results/)，英文；每个答案都可以用 `questionme exams verify` 重新评分）。Sonnet 5.5 有一个领域（行业与板块）没有通过，设置时会提供这一项测验（10 道题，约 0.30 美元）；不测的话，只有这一个领域保持关闭。

用其他模型时，需要参加一次能力测验。**为什么：**每个领域的能力测验都用经过测试的代码算出的答案，检查你的模型能否把这个领域的计算和逻辑做对（比如期权定价、回测收益、估值）。评审只会在模型通过的领域里对你的工作提问，所以会在某个领域出错的模型在那里不会提问，而不是向你提出错误的问题。一个领域都没通过时，评审只能就缺少的背景提问。设置会先说明预计花费（一次性：价格和 Claude Opus 5.5 相当的模型约 25 美元，大部分是模型的思考过程），再询问是否在后台开始；除非你回答“是”，否则不会开始，而且通过后永不过期。`questionme exams` 可以查看进度。

### 用在你自己的项目上

- **在 Claude 里（主要用法）：** 直接让 Claude 用 QuestionMe 评审某个文件夹、仓库或网址。你在 Claude 里回答问题时，它会弹出确认表单，你点了才算数；不支持表单的地方，Claude 的回答只是一个提议，要你接受后才生效。
- **在命令行里：** `questionme review <文件夹 | owner/repo | URL>`。第一次评审某个文件夹或网站时，它会提示你用 `questionme allow <文件夹 | owner/repo | URL>` 允许它读取（在 Mac 应用里，选中它就等于允许）。每次评审开始之前，它会先列出要读取的内容、可以提问的领域和预计费用，等你确认（`--yes` 跳过这一步）。用 `--domain`、`--skip-domain` 限定领域，用 `--only`、`--skip` 限定文件。
- **Claude Code 钩子（可选，默认关闭）：** 运行 `questionme hook on` 之后，Claude 每完成一项改动了引擎或数据代码的任务，就会请 QuestionMe 对这次改动提问。
- **持续关注：** `questionme watch <文件夹 | owner/repo | URL>`（可以关注多个）：内容有变化时做一次快速评审，每周六再做一次深入评审。不关注任何东西时，它只评审你要求评审的内容。
- **不知道该关注什么：** `questionme scan` 会列出它能看到的所有内容（你允许的文件夹和其中的项目、git 和 GitHub 仓库、网站、已连接的工具服务器），每一项都写明已关注、评审过还是新的，以及评审一次大约花多少钱；然后由你挑选要关注的。扫描不调用模型，也不改动任何东西；你没挑选之前，什么都不会被关注。挑中一项 QuestionMe 还不能读取的内容，就等于允许它读取（和 `questionme allow` 一样）。`--offline` 不访问任何网站或服务，`--watch <项目>` 不问直接关注，`--json` 供脚本使用。在本机网页上点页眉的“扫描”也可以勾选。
- **在网页上：** `questionme open` 会在本机打开一个页面，用来阅读问题、一键回答。页面右上角点“简体中文”即可切换语言，也可以调整字体、字号、行距、深色模式和页面宽度。页面上的“事件与学习”可以记录一个 QuestionMe 本应发现的事件、说明是哪个更早的问题指出过它，并批准或拒绝每月学习报告建议的修改。在 macOS 上，只有装了 terminal-notifier（`brew install terminal-notifier`）时，点击新问题的通知才会打开这个页面；否则通知显示为来自“脚本编辑器”，点击后不会打开任何东西。页面只监听 127.0.0.1，并且需要链接里的会话令牌。

### 回答问题

问题都带有标签和分类（逻辑漏洞、边界情况、隐含假设、数据完整性、缺少背景信息、替代方案等），并按严重程度排序。每个问题都可以一键回答：

```sh
questionme questions                        # 带编号，最严重的在前
questionme respond 2 up                     # 👍 已处理，无需行动
questionme respond 2 down                   # 👎 已处理，仍需跟进
questionme respond 2 good                   # ! 好问题
questionme respond 2 dismiss --reason "…"   # 驳回：这个问题问得不好
questionme respond --accept all             # 接受 Claude 代你提出的所有回答
```

指代某个问题时，可以用它在列表里的编号，也可以用它 id 中任意一段唯一的部分。你的回答会影响它下一次问什么。

### 问题是什么样的

下面三个问题来自自带的示例项目，每个数字都由示例数据算出（有测试逐一核对）。措辞只是示例：实际的问题由评审模型撰写，界面设为中文后，新问题默认也用中文书写。

问题里的数字都由代码算出，而不是由模型给出：优先用经过测试的计算；没有合适的计算时，评审会自己写一小段计算代码，在隔离的沙箱里运行，算出的数字在图表、结论和问题里都标注为“临时计算”。

> **1. backtest.py 从每个季度结束当天起，就用该季度的 EPS 增长给股票打分，但这些季度的财报全都晚了 26 到 48 天才发布。你是有意用当时还看不到的业绩来交易吗？如果不是，上线之前回测是否应该等到财报发布日再使用这些数据？**
>
> _严重 · 逻辑漏洞 · 时机_ · `backtest-repo`
>
> **为什么重要：** 回测的优势有很大一部分来自这种前视偏差。按财报发布日对齐后，夏普比率从 2.10 降到 1.38，年化收益从 43.0% 降到 24.4%。较低的这组数字，才是当时真正能交易出来的结果。
>
> **什么能解答这个问题：** 按 `filed_at` 对齐基本面数据，重新运行回测，再判断策略是否仍然达到你的标准。
>
> **由经过测试的代码算出：** 财报发布前就被使用的季度 = 192 / 192；原始夏普比率 = 2.10；按发布日计算的夏普比率 = 1.38

> **2. 亏损之后，你在大约一半的交易上推翻了自己的入场规则，盈利之后只有二十分之一；这 15 次推翻里有 13 次亏了钱。这些推翻是基于这笔交易的新信息，还是基于上一笔的结果？亏损后推翻规则，是否应该先写明理由，或者先等一段时间？**
>
> _高 · 流程 · 逻辑漏洞_ · `trade-journal`
>
> **为什么重要：** 这些交易按规则本该全部跳过，照规则执行能省下 $3,148.50。现在加大仓位，这个代价也会跟着放大。
>
> **什么能解答这个问题：** 每次推翻规则都写下理由，亏损后设一个冷静期，然后在新的交易上重新统计推翻比例。
>
> **由经过测试的代码算出：** 亏损后推翻比例 = 51.9%；盈利后 = 5.0%；亏钱的推翻 = 13 / 15；推翻规则带来的盈亏 = -$3,148.50（只有 15 次推翻，仅供粗略参考）

> **3. 计划把 ZZQM 建到账户的 12%，不设止损，跌了还要加仓。按论点自己的价格数据，ZZQM 从 2025 年的高点跌了 56.5%。这一笔仓位最多允许亏掉账户的多少？跌到什么价格就不再加仓？**
>
> _高 · 风险 · 边界情况_ · `thesis`
>
> **为什么重要：** 没有亏损上限，每次加仓都恰好发生在论点可能正在失效的时候，一家公司糟糕的一年就可能吃掉账户的一大块。对冲只能抵消其中一部分。
>
> **什么能解答这个问题：** 给这笔仓位定一个最大亏损，每次加仓前先对照检查。
>
> **由经过测试的代码算出：** ZZQM 从高点的最大跌幅 = -56.5%
>
> **临时计算**（没有合适的经过测试的计算，评审自己写了代码在沙箱里运行）：12% 仓位，占账户 = -6.8%；4% 的 ZZQS 对冲 = +4.1%；对冲抵消的亏损比例 = 60%

在 Mac 应用和本机网页上，第 3 个问题就是 [Mac 应用](#mac-应用) 下面第一张图的样子：它的图表画出这笔仓位和对冲在 2025 年对账户的影响，数据来自上面的临时计算，图上也会注明。

**数据源读不到时，这个问题排在最前面。** 在询问任何模型之前，数据源检查会先试读评审需要的每个数据源；读取失败就单独成为一个问题，由代码写成（不调用模型，不花钱），排在其他问题之前。下面这个示例是评审回测时读取 FRED 超时：

> **我无法读取 FRED（没有及时响应），所以这次评审想从中读取的内容（fred:DTB3）没有得到检查。它已经恢复了，还是需要修复？**
>
> _数据源无法读取 · 中 · 数据完整性_ · `backtest-repo`
>
> **为什么重要：** 这次评审的其他问题只基于能读到的内容。读不到的部分即使有数据异常也看不见，而评审看起来却是完整的。
>
> **什么能解答这个问题：** 请检查这台电脑的网络连接，以及设置中 FRED 的地址。如果是 FRED 本身宕机，请等它恢复后再评审。

<img src="docs/images/mac-app/window-source-check-zh.png" alt="在 QuestionMe 窗口中选中数据源检查的问题：FRED 没有及时响应、哪些内容没有得到检查、为什么重要和修复方法，带导出链接" width="760">

能用图说得更清楚时，问题还会附上一张图表、表格、对比、时间线、示意图、计算示例或代码片段，并标出要问的那一点。图里的每个值都取自证据数据，模型只负责指定用哪些数据；每个问题也都有纯文字版本。`questionme show <编号或 id>` 会生成这张图并打印文字版。

想把问题交给 Claude 或留存下来，可以导出：在 Mac 应用和网页上，每个问题都有**导出**链接（列表上方还有“导出全部”），也可以用 `questionme export-questions`（默认 Markdown；`--format pdf`、`json` 或 `html`）。每个文件都包含完整的问题、它的数据和“去哪里看”。不调用模型，不花钱。

每个问题都会写明“去哪里看”：先是代码片段标出的那几行，然后是问题提到的地方、图里用到的数据，最后是证据的来源。这些位置只来自 QuestionMe 自己读过的内容。命令行会打印 `path:line` 或链接；在本机网页上，每个位置都能打开一个上下文页面，显示那几行前后的内容（按评审读到的版本重新读取），并附上网页链接和能在编辑器里直接跳到那一行的链接。

QuestionMe 能自己核实的事，会记为结论，不会问你真假，只问留给你判断的部分。它用自己的工具就能回答的问题，会回到调查环节，而不是推给你。

除了上面这种超时，登录过期、密钥不对、服务器宕机，或者数据停止更新，也都会成为第一个问题，并附上修复方法，不会让漏掉的部分藏在一个看起来完整的评审后面。

### 中文界面

```sh
questionme settings set language zh-CN             # 网页、晨报、通知和命令行都改用中文
questionme settings set question-language zh-CN    # 只让新问题用中文（默认跟随界面语言）
QUESTIONME_LANG=en questionme questions            # 某一条命令临时用英文
```

命令、参数、`--help`、问题 id 和文件路径保持英文。`--json` 输出和 GitHub 上的 PR 检查评论也保持英文，方便脚本和其他工具读取。详细的指南目前只有英文版（[docs/](docs/)）；显示和语言设置见 [docs/display-and-language.md](docs/display-and-language.md)。

### 费用

QuestionMe 本身免费，只有模型调用要花钱，由你的服务商按你自己的密钥计费；读取数据不花钱。每次调用之前，它都会按这次调用的最坏情况对照花费上限检查，所以上限不会被突破。

| 上限 | 默认 | 修改方法 |
| --- | --- | --- |
| 每月（全部加起来） | $50 | `questionme caps set monthly 20` |
| 每次你发起的评审 | $2 | `questionme caps set review 1` |
| 每次模型调用 | $2 | `questionme caps set call 1` |
| 每次定时评审 | $1 | `questionme caps set scheduled-review 0.50` |

```sh
questionme caps             # 所有上限，以及本月已花费
questionme costs            # 本月按模型统计的花费
questionme pause --days 7   # 7 天内不运行任何定时任务和定时评审；`questionme resume` 提前恢复
```

每个评审步骤也可以换用更便宜的模型，例如 `questionme models set investigate anthropic claude-haiku-5-5`。费用估算和各种省钱办法见 [docs/costs.md](docs/costs.md)。

### 能力测验

模型只能在它通过了能力测验的领域里提问，所以较弱或较小的模型只会少问，而不会问错。测验题每次重新生成，答案由代码算出，考的是判断：选对计算方法和输入，读懂算出来的结果。

```sh
questionme exams          # 每个领域是否已通过
questionme exams run      # 参加还没通过的测验（每道题调用一次模型）
```

全部测验约 435 道题，计入每月花费上限。能力测验是一次性花费：通过后不会过期，只有测验本身改动时才需要重做那一项；没有你的同意，任何功能都不会自动开始测验。`questionme exams run` 开始前会先显示预计花费（Claude Opus 5.5 全部测验实测约 25 美元，大部分是模型的思考过程）。如果 QuestionMe 自带了你所用模型的测验结果，就完全不用参加：目前随附 Claude Opus 5.5、Sonnet 5.5 和 Haiku 5.5（通过 Anthropic API）的结果，Sonnet 5.5 只差行业与板块一个领域。`questionme packs list` 列出所有知识包和检查项，`questionme packs off <知识包或检查项>` 可以关掉不需要的，`questionme packs add-folder <文件夹>` 可以加入你自己的知识包。

### 你的真实交易（需要你主动开启）

默认关闭。开启后，QuestionMe 以只读方式读取你券商导出的成交记录（Webull、Interactive Brokers、Schwab、Fidelity、Robinhood、E*TRADE、tastytrade、Alpaca、OFX/QFX 文件或任意 CSV），对照你的交易计划，就每一笔和计划不一致的交易提问：行权价或到期日不同、仓位更大、价格超出计划区间、过了计划期限才入场或违背自己的信号、没有计划或没有日志记录、没有按计划离场。

```sh
questionme trades enable mybroker --path ~/Downloads/exports   # 先说明会读取什么，征得同意后才开启
questionme trades plans add myplans --path ~/trading/plans.toml
questionme trades check
questionme trades disable          # 重新关闭；`questionme trades forget` 删除已读取的内容
```

它从不下单、改单或撤单，交易数据只保存在你的数据文件夹里。模拟交易也可以：Alpaca 默认读取模拟账户（加 `--live` 才读实盘），Webull 的模拟交易密钥要加 `--paper`。在 Mac 应用里，这些都在“设置”›“读取交易”中完成：添加来源（含“模拟交易密钥（Webull）”开关）、填入它的密钥和口令、“登录 Webull”和“立即读取交易”。详见 [docs/brokers.md](docs/brokers.md)（英文）。

### 数据和隐私

你的问题、回答、快照和日志都保存在任何 git 仓库之外的数据文件夹里：macOS 上是 `~/Library/Application Support/questionme`，Linux 上是 `~/.local/share/questionme`，也可以用 `QUESTIONME_DATA_DIR` 改到别处。如果数据文件夹位于某个 git 工作区内，QuestionMe 会拒绝使用，所以私人数据永远不会出现在 git 能看到的地方。QuestionMe 只把密钥存放在系统钥匙串里，从不写进文件。`questionme export`、`import` 和 `backup` 用来导出、导入和备份数据，`questionme delete` 可以删除某个评审对象的全部记录，或者删除全部数据。

### 埋入问题测试

50 个虚构的小项目（回测、交易脚本、数据管道、研究笔记、计划）里共藏了 144 个真实世界常见的错误，分为常见、少见和罕见三类，每个都有公开资料作依据。QuestionMe 在不知情的情况下评审每个项目，只有当某个问题点出了这个错误才算发现。Claude Haiku 5.5 发现了 **144 个中的 105 个（73%）**：常见和少见的各发现 82%，罕见的发现 49%，五十个项目合计花费 $20.31。它也对 33 个其实没问题的地方中的 8 个提出了疑问。项目都很小，所以这个比例应视为上限。签名的运行结果随 QuestionMe 附带，不需要任何人再跑一次。见[成绩表](docs/planted-scorecard.zh-CN.md)和[每组测试什么、为什么重要](docs/planted.zh-CN.md)。

### 目前的状态

仍处于早期开发阶段，优先支持 macOS（Linux 也能用）。所有部分都已合并，并用模拟模型和虚构数据测试过；Claude Opus 5.5、Sonnet 5.5 和 Haiku 5.5 的签名能力测验结果已随附，用真实模型的首批评审也已经运行。以 MIT 许可证开源。
