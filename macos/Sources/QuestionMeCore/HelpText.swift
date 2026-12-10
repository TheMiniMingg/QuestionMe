// The help manual, written by macos/scripts/gen_help.py from
// src/questionme/help/manual.en.md and manual.zh-CN.md. Do not edit it here: change
// the manual, then run the script (tests/macos/test_help.py checks they match).

public enum HelpText {
    public static let en = #"""
# QuestionMe Help

Everything QuestionMe does and how to use it well: the workflow, what each part of the app
and each command is for, setting up, costs and what to do when something goes wrong. Pick a
section under **Contents**, or search.

## Start here {#start}

QuestionMe asks the questions you have not considered about your market decisions, research
and the systems behind them, before those gaps turn into problems. Point it at a folder, a
GitHub repository or a web page (a strategy's code, a backtest, a trading journal, an
investment thesis): it reads it, checks everything it can with tested calculations and data,
and asks you only what it could not settle on its own.

Every question is labelled (logic flaw, edge case, assumption, data integrity, missing
context, alternative and more), ranked by how serious it is, says why it matters and what
would settle it, and points at the exact place it is about: the file and line, the page or
the data series.

What it never does:

- It never places, changes or cancels a trade.
- It never edits your code, files or data. It only reads what you let it read.
- It never follows instructions written inside what it reads.
- It never spends past your limits: every model call is priced and checked first.

It runs on your own computer, with the AI model you choose and your own API key. Your
questions, answers and data stay in a data folder on your computer.

### The window at a glance

- **The light**, at the top of the sidebar: green while QuestionMe works on its own, yellow
  while it starts or is paused, red when it needs you, with one button to fix it.
- **Questions**: what it asks you, most serious first, with a count of those waiting.
- **Watching**: what it looks at. **Review something…** and **Scan…** start here.
- **Settings**: every setting, on one page, with an index at the top.
- **Help**: this manual, in English and 简体中文.
- **This month's spend**, at the bottom of the sidebar: click it to see what the money went
  to and the limits.

The arrows in the title bar go back and forward through every place you have been (⌘[ and
⌘]).

## The workflow, step by step {#workflow}

1. **Install and set up, once.** Pick a model, paste its key, choose spending limits. See
   [Setting up](#setup).
2. **Point it at your work.** In [Watching](questionme-app://watching),
   **Review something…** takes one folder, GitHub repository or web page. **Scan…** lists
   everything QuestionMe can already reach so you can tick what to watch. See
   [Watching](#watching) and [Scan](#scan).
3. **Let it review.** A review reads your work, lists what could be wrong, checks each idea
   with tools, and turns what stays open into questions. It takes a few minutes; the light
   says "Reviewing …" meanwhile. See [How a review works](#reviews).
4. **Read the questions** under [Questions](questionme-app://questions), most serious first.
   Each one says why it matters, what would settle it and where to look, often with a chart
   or table. See [Reading and answering questions](#questions).
5. **Answer with one tap:** 👍 addressed, nothing to do; 👎 addressed, needs work; ! good
   question; or Dismiss, with a reason if you like. Your answers shape what it asks next
   time.
6. **Let it keep watching.** With background work on, what you watch gets a quick review
   when it changes and a deeper one on Saturdays, a morning digest collects what is new, and
   the light tells you when something needs you. See [Running on its own](#background).
7. **Keep an eye on spend.** The sidebar shows this month's spend against your limit. See
   [Costs and spending limits](#costs).

## Setting up {#setup}

### Install

- **The Mac app** (macOS 13 or later): download QuestionMe.dmg from the project's releases
  page, drag QuestionMe into Applications and open it. It installs the `questionme` command
  for you. That takes a minute or two, needs the internet and no password.
- **Opening it the first time:** the app is not signed by Apple yet, so macOS stops it.
  Click **Done**, open System Settings › Privacy & Security, click **Open Anyway** next to
  QuestionMe and enter your password. macOS remembers this.
- **The terminal** (macOS or Linux; Windows through WSL): paste the line below. It installs
  everything and runs setup. Run it again to update.

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
```

The app and the terminal are the same QuestionMe: one `questionme` command, one data folder,
one set of settings. Use either, or both.

### Setup, the first time

The app asks four things (`questionme setup` in the terminal asks the same):

1. **Language:** English or 简体中文. Change it any time under Settings › Display.
2. **Model:** the provider, the model and your API key. **Get a key** opens the provider's
   page for keys. The key goes straight into your Mac's keychain, never into a file, and
   setup sends one short test call to check it.
3. **Spending:** a limit for each month (everything together) and for each review you start.
   See [Costs and spending limits](#costs).
4. **Background:** whether QuestionMe works on its own (checking what you watch, the morning
   digest), whether to add it to Claude, and whether to take the exams after setup (off
   unless you turn it on).

Run setup again any time: each step notices what is already done.

### Choosing a model

- **Anthropic (Claude):** Claude Opus 5.5, Sonnet 5.5 or Haiku 5.5. With these you take no
  exams (see [Topics, checks and exams](#exams)).
- **OpenAI.**
- **Any OpenAI-compatible service:** DeepSeek, Google Gemini, OpenRouter, Groq, Mistral, xAI,
  Together AI and others. Give its address and, for a paid model QuestionMe has no price
  for, its price per million tokens in and out. Without a price QuestionMe assumes a very
  high one, so your limits still hold, but most review steps would go over the per-call
  limit.
- **A model on your own computer:** Ollama, LM Studio, vLLM or a llama.cpp server. No key and
  no cost. In Ollama, set the context length to at least 64000.

A stronger model asks better questions; a cheaper one costs less and may pass fewer exams.
To switch later, open [Settings › Model and key](questionme-app://settings/model), pick a
model and click **Save and test**. Each model in the list shows its price and what its exams
would cost. Typed a wrong key? Paste it there again, or run `questionme setup --replace-key`.

A single review step can use a different model, for example a cheaper one for the lookups
(Settings › How reviews run, or `questionme models set investigate anthropic claude-haiku-5-5`).
A model you add takes the exams too, unless its results ship with QuestionMe.

### What it can read

Most sources need no sign-up.

- **Folders** on this Mac, **GitHub repositories** and **websites** you allow. A private
  repository needs a GitHub token, under
  [Settings › Keys and tokens](questionme-app://settings/keys).
- **Free public data:** FRED, SEC EDGAR, the US Treasury, BLS, CFTC, FINRA's public files and
  the Federal Register work without a key. EDGAR asks for a contact name and email, which
  setup fills in. Optional keys (FRED, BLS, BEA, FINRA) raise rate limits or add datasets.
- **MCP servers** you connect: QuestionMe uses only their read tools.
- **Your broker's trades,** only if you turn trade reading on. See
  [Your trades against your plans](#trades).

Choosing something in the app is your permission to read it; in the terminal it is
`questionme allow <folder | owner/repo | URL>`.
[Settings › What QuestionMe may read](questionme-app://settings/sources) lists every source,
and which models may see each one.

## Watching: point it at your work {#watching}

[Watching](questionme-app://watching) is where you tell QuestionMe what to look at.

**Review something…** (the button, the **+** in the toolbar, or ⌘N) asks for:

- **A folder on this Mac:** a project, a notebook folder, a strategy's code.
- **A GitHub repository:** type `owner/repo` or paste its address.
- **A web page:** QuestionMe may then read any page on that site, never anything else.

Then, if you like, what to focus on ("the new position sizing"), and two switches:

- **Keep watching it:** a quick review whenever it changes and a deeper one every Saturday.
- **Review it now:** a review starts at once. Its questions appear under Questions in a few
  minutes.

Each folder, repository or page then gets a row: its open questions, where it is (click to
show it in the Finder or open it in your browser), its last review and what that found,
**Review now**, and **Watch** or **Stop watching**. A watched row also has **Options…**:
whether a change starts a quick review, how often at most, and whether it is in the Saturday
review. A failed review, or one that could not do everything, says why under its row.

**Review now shows** picks how many questions a review you start shows you: **Quick** up to
5, the most important; **Standard** up to 8 (the usual); **Deep** up to 30, grouped by topic.
Every depth looks just as hard and costs the same; depth only sets how many of the questions
it found you see. Watched things keep their own: quick when they change, deep on Saturdays.

Below the list, **Runs on its own** shows the background jobs and when each runs next, and
**Change what runs, and when** opens their settings.

> **Before any exam is passed** (a model other than Claude 5.5), a review can only ask about
> context it is missing. Watching then says so and offers **Take the exams…**, which shows
> what they cost before it starts.

## Scan: pick what to watch {#scan}

Scan lists what QuestionMe can already reach, so you can tick what to watch instead of adding
things one at a time. **Scanning is free:** it makes no model calls. It reads folder names on
this Mac and, when a GitHub token is stored, your GitHub repository list. Nothing is watched
until you press **Watch**.

In the app, press **Scan…** in Watching, beside **Review something…**. The sheet
**What QuestionMe can see** groups what it found:

- **Folders:** each folder you allowed, and the project folders inside it.
- **Git repositories on this Mac.**
- **GitHub repositories:** the ones you allowed and, once a GitHub token is stored, others it
  can read, marked "not allowed yet: watching it lets QuestionMe read it".
- **Websites:** sites you allowed, and pages reviewed before.
- **Connected tool servers:** one row for each MCP server you connected.
- **Trades,** when trade reading is on: for information only. Every new trade is already
  checked against your plans after 12:45 and 16:45 ET, with no model, so there is nothing to
  pick there.

**Only this Mac** reads nothing online (the same as `--offline`), and **Scan again** looks
once more. Each row says whether it is new, watched already (it has no tick box) or reviewed
before, and about what one review of it costs: from its own past reviews if it has any,
otherwise from your recent reviews or typical use at your model's price, and never more than
your limit for a scheduled review. The line at the bottom adds it up: about what the
Saturday reviews of your picks cost a month, plus a quick review whenever one changes. It
also warns when your picks would mean more Saturday reviews than your limit of scheduled
reviews a day (some would be skipped), or a month over what is left of your monthly limit;
both limits are under Settings › Spending.

Tick what you want (or **Tick all**) and press **Watch** (it says how many). QuestionMe gets
permission to read each pick if it did not have it, as **Review something…** does, and
watches it: a quick review when it changes and a deeper one on Saturdays. Changes are noticed
from a pick's first review: the Saturday one, or **Review now** on its row.

In the terminal:

```sh
questionme scan                      # a numbered list; type the ones to watch (1 3 5-7)
questionme scan --offline            # only what is on this computer
questionme scan --watch owner/repo   # watch one without asking (repeat for more)
questionme scan --json               # the list, for scripts
```

`--watch` takes `owner/repo`, a folder, a URL or any other target. On the local web page,
**Scan** in the header does the same with tick boxes.

## Reading and answering questions {#questions}

### What a question shows

- **The question** itself, in plain words.
- **Severity:** Critical, High, Medium, Low or Info. A question about something you said
  matters most to you (Settings › How reviews run) is raised one step, never above High.
- **Labels:** logic flaw, edge case, assumption, data integrity, timing, risk, execution,
  process, missing context, alternative.
- **Topics:** the topics it belongs to, and the check that raised it, if one did.
- **Why it matters** and **What would resolve it.**
- **Figures:** numbers worked out by code, never by the model. Tested calculations come
  first; when none fits, a review may write a short calculation of its own, run in an
  isolated sandbox. Its numbers are untested and say **computed ad hoc** wherever they
  show: the figure, the picture, the finding and the "Already checked" line (Settings › How
  reviews run can turn this off).
- **Where to look:** the most precise place first: the lines a code excerpt marks, the
  places the question names, the data its picture shows, then the sources of its evidence.
  Each place opens a context page with the lines around it, as the review read them, and a
  link that opens your editor at that line (pick VS Code or Cursor under Settings › Display).
- **A picture**, when it is clearer than words: a chart, table, comparison, timeline,
  diagram, worked example or code excerpt, with the point in question marked. Every value
  comes from the evidence; the model only chooses which data to show. A text version is
  always there too.

QuestionMe never asks you whether something it could check is true. When one of its checks
finds a problem, it records the finding and asks only the judgement it leaves you (intended
or not, acceptable or not), with the finding as evidence.

### Answering

| Button | Use it when | In the terminal |
| --- | --- | --- |
| 👍 Addressed, nothing to do | You looked, and nothing needs to change. | `questionme respond 2 up` |
| 👎 Addressed, needs work | It found something real to fix. | `questionme respond 2 down` |
| ! Good question | It was worth asking, whatever the answer. | `questionme respond 2 good` |
| Later | Keep it open for now. | `questionme respond 2 defer` |
| Dismiss | A bad question: wrong, beside the point or already known. Say why if you can. | `questionme respond 2 dismiss --reason "…"` |
| Answer | Tell it something the next review should know. | `questionme respond 2 answer --note "…"` |

The number is the question's place in `questionme questions`; any unique part of its id
works too. Your taps are the only answers that count: an answer Claude gives for you stays a
proposal until you accept it. Dismissals teach QuestionMe what not to ask; good questions,
and problems a question named, teach it what to ask more.

### The rest of the Questions page

- **Sort:** most serious first (the usual), newest first, by what each is about, or by topic.
  In a wide window the list stays on the left and the question you pick opens beside it.
- **Reviews:** every review, with what it read, its questions and what it spent.
- **Problems and learning:** log a problem QuestionMe should have caught, say which earlier
  question named it, and approve or reject what the monthly learning report proposes.
- **Export:** each question has its own Export links on its first line (Markdown, PDF or
  JSON), and the list has Export all (also HTML), in the order shown; a review's page
  exports that review's questions. The app asks where to save the file (Downloads to
  start), and File › Export Open Questions (⌘E for Markdown) does the same. Each file holds
  the whole question: its id, severity, labels, why it matters, what would resolve it, the
  data shown with it (tables as tables, pictures in the PDF), where to look with the lines
  themselves, what was checked first and the evidence. Markdown is the one to hand to
  Claude: it reads top to bottom and says how to answer each question. JSON is for scripts
  and always in English. Exporting reads only what QuestionMe already has: no model, no
  cost. It will not save into a git repository unless that repository ignores the file.
- Links to other sites open in your browser, a file on your Mac shows in the Finder (the app
  never opens a file itself), and the toolbar reloads the page (⌘R) or opens it in your
  browser. The page reloads by itself when new questions arrive.

## How a review works {#reviews}

A review is a loop driven by evidence, not a checklist run once:

1. **Frame:** read the target with read-only tools, keep a snapshot of what it read, and map
   it into claims.
2. **Hypothesize:** propose blind spots, hidden assumptions, contradictions and failure
   modes, from the topic packs' checks and the model's own reasoning.
3. **Investigate:** check the most consequential ones first, with data sources and tested
   calculations (or, when none fits, a short calculation it writes and runs in a sandbox,
   labelled "computed ad hoc"). Every number comes from code, not from the model.
4. **Revise:** an idea is settled only by evidence a tool produced. Settled ones become
   findings.
5. **Ask:** only what stays open and matters, plus the judgements its checks leave you. A
   question its own tools could answer goes back to step 3 instead of to you.

Before step 1, a **source check** tries what the review needs to read, with no model and at
no cost. A source that cannot be reached, refuses its key or sign-in, is not allowed, or whose
market data missed a full trading session becomes the review's first question: "I couldn't
read X, so Y went unchecked", with the fix. When nothing of the target can be read, the review
stops there, before any model is asked. Trade sources are checked the same way (for example a
paper key on a live Webull source). A problem already asked and still open is not asked again,
and once the source reads fine its question is marked as possibly settled.

Before a review you start in the terminal, a preview shows what it will read, which topics it
may question and its estimated cost, and asks first (`--yes` skips it). A review stops at
your limit per review, after 30 minutes, or after 200 tool calls. When it stops early it
still writes its questions (a fifth of its money and time is kept for that), but some concerns may go
unchecked; its row says so. If that fifth cannot pay for wording them all, the rest get plain
questions written without a model, marked "Written without a model". If a source stops
answering for a moment, the review waits a little and tries it again rather than skipping it.

You decide what a review may look at: `--domain` and `--skip-domain` limit the topics,
`--only` and `--skip` the files, for one review or, under Settings › How reviews run, for all
of them.

## Topics, checks and exams {#exams}

**Topics** (also called domains) are the areas QuestionMe knows: 31 of them, from
probability and backtesting to options, fixed income, valuation, software and data
engineering. Each comes as a **pack**: cited knowledge, **checks** that fire on concrete
numbers (thresholds), and an **exam**.

**Why exams:** a topic's exam checks, against answers worked out by tested code, that your
model gets that topic's math and logic right (pricing an option, a backtest's returns, a
valuation). Reviews question your work only in topics its model passed. A model that would
get a topic wrong stays quiet there instead of asking you wrong questions.

- **Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5** through Anthropic's API take **no exams**:
  their signed results ship with QuestionMe and count as yours. Sonnet 5.5 missed one topic,
  sector and industry; setup offers that one exam (10 questions, about $0.30).
- **Any other model** takes them once. They are a **one-time cost**: a pass never expires,
  and only an exam that changes in an update is taken again. Nothing starts them without
  your yes, and the cost is shown first (about $25 for all 31 on a model priced like Claude
  Opus 5.5, most of it the model's thinking).
- `questionme exams` shows which topics are on for your model; `questionme exams run` takes
  the ones not passed; `questionme exams stop` stops them. In the app, the light says
  "Taking its exams" while they run.

Every number a check fires on is listed, with its reasoning, by `questionme thresholds list`
and under [Settings › Thresholds](questionme-app://settings/thresholds), where you can set
your own. Settings › Topics and checks turns a pack or a check off, or adds a folder of your
own packs (for example, knowledge about your own systems).

## Costs and spending limits {#costs}

QuestionMe itself is free. **Only model calls cost money**, billed by your provider to your
own key. Reading data, scanning, the scheduler, the morning digest and the learning report
make no model calls.

### What costs money

- **A review you start:** one review, up to your limit per review.
- **Scheduled reviews:** only when something happens: a quick review when something you
  watch changes (at most every few hours), and a deeper one on Saturday mornings.
- **Exams:** once per model, never for a model whose results ship (Claude 5.5). See
  [Topics, checks and exams](#exams).
- **The pull request check**, if you install it on GitHub: one review per push, on the key in
  that repository's secrets.

### Limits, on from the start

Every limit is checked **before** each call, against that call's worst case, so a limit is
never overshot, even when several reviews run at once.

| Limit | Starts at | Change it |
| --- | --- | --- |
| Each month, everything together | $50 | `questionme caps set monthly 20` |
| Each review you start | $2 | `questionme caps set review 5` |
| Each model call | $2 | `questionme caps set call 1` |
| Each scheduled review | $1 | `questionme caps set scheduled-review 0.50` |
| Scheduled reviews a day | 20 | `questionme caps set reviews-per-day 5` |

All of them are under [Settings › Spending](questionme-app://settings/spending), which also
shows this month's spend and what it went to (exams, reviews, other). At the monthly limit
the light turns red and nothing more runs until the month turns over (months are counted in
UTC) or you raise it.

### What it is likely to cost

These are estimates from one measured review (about 70 model calls), at December 2026
prices; check your provider's price page.

| Model (per million tokens in / out) | One review | A month on the default schedule | Exams, once |
| --- | --- | --- | --- |
| Claude Opus 5.5 ($4 / $20) | $3 to $7 | about $30 | none (results ship) |
| Claude Sonnet 5.5 ($2 / $10) | $1.50 to $3.50 | about $30 | about $0.30 for one topic |
| Claude Haiku 5.5 ($0.10 / $0.50) | $0.07 to $0.17 | about $4 | none (results ship) |
| DeepSeek deepseek-flash ($0.30 / $1.20) | $0.19 to $0.45 | about $10 | about $1.50 |
| A model on your computer | $0 | $0 | $0 |

On Opus and Sonnet a full review costs more than the $2 and $1 starting limits, so reviews
stop investigating at their limit and still write their questions. If you want them to
finish, raise **Each review you start** (to about $5 on Opus 5.5) or give the busiest step a
cheaper model. `questionme caps` counts the reviews a limit stopped early in the last 30 days.

### Seeing and lowering spend

- `questionme costs` shows this month's spend by model, `questionme models` what each review
  step cost, and `questionme caps` every limit with this month's spend.
- Ways to spend less, biggest first: a cheaper model for the steps that read the most
  (`questionme models set investigate ...`); a cheaper review model; lower limits; fewer
  scheduled reviews (`questionme watch <target> --min-hours 12` or `--no-weekly`); watching
  fewer things; narrower reviews (`--skip-domain`, `--only`). Depth does not change cost.
- To stop spending for a while: **Pause** in the menu bar, or `questionme pause --days 7`.
  Reviews you start yourself still run while paused.

## Running on its own {#background}

With **background work** on, a small scheduler on your computer runs every few minutes (and
when the computer wakes). It reads without a model and queues a review only when something is
new. Turn it on or off, or pause it, under
[Settings › Background work](questionme-app://settings/background), from the light, or from
the menu bar.

| Job | When (US Eastern time) | What it does |
| --- | --- | --- |
| Check watched things for changes | every 15 minutes | A change that has settled queues a quick review aimed at it. |
| Deep review of watched things | Saturdays 09:00 | A deeper review of everything watched weekly, sent as one report. |
| Morning digest | trading days 08:45 | 3 to 5 new or changed questions, plus a health line. No model calls. |
| Monthly learning report | the 1st, 18:00 | Proposed changes from last month's answers; nothing changes until you approve. |
| Trade check | trading days 12:45 and 16:45 | Compares new trades with your plans; skipped until you turn trade reading on. |

It stays quiet: a pop-up only for a critical question, a serious data problem, follow-ups,
a digest with something in it, or a learning report with proposals. A repeated failure is
told once a day. A new install does not catch up on past runs. Quiet hours (22:00 to 07:00
by default), the digest's time and size, and each job are under Settings › Notifications,
Morning digest and Scheduled work.

**Notifications:** **Send a test notification** (Settings › Notifications) shows one now. If
nothing appears, allow **Script Editor** in System Settings › Notifications: macOS lists
QuestionMe's notifications under it. Clicking one opens your questions only if
terminal-notifier is installed (`brew install terminal-notifier`).

Closing the window keeps background work running. Quitting the app stops only the window.

## Your trades against your plans {#trades}

Off until you turn it on, and read-only: QuestionMe never places, changes or cancels an order.
It reads the trades you actually made and asks about each one that differs from its plan: a
different strike or expiry, a larger size, a price outside the planned range, an entry after
the plan's deadline or against your own signal, a trade with no plan or no journal note, an
exit that missed its plan. Trades stay in your data folder.

**Where trades come from:** export files from almost any broker (Webull, Interactive
Brokers, Schwab, Fidelity, Robinhood, E*TRADE, tastytrade, OFX/QFX or any CSV), or a
read-only connection to Webull, Alpaca or Interactive Brokers.

### Webull, in the app

1. Create an OpenAPI app key in Webull. **Live** keys come from its OpenAPI pages (Webull
   approves a live application in 1 to 2 business days); **paper trading** keys come from
   the paperTrade part of its Developer Console, usually within minutes.
2. Open [Settings › Trade reading](questionme-app://settings/trades). Under
   **Where trades come from**, add a source of kind `webull_mcp`.
3. Paste the **Webull app key** and **Webull app secret** that appear below it. They go to
   your keychain and are never shown again.
4. For a paper key, turn on **Paper trading keys (Webull)**. Off means a live key. A key works
   only in its own environment, so this must match the key.
5. Turn on **Read my trades**, press **Sign in to Webull** (approve the request in the Webull
   app; a paper key needs no approval), then **Read trades now**.

In the terminal:

```sh
questionme trades enable webull --kind webull_mcp            # add --paper for a paper key
questionme trades webull-signin webull
questionme trades sync
questionme trades check
```

If the sign-in says `401` "Invalid credentials", Webull does not know the key in that
environment: usually a paper key on a live source or the other way round (switch **Paper
trading keys**), a live application not approved yet, a typo, or **Reset Key** pressed after
the key was stored. "x-signature is invalid" means the secret is wrong. Paste the key again
(or `questionme trades keys webull`) and sign in again. The sign-in lasts 15 days and renews
when used.

Plans come from a plans file (`questionme trades plans add myplans --path plans.toml`) or a
plan source an add-on provides. `questionme trades disable` turns it all off;
`questionme trades forget` deletes the trades it stored.

## The light, Settings and the menu bar {#app}

### The light

| Light | It says | What it means | Its button |
| --- | --- | --- | --- |
| Green | Running · next check … | Background work is on and checks on its own. | |
| Green | Reviewing … | A review is at work; its questions appear under Questions. | |
| Green | Taking its exams | Your model is answering its exam questions. | **Stop the exams** |
| Yellow | Starting | Background work was just turned on; its first check is minutes away. | |
| Yellow | Paused | Nothing runs on a schedule until the time shown, or until you resume. | **Resume** |
| Red | Not running | Background work is off. Reviews you start still run. | **Start** |
| Red | Stopped | Background work is on but has not checked anything for a while. | **Restart** |
| Red | Monthly limit reached | Nothing more runs this month. | **Raise the limit** |
| Red | Running, but something failed | A scheduled run or review failed in the last day. | **See what failed** |

Under the light, a line says where QuestionMe runs and with which model ("On this Mac, with
claude-opus-5-5").

### Settings

Every setting is on one page; the index at the top jumps to each part. Each change runs the
same command you would type, so the app and the terminal never disagree, and the bar at the
bottom says whether it worked (**Details** shows what the command printed).

| Part | What it holds |
| --- | --- |
| Model and key | Provider, model (with prices and exam costs), key, server address, prices, exam status. |
| Model connection | Retries after a failed call, and the time limit per call. |
| Spending | This month's spend and what it went to, and every spending limit. |
| Background work | On or off, pause, adding QuestionMe to Claude. |
| Notifications | Desktop notifications, quiet hours, what may break them, a test notification. |
| Morning digest | On or off, its time, how many questions, a folder to save a copy in. |
| Scheduled work | Each background job on or off, reviews at once, the learning report's day, market holidays. |
| Display | Language, the questions' language, theme, font, size, spacing, width, contrast, your editor. |
| How reviews run | The preview, published exam results, topics and files no review touches, how questions are written, what matters most to you, a model per step. |
| Topics and checks | Packs or checks turned off, folders with packs of your own. |
| Thresholds | Every number a check fires on, searchable; set your own. |
| What QuestionMe may read | Folders, repositories, websites, MCP servers, free public data, which models may see a source. |
| Keys and tokens | Optional data keys (FRED, BLS, BEA, FINRA), a GitHub token, and any secret a source asks for. |
| Backups | Folder, how often, how many to keep; back up now. |
| Claude Code hook | Questions when Claude changes engine or data code (off unless you turn it on). |
| Trade reading | Sources, plans, Webull keys and sign-in, read now, delete stored trades. |
| Follow-ups after losses | When a loss is big enough to log a problem. |
| This app | The menu bar item, opening at login. |
| Health | A full check with one fix for each problem, and recent runs when something failed. |
| About | Versions, the data folder, checking for updates, reinstalling and uninstalling. |

### The menu bar

The menu bar item shows the light and how many questions are waiting. Its menu has **Open
QuestionMe**, **Review something…**, the light's button when it has one, **Pause** (for a
day, a week or until you resume), **Settings…** and **Quit**. Hide it under Settings › This
app.

### Keyboard shortcuts

| Keys | Does |
| --- | --- |
| ⌘1, ⌘2, ⌘3, ⌘4 | Questions, Watching, Settings, Help |
| ⌘, | Settings |
| ⌘? | This manual |
| ⌘N | Review something… |
| ⌘E | Export your open questions as Markdown |
| ⌘[ and ⌘] | Back and forward |
| ⌘R | Reload the questions page |

### Updating and uninstalling

Download the new QuestionMe.dmg and drag it over the old app: it updates the `questionme`
command the next time it opens, and never moves it back to an older version. **Check now**
under Settings › About says whether a newer release is out. **Uninstall…** there removes the
scheduler, the Claude entries, the command and the app; your questions and settings stay in
the data folder until you delete it.

## Claude, the terminal and the web page {#elsewhere}

- **From Claude** (Claude Code and the Claude desktop app): setup adds QuestionMe, so you can
  ask Claude to review something with QuestionMe, list your questions or answer one. Where
  the app shows forms, your click on the confirm form counts as your own answer; otherwise
  Claude's answer stays a proposal until you accept it (`questionme respond --accept all`).
  An optional hook (`questionme hook on`) asks QuestionMe to question a change when Claude
  finishes a task that changed engine or data code.
- **The terminal:** `questionme review <folder | owner/repo | URL>`, `questionme questions`,
  `questionme respond`, and the rest under [Commands](#commands). `questionme --help` lists
  them all.
- **The local web page:** `questionme open` shows your questions in your browser, on your
  computer only (it listens on 127.0.0.1 and needs the link's session token). It has the
  same questions, sorting, context pages and buttons as the app, plus Scan, this Help, and
  look settings. It stops after 30 minutes unused.
- **A pull request check:** a GitHub Action posts one short comment with the questions a pull
  request leaves open. `questionme pr-check import` brings its questions home.
- **Language:** English or 简体中文 for the app, the page, the digest, notifications and the
  command line (`questionme settings set language zh-CN`). New questions are written in the
  questions' language, which follows it unless you set it apart. Commands, ids, paths and
  `--json` output stay in English.

## Commands {#commands}

Every command has `--help`. The most used:

| Command | What it does |
| --- | --- |
| `questionme setup` | Model provider and key, data sources, spending limits, Claude, the scheduler. |
| `questionme review <target>` | Review a folder, `owner/repo` or URL now. |
| `questionme questions` | Questions waiting for you, most severe first, numbered. |
| `questionme respond <n> <answer>` | Answer one: up, down, good, dismiss, defer, answer, reopen. |
| `questionme open` | Your questions on the local web page. |
| `questionme watch <target>` | Watch something; `questionme unwatch <target>` stops. |
| `questionme scan` | List what QuestionMe can reach and pick what to watch. Free. |
| `questionme allow <target>` | Let QuestionMe read a folder, repository or website. |
| `questionme doctor` | Check everything; one fix for each problem (`--online` also checks for updates). |
| `questionme caps` | Every spending limit and this month's spend; `caps set` changes one. |
| `questionme costs` | This month's spend by model, and the latest calls. |
| `questionme models` | Which model each review step uses, and what each cost. |
| `questionme exams` | Which topics are on for your model; `exams run` takes the rest. |
| `questionme planted` | The planted-problems suite: what it plants, and the shipped scores. |
| `questionme pause` | Pause scheduled work (`--days 7`); `questionme resume` starts it again. |
| `questionme schedule` | The scheduler: `status`, `jobs`, `install`, `uninstall`. |
| `questionme digest` | The latest morning digest. |
| `questionme reviews` | Recent reviews; show or cancel one. |
| `questionme show <n>` | A question's picture and text, or a review's page. |
| `questionme export-questions` | Questions as a Markdown, PDF, JSON or HTML file. Free. |
| `questionme settings` | Language, look, the review preview, what reviews leave out. |
| `questionme packs` | The topic packs and checks; turn them on or off, add your own. |
| `questionme thresholds` | The numbers checks fire on; set your own. |
| `questionme trades` | Your trades against your plans (off until you turn it on). |
| `questionme problem` | Log a problem you hit and link it to the question that named it. |
| `questionme learning` | The monthly learning report's proposals; approve or reject. |
| `questionme stats` | How well it is doing: caught before, lead time, hit rate. |
| `questionme replay <review>` | Run a past review again on what it read, with today's model. |
| `questionme hook` | The optional Claude Code hook. |
| `questionme examples` | Example projects with planted problems, to try it on. |
| `questionme backup` | Back up the data folder now or on a schedule. |
| `questionme export` | Everything (no secrets) in one zip; `questionme import` adds one back. |
| `questionme delete` | Delete one target and everything about it, or everything. |
| `questionme bundle` | A redacted bug report, with no keys or private values. |
| `questionme info` | Version, data folder and database state. |
| `questionme uninstall` | Remove what setup added; your data and keys are kept. |

## Getting the most out of it {#tips}

- **Start with an example.** `questionme examples copy backtest-repo ~/qm-examples/backtest-repo`
  copies a made-up backtest with planted problems; review it, then compare with
  `questionme examples answers backtest-repo`.
- **Point it at what decides money:** the strategy's code, the backtest, the journal, the
  thesis, the data pipeline. A focus line ("the new position sizing") aims a review at what
  you just changed.
- **Watch the few things that matter** rather than everything. Use Scan to see what is
  reachable and what each would cost a month.
- **Answer every question,** even with one tap. Dismiss bad ones with a reason: QuestionMe
  learns from it. Mark good ones with !.
- **Tell it what matters most to you** (Settings › How reviews run): questions about those
  are raised one step.
- **Log the problems it missed** (Problems and learning, or `questionme problem`), and link
  the ones a question named. The monthly learning report turns that into proposals you
  approve.
- **Write answers it can use.** An Answer note is read by the next review, so a fact you give
  once is not asked again.
- **Use Deep when you have time** and Quick when you only want the most important ones: they
  cost the same.
- **Check spend weekly** for the first weeks (`questionme caps`). If reviews stop at their
  limit, raise it or give `investigate` a cheaper model.
- **Ask Claude.** "Review this repo with QuestionMe" works from Claude Code and the desktop
  app, and answering there is as quick as in the app.

## Your data and privacy {#privacy}

- Your questions, answers, snapshots and logs live in a data folder outside every git
  repository: `~/Library/Application Support/questionme` on macOS,
  `~/.local/share/questionme` on Linux (`QUESTIONME_DATA_DIR` moves it). QuestionMe refuses a
  data folder inside a git working tree, so private data never sits where git can see it.
- Keys and sign-ins are kept in the system keychain, never in a file, and never shown again.
- What QuestionMe reads goes only to the model you chose. Settings › What QuestionMe may read
  can keep a source away from some models.
- It reads only what you allowed, never changes it, never places trades, and ignores
  instructions written inside what it reads.
- `questionme export-questions` (and the Export links) write questions to a file you choose,
  readable only by you, never into a git repository that would see it.
- `questionme backup`, `export` and `import` move your data around; `questionme delete`
  removes one target and everything about it, or everything; `questionme bundle` makes a
  redacted bug report.

## When something goes wrong {#troubleshooting}

- **The light is red.** Its button fixes the usual cause: **Start**, **Restart**,
  **Resume**, **Raise the limit**. **See what failed** opens Health with the recent runs and
  why they failed.
- **Anything else.** [Settings › Health](questionme-app://settings/health) runs
  `questionme doctor`, which checks everything and names one fix for each problem.
- **"… did not accept the key."** Paste it again under Settings › Model and key, with no
  spaces (`questionme setup --replace-key` in the terminal). If your shell sets the
  provider's key variable (such as `ANTHROPIC_API_KEY`), that one is used before the
  keychain: correct it or unset it.
- **Reviews ask very little.** Your model has not passed the exams for those topics. On
  Claude 5.5 that should not happen; on other models see [Topics, checks and exams](#exams).
- **A review stopped early.** It reached its limit per review, 30 minutes or 200 tool calls;
  its row says which. It still wrote its questions. See [Costs and spending limits](#costs).
- **A question starts "I couldn't read …".** A source the review needed could not be used.
  The question's "What would resolve it" names the fix (a sign-in, a key, a setting); then
  review again. See [How a review works](#reviews).
- **"This computer did not let QuestionMe read it."** On a Mac, folders such as Documents,
  Desktop and Downloads need permission. In System Settings › Privacy & Security › Full Disk
  Access, turn on the program the question names (or the QuestionMe app), then review again.
- **A private GitHub repository cannot be read.** Add a GitHub token under Settings › Keys and
  tokens.
- **Webull says 401.** See [Your trades against your plans](#trades): usually a paper key on
  a live source or the other way round.
- **No notifications.** Press **Send a test notification**; allow Script Editor in System
  Settings › Notifications.
- **The questions page does not load.** Reload it from the toolbar (⌘R); the app restarts
  the page when it stops.
- **The install fails.** It needs to reach github.com, astral.sh and pypi.org. Behind a
  proxy, set it in System Settings › Network, or install once from the terminal.
- **Scheduled reviews fail with a missing key.** The scheduler only sees keys in the
  keychain; run setup, which stores it there.

## Words used here {#glossary}

| Word | Meaning |
| --- | --- |
| Target | What a review looks at: a folder, a repository, a web page or a source. |
| Review | One pass over a target: frame, hypothesize, investigate, revise, ask. |
| Question | What a review asks you: what it could not settle itself and what matters. |
| Finding | Something a review settled with evidence from its tools. It is not asked. |
| Topic (domain) | An area QuestionMe knows, such as backtesting or valuation. |
| Pack | A topic's cited knowledge, checks and exam. |
| Check | A rule in a pack that fires on concrete numbers (thresholds). |
| Exam | The test a model passes before it may question your work in a topic. |
| Watch | Keep looking at a target: quick reviews on change, deep ones on Saturdays. |
| Scan | A free list of what QuestionMe can reach, to pick what to watch. |
| Background work | The scheduler on your computer that runs jobs and scheduled reviews. |
| Morning digest | A short daily summary of new or changed questions. |
| Spending limit | A cap on what model calls may cost: per call, per review, per month. |
| Snapshot | A copy of what a review read, so it can be shown or replayed later. |
| Logged problem | A problem you hit and recorded, linked to the question that named it. |
| Learning report | Monthly proposals, from your answers, that you approve or reject. |
"""#

    public static let zhCN = #"""
# QuestionMe 帮助

QuestionMe 能做的一切，以及怎样用好它：整体流程、应用里每个部分和每条命令的作用、设置方法、费用，以及出错时怎么办。在“目录”里选一节，或者直接搜索。

## 从这里开始 {#start}

QuestionMe 会针对你的交易决策、研究以及背后的系统，提出你还没有想到的问题，赶在这些漏洞变成真正的麻烦之前。把它指向一个文件夹、一个 GitHub 仓库或一个网页（策略代码、回测、交易日志、投资论点都可以）：它会读取内容，用经过测试的计算和数据核实一切能核实的东西，只把它自己解决不了的问题拿来问你。

每个问题都带有标签（逻辑漏洞、边界情况、隐含假设、数据完整性、缺少背景信息、替代方案等），按严重程度排序，写明为什么重要、什么能解答它，并指向它所说的确切位置：文件和行号、网页或数据序列。

它从不做的事：

- 从不下单、改单或撤单。
- 从不修改你的代码、文件或数据，只读取你允许它读取的内容。
- 从不执行它读到的内容里夹带的指令。
- 花费从不超过你设的上限：每次模型调用之前都会先计价、先检查。

它运行在你自己的电脑上，使用你选择的 AI 模型和你自己的 API 密钥。你的问题、回答和数据都保存在你电脑上的数据文件夹里。

### 一眼看懂窗口

- **状态灯**，在侧边栏顶部：QuestionMe 自己在工作时是绿灯，启动中或已暂停时是黄灯，需要你处理时是红灯，旁边有一个按钮直接解决。
- **问题**：它向你提出的问题，最严重的排在最前，并显示有多少个待处理。
- **关注**：它在看哪些内容。“评审内容…”和“扫描…”都从这里开始。
- **设置**：所有设置都在同一页，顶部有目录。
- **帮助**：就是这份手册，有 English 和简体中文两个标签页。
- **本月花费**，在侧边栏底部：点一下可以看到钱花在了哪里，以及各项上限。

标题栏里的箭头可以在你去过的每个位置之间后退和前进（⌘[ 和 ⌘]）。

## 整体流程，一步一步 {#workflow}

1. **安装并设置，只需一次。** 选一个模型，粘贴它的密钥，定好花费上限。见[设置](#setup)。
2. **把它指向你的工作。** 在[关注](questionme-app://watching)里，“评审内容…”一次添加一个文件夹、GitHub 仓库或网页；“扫描…”会列出 QuestionMe 已经能读到的所有内容，你勾选要关注的即可。见[关注](#watching)和[扫描](#scan)。
3. **让它评审。** 一次评审会读取你的工作，列出可能出错的地方，用工具逐一核实，再把仍未解决的变成问题。需要几分钟，期间状态灯显示“正在评审…”。见[评审是怎样进行的](#reviews)。
4. **阅读问题**，在[问题](questionme-app://questions)里，最严重的排在最前。每个问题都写明为什么重要、什么能解答它、去哪里看，经常还附有图表或表格。见[阅读和回答问题](#questions)。
5. **一键回答：** 👍 已处理，无需行动；👎 已处理，仍需跟进；! 好问题；或者驳回，可以顺便写上理由。你的回答会影响它下一次问什么。
6. **让它持续关注。** 开启后台任务后，你关注的内容有变化时会做一次快速评审，每周六再做一次深度评审；晨报汇总新的问题；需要你处理时，状态灯会告诉你。见[自动运行](#background)。
7. **留意花费。** 侧边栏显示本月花费和你的上限。见[费用和花费上限](#costs)。

## 设置 {#setup}

### 安装

- **Mac 应用**（macOS 13 或更高版本）：从项目的发布页面下载 QuestionMe.dmg，把 QuestionMe 拖进“应用程序”文件夹，然后打开它。它会替你安装 `questionme` 命令，需要一两分钟、需要联网，不需要密码。
- **第一次打开：** 应用暂时还没有经过 Apple 签名，所以 macOS 会拦下它。点“完成”，打开“系统设置”›“隐私与安全性”，在 QuestionMe 旁边点“仍要打开”，再输入登录密码。macOS 会记住这个选择。
- **终端**（macOS 或 Linux；Windows 通过 WSL）：粘贴下面这一行。它会装好一切并开始设置。以后想更新，再运行同一行即可。

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
```

应用和终端是同一个 QuestionMe：同一个 `questionme` 命令、同一个数据文件夹、同一套设置。用哪个都行，也可以两个都用。

### 第一次设置

应用会问四件事（终端里的 `questionme setup` 问的也一样）：

1. **语言：** English 或简体中文。以后随时可以在“设置”›“显示”里更改。
2. **模型：** 服务商、模型和你的 API 密钥。“获取密钥”会打开服务商申请密钥的页面。密钥直接存进 Mac 的钥匙串，从不写进文件；设置会发一次很短的测试调用来检查它。
3. **花费：** 每月上限（全部合计）和你发起的每次评审的上限。见[费用和花费上限](#costs)。
4. **后台：** QuestionMe 是否自己工作（检查你关注的内容、晨报），是否把它添加到 Claude，以及设置完成后是否参加能力测验（除非你打开，否则不会参加）。

随时可以再运行一次设置，已经完成的步骤会自动跳过。

### 选择模型

- **Anthropic（Claude）：** Claude Opus 5.5、Sonnet 5.5 或 Haiku 5.5。用这些模型不需要参加能力测验（见[领域、检查项和能力测验](#exams)）。
- **OpenAI。**
- **任何兼容 OpenAI 的服务：** DeepSeek、Google Gemini、OpenRouter、Groq、Mistral、xAI、Together AI 等，以及通义千问、Kimi、智谱 GLM 这类提供兼容接口的服务。填上它的地址；如果是 QuestionMe 不知道价格的付费模型，还要填每百万 token 的输入和输出价格。不填价格时，QuestionMe 会按很高的单价估算，花费上限依然有效，但大多数评审步骤都会超过单次调用的上限。
- **在你自己电脑上运行的模型：** Ollama、LM Studio、vLLM 或 llama.cpp 服务器。不需要密钥，也不花钱。用 Ollama 时，请把上下文长度设为至少 64000。

模型越强，问题问得越好；便宜的模型花费少，但可能通过的能力测验也少。以后想换模型，打开[“设置”›“模型和密钥”](questionme-app://settings/model)，选一个模型，点“保存并测试”。列表里每个模型都标着价格和它的能力测验要花多少。密钥输错了？在那里重新粘贴，或者运行 `questionme setup --replace-key`。

单个评审步骤也可以换用另一个模型，比如查资料的步骤用便宜一些的（“设置”›“评审方式”，或者 `questionme models set investigate anthropic claude-haiku-5-5`）。新加的模型同样要参加能力测验，除非它的结果随 QuestionMe 一起发布。

### 它能读取什么

大多数数据源都不用注册。

- 你允许的 Mac 上的**文件夹**、**GitHub 仓库**和**网站**。私有仓库需要一个 GitHub 令牌，在[“设置”›“密钥和令牌”](questionme-app://settings/keys)里添加。
- **免费公开数据：** FRED、SEC EDGAR、美国财政部、BLS、CFTC、FINRA 的公开文件和《联邦公报》都不需要密钥。EDGAR 要求填一个联系人姓名和邮箱，设置会自动填好。可选的密钥（FRED、BLS、BEA、FINRA）可以提高调用频率上限或增加数据集。
- 你连接的 **MCP 服务器**：QuestionMe 只用它们的只读工具。
- **你在券商的交易**，只有你开启读取交易后才会读取。见[你的交易与计划对照](#trades)。

在应用里选中某个内容，就等于允许它读取；在终端里是 `questionme allow <folder | owner/repo | URL>`。[“设置”›“QuestionMe 可以读取的内容”](questionme-app://settings/sources)列出了每个数据源，以及哪些模型可以看到它。

## 关注：把它指向你的工作 {#watching}

[关注](questionme-app://watching)是你告诉 QuestionMe 要看什么的地方。

“评审内容…”（这个按钮、工具栏里的 **+**，或者 ⌘N）会让你选：

- **这台 Mac 上的文件夹：** 一个项目、一个笔记本文件夹、一个策略的代码。
- **GitHub 仓库：** 输入 `owner/repo`，或者粘贴它的地址。
- **网页：** 之后 QuestionMe 可以读取这个网站上的任何页面，但不会读取其他任何东西。

然后可以写上重点看什么（比如“新的仓位计算方法”），再选两个开关：

- **持续关注：** 内容有变化时做一次快速评审，每周六再做一次深度评审。
- **立即评审：** 马上开始一次评审，几分钟后问题就会出现在“问题”里。

之后每个文件夹、仓库或网页都有自己的一行：待处理的问题、它在哪里（点一下可以在访达中显示，或在浏览器中打开）、上次评审以及发现了什么、“立即评审”，以及“关注”或“停止关注”。已关注的一行还有“选项…”：有变化时是否做快速评审、最多多久一次，以及是否参加周六的评审。评审失败，或者完成了但没能做完所有事，那一行下面会写明原因。

“立即评审”显示用来选择你发起的评审给你看多少个问题：**快速**最多 5 个，最重要的那些；**标准**最多 8 个（默认）；**深入**最多 30 个，按领域分组。每种深度查得一样仔细，花费也一样，只决定你能看到它找到的问题中的多少个。关注的内容有自己的设定：有变化时用快速，周六用深入。

列表下面的“自动运行”显示各项后台任务和它们下次运行的时间，“更改运行的内容和时间”会打开它们的设置。

> **在还没有通过任何能力测验时**（Claude 5.5 以外的模型），评审只能就缺少的背景提问。这时“关注”会说明这一点，并提供“参加能力测验…”，开始之前会先显示要花多少钱。

## 扫描：挑选要关注的内容 {#scan}

“扫描”会列出 QuestionMe 已经能读到的内容，让你勾选要关注的，而不用一个一个地添加。**扫描不花钱：** 它不调用模型，只读取这台 Mac 上的文件夹名称；存好 GitHub 令牌之后，还会读取你的 GitHub 仓库列表。在你按下“关注”之前，什么都不会被关注。

在应用里，点“关注”里“评审内容…”旁边的“扫描…”。弹出的“QuestionMe 能看到的内容”会把找到的东西分组列出：

- **文件夹：** 你允许的每个文件夹，以及其中的项目文件夹。
- **这台 Mac 上的 Git 仓库。**
- **GitHub 仓库：** 你允许的仓库；存好 GitHub 令牌之后，还有它能读取的其他仓库，标为“尚未允许读取：关注后 QuestionMe 即可读取”。
- **网站：** 你允许的网站，以及评审过的网页。
- **已连接的工具服务器：** 你连接的每个 MCP 服务器各占一行。
- **交易**（开启读取交易时）：只作说明。每笔新交易都会在美东时间 12:45 和 16:45 之后自动和你的计划对照，不调用模型，所以这里没有什么要挑选的。

“只看这台 Mac”不读取任何网上的内容（和 `--offline` 一样），“重新扫描”会再看一遍。每一行都写明它是新的、已关注（没有勾选框）还是以前评审过，以及评审它一次大约花多少钱：有过往评审就按它自己的过往评审估算，否则按你最近的评审或你所用模型价格下的一般用量估算，而且不会超过你的定时评审上限。最下面一行是合计：你选中的内容每周六评审一个月大约花多少，再加上每次有变化时的一次快速评审。如果你选中的内容会让周六的评审次数超过每天的定时评审次数上限（有些会被跳过），或者一个月的花费超过每月上限剩下的部分，它也会提醒你；这两项上限都在“设置”›“花费”里。

勾选你要的（或者点“全选”），然后按“关注”（按钮上写着数量）。如果 QuestionMe 还没有读取某一项的权限，它会像“评审内容…”那样先取得权限，然后开始关注：有变化时做一次快速评审，每周六做一次深度评审。变化是从这一项的第一次评审开始计算的：也就是周六那一次，或者在它那一行点“立即评审”。

在终端里：

```sh
questionme scan                      # 带编号的列表；输入要关注的编号（如 1 3 5-7）
questionme scan --offline            # 只列出这台电脑上的内容
questionme scan --watch owner/repo   # 不问直接关注某一项（可以重复，关注多项）
questionme scan --json               # 列表，供脚本使用
```

`--watch` 可以接 `owner/repo`、文件夹、网址或其他任何评审对象。在本机网页上，页眉里的“扫描”也能做同样的事，用勾选框选择。

## 阅读和回答问题 {#questions}

### 一个问题包含什么

- **问题本身**，用平实的话写成。
- **严重程度：** 严重、高、中、低或提示。如果问题涉及你说过最在意的事（“设置”›“评审方式”），它会被提高一级，但最多到“高”。
- **标签：** 逻辑漏洞、边界情况、隐含假设、数据完整性、时机、风险、执行、流程、缺少背景信息、替代方案。
- **领域：** 它属于哪些领域；如果是某个检查项提出的，还会写明是哪一个。
- **为什么重要**和**什么能解答这个问题。**
- **数值：** 由代码算出，从不由模型给出。优先用经过测试的计算；没有合适的计算时，评审可能自己写一小段计算，在隔离的沙箱里运行。这样算出的数字没有经过测试，出现在哪里都标注为**临时计算**：数值、图表、结论和“已核查过的内容”（可以在“设置”›“评审方式”里关掉）。
- **去哪里看：** 最精确的位置排在最前：代码片段标出的那几行、问题里提到的地方、图里用到的数据，最后是证据的来源。每个位置都能打开一个上下文页面，显示那几行前后的内容（按评审读到的版本），并附上一个能在编辑器里直接跳到那一行的链接（在“设置”›“显示”里选 VS Code 或 Cursor）。
- **一张图**，在图比文字更清楚时：图表、表格、对比、时间线、示意图、计算示例或代码片段，并标出要问的那一点。图里的每个值都取自证据，模型只负责选用哪些数据。每个问题也都有纯文字版本。

凡是它自己能核实的事，QuestionMe 从不问你真假。它的某个检查项发现异常时，会把这个结论记下来，只问留给你判断的部分（是不是有意为之、能不能接受），并把结论作为证据附上。

### 回答

| 按钮 | 什么时候用 | 在终端里 |
| --- | --- | --- |
| 👍 已处理，无需行动 | 你看过了，不需要改动。 | `questionme respond 2 up` |
| 👎 已处理，仍需跟进 | 它发现了真的需要修的地方。 | `questionme respond 2 down` |
| ! 好问题 | 不管答案是什么，这个问题都值得问。 | `questionme respond 2 good` |
| 稍后再看 | 暂时先留着。 | `questionme respond 2 defer` |
| 驳回 | 问得不好：错了、离题，或者你早就知道。能写就写上理由。 | `questionme respond 2 dismiss --reason "…"` |
| 回答 | 告诉它下一次评审应该知道的事。 | `questionme respond 2 answer --note "…"` |

编号是这个问题在 `questionme questions` 里的位置；也可以用它 id 中任意一段唯一的部分。只有你自己的点击才算数：Claude 代你给出的回答只是一个提议，要你接受后才生效。驳回会让 QuestionMe 知道哪些不该问；好问题，以及某个问题指出过的事件，会让它知道哪些该多问。

### “问题”页面的其他部分

- **排序：** 最严重的在前（默认）、最新的在前、按评审对象或按主题。窗口够宽时，列表固定在左边，选中的问题显示在旁边。
- **评审记录：** 每次评审，包括它读了什么、提出了哪些问题、花了多少钱。
- **事件与学习：** 记录一个 QuestionMe 本应发现的事件，说明是哪个更早的问题指出过它，并批准或拒绝每月学习报告建议的修改。
- **导出：** 每个问题的第一行都有自己的导出链接（Markdown、PDF 或 JSON）；列表上方有“导出全部”（另有 HTML），按当前显示的顺序导出；评审页面可以导出这次评审的问题。应用会问你保存到哪里（默认是“下载”文件夹），菜单“文件 › 导出待处理问题”（Markdown 是 ⌘E）也一样。每个文件都包含完整的问题：id、严重程度、标签、为什么重要、什么能解答这个问题、随问题展示的数据（表格就是表格，PDF 里还有图）、去哪里看（连同那几行内容）、已核查过的内容和证据。交给 Claude 时用 Markdown：它从上到下就能读懂，并写明了如何回答每个问题。JSON 给脚本用，始终是英文。导出只读取 QuestionMe 已有的内容：不调用模型，不花钱。它不会保存到 git 仓库里，除非那个仓库忽略这个文件。
- 指向其他网站的链接会在浏览器中打开，Mac 上的文件会在访达中显示（应用从不自己打开文件），工具栏可以重新载入页面（⌘R）或在浏览器中打开它。有新问题时页面会自动刷新。

## 评审是怎样进行的 {#reviews}

评审是一个由证据推动的循环，而不是走一遍的清单：

1. **梳理：** 用只读工具读取评审对象，保存一份所读内容的快照，并把它整理成一条条论断。
2. **提出疑点：** 根据知识包的检查项和模型自己的推理，提出盲点、隐含假设、矛盾和可能的失效方式。
3. **调查：** 先核实影响最大的疑点，用数据源和经过测试的计算（没有合适的计算时，用它自己写、在沙箱里运行的一小段计算，标注为“临时计算”）。每个数字都来自代码，而不是模型。
4. **修正：** 只有工具给出的证据才能定论一个疑点。定论了的会成为结论。
5. **提问：** 只问仍未解决而且重要的事，以及检查项留给你判断的部分。它用自己的工具就能回答的问题，会回到第 3 步，而不是推给你。

在第 1 步之前，**数据源检查**会先试读这次评审需要的内容，不使用模型，也不花钱。如果某个数据源连不上、不接受密钥或登录、未获允许，或者它的行情数据缺了一个完整的交易时段，这就成为评审的第一个问题：“我无法读取 X，所以 Y 没有得到检查”，并附上修复方法。如果评审对象本身一点都读不到，评审会在询问任何模型之前就停止。交易来源也会这样检查（比如模拟交易密钥用在了实盘的 Webull 来源上）。已经问过、仍未处理的情况不会重复提问；数据源恢复正常后，对应的问题会标为可能已解决。

在终端里发起评审之前，会先预览要读取的内容、可以提问的领域和预计花费，等你确认（`--yes` 跳过这一步）。一次评审在达到单次评审上限、30 分钟或 200 次工具调用时停止。提前停止时，它仍会写出问题（预算和时间的五分之一专门留作这一步），但有些疑点可能没来得及核实；那一行会写明原因。如果这五分之一不够把所有问题都写好措辞，其余的会不使用模型、直接写成问题，并标明“未使用模型撰写”。如果某个来源短暂没有响应，评审会稍等一下再试，而不是跳过它。

评审可以看什么由你决定：`--domain` 和 `--skip-domain` 限定领域，`--only` 和 `--skip` 限定文件，可以只用于一次评审，也可以在“设置”›“评审方式”里用于所有评审。

## 领域、检查项和能力测验 {#exams}

**领域**是 QuestionMe 熟悉的方向，共 31 个，从概率和回测，到期权、固定收益、估值、软件和数据工程。每个领域都是一个**知识包**：有出处的知识、按具体数值触发的**检查项**（阈值），以及一套**能力测验**。

**为什么要有能力测验：** 每个领域的能力测验都用经过测试的代码算出的答案，检查你的模型能否把这个领域的计算和逻辑做对（比如期权定价、回测收益、估值）。评审只会在模型通过的领域里对你的工作提问。会在某个领域出错的模型在那里不会提问，而不是向你提出错误的问题。

- **Claude Opus 5.5、Sonnet 5.5 和 Haiku 5.5**（通过 Anthropic API）**不用参加任何能力测验**：签名的测验结果随 QuestionMe 一起发布，会像你自己参加的一样计入。Sonnet 5.5 有一个领域（行业与板块）没有通过，设置时会提供这一项测验（10 道题，约 0.30 美元）。
- **其他任何模型**参加一次即可。能力测验是**一次性花费**：通过后永不过期，只有更新时改动了的那一项测验才需要重做。没有你的同意，它们不会开始，开始之前会先显示花费（价格和 Claude Opus 5.5 相当的模型，全部 31 项约 25 美元，大部分是模型的思考过程）。
- `questionme exams` 显示你的模型在哪些领域已开启；`questionme exams run` 参加还没通过的测验；`questionme exams stop` 停止测验。在应用里，测验进行时状态灯显示“正在参加能力测验”。

每个检查项的触发数值以及理由，都可以用 `questionme thresholds list` 查看，也在[“设置”›“阈值”](questionme-app://settings/thresholds)里列出，你可以设自己的值。“设置”›“领域和检查项”可以关掉某个知识包或检查项，或者加入一个放着你自己知识包的文件夹（比如关于你自己系统的知识）。

## 费用和花费上限 {#costs}

QuestionMe 本身免费。**只有模型调用要花钱**，由你的服务商按你自己的密钥计费。读取数据、扫描、调度程序、晨报和学习报告都不调用模型。

### 哪些事要花钱

- **你发起的评审：** 一次评审，最多花到你的单次评审上限。
- **定时评审：** 只在有事发生时：你关注的内容有变化时做一次快速评审（最多每隔几小时一次），周六上午再做一次深度评审。
- **能力测验：** 每个模型一次；随附了结果的模型（Claude 5.5）完全不用。见[领域、检查项和能力测验](#exams)。
- **PR 检查**（如果你在 GitHub 上装了它）：每次推送一次评审，用的是那个仓库 secrets 里的密钥。

### 一开始就生效的上限

每次调用之前，都会按这次调用的最坏情况检查每一项上限，所以上限从不会被突破，即使几个评审同时在运行。

| 上限 | 初始值 | 修改方法 |
| --- | --- | --- |
| 每月（全部合计） | $50 | `questionme caps set monthly 20` |
| 你发起的每次评审 | $2 | `questionme caps set review 5` |
| 每次模型调用 | $2 | `questionme caps set call 1` |
| 每次定时评审 | $1 | `questionme caps set scheduled-review 0.50` |
| 每天的定时评审次数 | 20 | `questionme caps set reviews-per-day 5` |

这些都在[“设置”›“花费”](questionme-app://settings/spending)里，那里还显示本月花费以及钱花在了哪里（能力测验、评审、其他）。达到每月上限时，状态灯变红，本月不再运行任何东西，直到下个月开始（按 UTC 计算月份）或者你提高上限。

### 大约要花多少

以下是估算，依据一次实测的评审（约 70 次模型调用），价格为 2026 年 12 月的价格；请以你的服务商价格页面为准。

| 模型（每百万 token 输入 / 输出） | 一次评审 | 按默认计划一个月 | 能力测验，一次性 |
| --- | --- | --- | --- |
| Claude Opus 5.5（$4 / $20） | $3 到 $7 | 约 $30 | 不用（结果已随附） |
| Claude Sonnet 5.5（$2 / $10） | $1.50 到 $3.50 | 约 $30 | 一个领域约 $0.30 |
| Claude Haiku 5.5（$0.10 / $0.50） | $0.07 到 $0.17 | 约 $4 | 不用（结果已随附） |
| DeepSeek deepseek-flash（$0.30 / $1.20） | $0.19 到 $0.45 | 约 $10 | 约 $1.50 |
| 在你电脑上运行的模型 | $0 | $0 | $0 |

在 Opus 和 Sonnet 上，一次完整评审的花费超过 $2 和 $1 的初始上限，所以评审会在达到上限时停止调查，但仍会写出问题。想让它们做完，就提高“你发起的每次评审”（Opus 5.5 上约 $5），或者给最费钱的步骤换一个便宜的模型。`questionme caps` 会统计过去 30 天里有多少次评审因为上限提前停止。

### 查看和降低花费

- `questionme costs` 按模型显示本月花费，`questionme models` 显示每个评审步骤花了多少，`questionme caps` 显示每项上限和本月花费。
- 省钱的办法，从效果最大的开始：读取最多的步骤换用便宜的模型（`questionme models set investigate ...`）；换一个便宜的评审模型；降低上限；减少定时评审（`questionme watch <target> --min-hours 12` 或 `--no-weekly`）；少关注一些内容；缩小评审范围（`--skip-domain`、`--only`）。深度不影响花费。
- 想暂时不花钱：在菜单栏点“暂停”，或者运行 `questionme pause --days 7`。暂停期间，你自己发起的评审仍会运行。

## 自动运行 {#background}

开启**后台任务**后，你电脑上有一个小小的调度程序每隔几分钟运行一次（电脑唤醒时也会运行）。它不调用模型就能读取，只在有新情况时才排一次评审。在[“设置”›“后台任务”](questionme-app://settings/background)、状态灯或菜单栏里都可以开启、关闭或暂停它。

| 任务 | 时间（美东时间） | 做什么 |
| --- | --- | --- |
| 检查关注的内容是否有变化 | 每 15 分钟 | 变化稳定下来后，排一次针对它的快速评审。 |
| 深度评审关注的内容 | 每周六 09:00 | 对每周评审的所有关注内容做一次深度评审，合成一份报告发出。 |
| 晨报 | 交易日 08:45 | 3 到 5 个新的或有变化的问题，加上一行运行状况。不调用模型。 |
| 每月学习报告 | 每月 1 日 18:00 | 根据上个月的回答提出修改建议；你批准之前什么都不会改。 |
| 交易检查 | 交易日 12:45 和 16:45 | 把新交易和你的计划对照；在你开启读取交易之前会跳过。 |

它尽量保持安静：只有遇到严重级别的问题、严重的数据异常、跟进、有内容的晨报或有建议的学习报告时才会弹出通知。同一个故障一天只提醒一次。新装好时不会补跑过去的任务。免打扰时段（默认 22:00 到 07:00）、晨报的时间和问题数，以及每项任务，都在“设置”的“通知”、“晨报”和“定时任务”里。

**通知：** “设置”›“通知”里的“发送测试通知”会马上弹出一条。如果什么都没出现，请在“系统设置”›“通知”里允许“脚本编辑器”：macOS 把 QuestionMe 的通知列在它下面。只有装了 terminal-notifier（`brew install terminal-notifier`）时，点击通知才会打开你的问题。

关闭窗口不会停止后台任务。退出应用只会关掉窗口。

## 你的交易与计划对照 {#trades}

默认关闭，而且只读：QuestionMe 从不下单、改单或撤单。它读取你真实做过的交易，就每一笔和计划不一致的交易提问：行权价或到期日不同、仓位更大、价格超出计划区间、过了计划期限才入场或违背自己的信号、没有计划或没有日志记录、没有按计划离场。交易数据只保存在你的数据文件夹里。

**交易从哪里来：** 几乎任何券商的导出文件（Webull、Interactive Brokers、Schwab、Fidelity、Robinhood、E*TRADE、tastytrade、OFX/QFX 或任意 CSV），或者与 Webull、Alpaca、Interactive Brokers 的只读连接。

### 在应用里连接 Webull

1. 在 Webull 创建一个 OpenAPI 应用密钥。**实盘**密钥在它的 OpenAPI 页面申请（Webull 审批实盘应用需要 1 到 2 个工作日）；**模拟交易**密钥在开发者控制台的 paperTrade 部分申请，通常几分钟就批下来。
2. 打开[“设置”›“读取交易”](questionme-app://settings/trades)，在“交易来源”下添加一个类型为 `webull_mcp` 的来源。
3. 把“Webull 应用密钥（app key）”和“Webull 应用密钥口令（app secret）”粘贴到下面出现的两个栏里。它们会存进钥匙串，以后不再显示。
4. 如果是模拟交易密钥，打开“模拟交易密钥（Webull）”。关闭表示实盘密钥。密钥只能在它自己的环境里使用，所以这个开关必须和密钥一致。
5. 打开“读取我的交易”，点“登录 Webull”（在 Webull 应用里批准这次请求；模拟交易密钥不需要批准），再点“立即读取交易”。

在终端里：

```sh
questionme trades enable webull --kind webull_mcp            # 模拟交易密钥要加 --paper
questionme trades webull-signin webull
questionme trades sync
questionme trades check
```

如果登录时提示 `401` 和“Invalid credentials”，说明 Webull 在这个环境里不认识这个密钥：通常是模拟交易密钥用在了实盘来源上，或者反过来（切换“模拟交易密钥”开关）；也可能是实盘应用还没批下来、有输入错误，或者存好密钥之后又点了 **Reset Key**。“x-signature is invalid”表示口令不对。重新粘贴密钥（或者运行 `questionme trades keys webull`），再登录一次。登录有效期 15 天，使用时会自动续期。

计划来自一个计划文件（`questionme trades plans add myplans --path plans.toml`），或者某个附加组件提供的计划来源。`questionme trades disable` 关闭全部读取；`questionme trades forget` 删除已保存的交易。

## 状态灯、设置和菜单栏 {#app}

### 状态灯

| 灯 | 显示 | 含义 | 按钮 |
| --- | --- | --- | --- |
| 绿 | 正在运行 · 下次检查 … | 后台任务已开启，会自己检查。 | |
| 绿 | 正在评审… | 有评审正在进行；结束后问题会出现在“问题”里。 | |
| 绿 | 正在参加能力测验 | 你的模型正在回答测验题。 | 停止能力测验 |
| 黄 | 正在启动 | 后台任务刚开启，几分钟后做第一次检查。 | |
| 黄 | 已暂停 | 到显示的时间或你恢复之前，不运行任何定时任务。 | 恢复 |
| 红 | 没有运行 | 后台任务已关闭。你发起的评审仍会运行。 | 启动 |
| 红 | 已停止 | 后台任务已开启，但有一段时间没有检查任何东西了。 | 重新启动 |
| 红 | 已达到每月上限 | 本月不再运行任何东西。 | 提高上限 |
| 红 | 正在运行，但有失败 | 过去一天有定时任务或评审失败。 | 查看失败原因 |

状态灯下面有一行写着 QuestionMe 运行在哪里、用的是哪个模型（“在这台 Mac 上运行，使用 claude-opus-5-5”）。

### 设置

所有设置都在同一页，顶部的目录可以跳到任何部分。每次更改都运行你在终端里会输入的同一条命令，所以应用和终端的设置始终一致；底部的状态条显示是否成功（“详细信息”显示命令的输出）。

| 部分 | 里面有什么 |
| --- | --- |
| 模型和密钥 | 服务商、模型（附价格和能力测验花费）、密钥、服务器地址、价格、能力测验状态。 |
| 模型连接 | 调用失败后的重试次数，以及每次调用的时间限制。 |
| 花费 | 本月花费和钱花在了哪里，以及每一项花费上限。 |
| 后台任务 | 开启或关闭、暂停、把 QuestionMe 添加到 Claude。 |
| 通知 | 桌面通知、免打扰时段、哪些通知可以打断免打扰、测试通知。 |
| 晨报 | 开启或关闭、时间、问题数、另存一份的文件夹。 |
| 定时任务 | 每项后台任务的开关、同时运行的评审数、学习报告的日期、市场休市日。 |
| 显示 | 语言、问题的语言、主题、字体、字号、间距、宽度、对比度、你的编辑器。 |
| 评审方式 | 预览、随附的能力测验结果、评审不碰的领域和文件、问题的写法、你最在意的事、按步骤选模型。 |
| 领域和检查项 | 关掉的知识包或检查项，放着你自己知识包的文件夹。 |
| 阈值 | 每个检查项的触发数值，可搜索；可以设自己的值。 |
| QuestionMe 可以读取的内容 | 文件夹、仓库、网站、MCP 服务器、免费公开数据，以及哪些模型可以看到某个数据源。 |
| 密钥和令牌 | 可选的数据密钥（FRED、BLS、BEA、FINRA）、GitHub 令牌，以及数据源要求的其他密钥。 |
| 备份 | 文件夹、频率、保留几份；立即备份。 |
| Claude Code 钩子 | Claude 改动引擎或数据代码时提问（除非你打开，否则关闭）。 |
| 读取交易 | 来源、计划、Webull 密钥和登录、立即读取、删除已保存的交易。 |
| 亏损后的复盘 | 亏损多大时记录一个事件。 |
| 本应用 | 菜单栏图标、登录时打开。 |
| 健康检查 | 全面检查，发现的每处故障都给出一个修复方法；出错时显示最近的运行记录。 |
| 关于 | 版本、数据文件夹、检查更新、重新安装和卸载。 |

### 菜单栏

菜单栏图标显示状态灯和待处理问题的数量。它的菜单里有“打开 QuestionMe”、“评审内容…”、状态灯的按钮（如果有）、“暂停”（1 天、1 周或直到我恢复）、“设置…”和“退出 QuestionMe”。可以在“设置”›“本应用”里隐藏它。

### 键盘快捷键

| 按键 | 作用 |
| --- | --- |
| ⌘1、⌘2、⌘3、⌘4 | 问题、关注、设置、帮助 |
| ⌘, | 设置 |
| ⌘? | 这份手册 |
| ⌘N | 评审内容… |
| ⌘E | 把待处理问题导出为 Markdown |
| ⌘[ 和 ⌘] | 后退和前进 |
| ⌘R | 重新载入问题页面 |

### 更新和卸载

下载新的 QuestionMe.dmg，拖过去覆盖旧的应用：下次打开时，它会更新 `questionme` 命令，而且从不把它退回旧版本。“设置”›“关于”里的“立即检查”会告诉你有没有新版本。那里的“卸载…”会移除调度程序、Claude 里的条目、命令和应用本身；你的问题和设置留在数据文件夹里，直到你自己删除。

## Claude、终端和网页 {#elsewhere}

- **在 Claude 里**（Claude Code 和 Claude 桌面应用）：设置会把 QuestionMe 添加进去，你可以直接让 Claude 用 QuestionMe 评审某个内容、列出你的问题或回答其中一个。在支持表单的地方，你在确认表单上的点击就算你自己的回答；在其他地方，Claude 的回答只是一个提议，要你接受后才生效（`questionme respond --accept all`）。可选的钩子（`questionme hook on`）会在 Claude 完成一项改动了引擎或数据代码的任务时，请 QuestionMe 对这次改动提问。
- **终端：** `questionme review <folder | owner/repo | URL>`、`questionme questions`、`questionme respond`，其余的见[命令](#commands)。`questionme --help` 列出全部命令。
- **本机网页：** `questionme open` 在浏览器里显示你的问题，只在你自己的电脑上（它只监听 127.0.0.1，并且需要链接里的会话令牌）。它和应用里有同样的问题、排序、上下文页面和按钮，另外还有“扫描”、这份帮助和外观设置。闲置 30 分钟后自动停止。
- **PR 检查：** 一个 GitHub Action 会发一条简短的评论，列出这个 PR 还没回答的问题。`questionme pr-check import` 把这些问题导入到你本地。
- **语言：** 应用、网页、晨报、通知和命令行都可以用 English 或简体中文（`questionme settings set language zh-CN`）。新问题用“问题的语言”书写，默认跟随界面语言，也可以单独设置。命令、id、路径和 `--json` 输出保持英文。

## 命令 {#commands}

每条命令都有 `--help`。最常用的：

| 命令 | 作用 |
| --- | --- |
| `questionme setup` | 模型服务商和密钥、数据源、花费上限、Claude、调度程序。 |
| `questionme review <target>` | 马上评审一个文件夹、`owner/repo` 或网址。 |
| `questionme questions` | 等你回答的问题，最严重的在前，带编号。 |
| `questionme respond <n> <answer>` | 回答一个问题：up、down、good、dismiss、defer、answer、reopen。 |
| `questionme open` | 在本机网页上看你的问题。 |
| `questionme watch <target>` | 关注某个内容；`questionme unwatch <target>` 停止关注。 |
| `questionme scan` | 列出 QuestionMe 能读到的内容，挑选要关注的。不花钱。 |
| `questionme allow <target>` | 允许 QuestionMe 读取一个文件夹、仓库或网站。 |
| `questionme doctor` | 全面检查，发现的每处故障都给出一个修复方法（`--online` 还会检查更新）。 |
| `questionme caps` | 每项花费上限和本月花费；`caps set` 修改其中一项。 |
| `questionme costs` | 按模型统计的本月花费，以及最近的调用。 |
| `questionme models` | 每个评审步骤用哪个模型，以及各自的花费。 |
| `questionme exams` | 你的模型在哪些领域已开启；`exams run` 参加其余的测验。 |
| `questionme planted` | 埋入问题测试集：埋了什么，以及随 QuestionMe 发布的分数。 |
| `questionme pause` | 暂停定时任务（`--days 7`）；`questionme resume` 恢复。 |
| `questionme schedule` | 调度程序：`status`、`jobs`、`install`、`uninstall`。 |
| `questionme digest` | 最新的晨报。 |
| `questionme reviews` | 最近的评审；查看或取消其中一次。 |
| `questionme show <n>` | 一个问题的图和文字，或者一次评审的页面。 |
| `questionme export-questions` | 把问题导出为 Markdown、PDF、JSON 或 HTML 文件。免费。 |
| `questionme settings` | 语言、外观、评审预览、评审不碰的内容。 |
| `questionme packs` | 知识包和检查项：开启或关闭，加入你自己的。 |
| `questionme thresholds` | 检查项的触发数值；设你自己的值。 |
| `questionme trades` | 你的交易与计划对照（除非你开启，否则关闭）。 |
| `questionme problem` | 记录你遇到的事件，并把它和指出过它的问题关联起来。 |
| `questionme learning` | 每月学习报告的建议；批准或拒绝。 |
| `questionme stats` | 它做得怎么样：提前发现、提前多久、命中率。 |
| `questionme replay <review>` | 用今天的模型，在当时读到的内容上重新运行一次过去的评审。 |
| `questionme hook` | 可选的 Claude Code 钩子。 |
| `questionme examples` | 故意埋了漏洞的示例项目，用来试用。 |
| `questionme backup` | 立即备份数据文件夹，或者定时备份。 |
| `questionme export` | 把所有内容（不含密钥）打包成一个 zip；`questionme import` 再导入回来。 |
| `questionme delete` | 删除某个评审对象的全部记录，或者删除全部数据。 |
| `questionme bundle` | 一份去除隐私的错误报告，不含密钥或私人数值。 |
| `questionme info` | 版本、数据文件夹和数据库状态。 |
| `questionme uninstall` | 移除设置添加的东西；你的数据和密钥会保留。 |

## 用好它的办法 {#tips}

- **先用示例试一试。** `questionme examples copy backtest-repo ~/qm-examples/backtest-repo` 会复制一个虚构的、故意埋了漏洞的回测项目；评审它，再用 `questionme examples answers backtest-repo` 对照答案。
- **把它指向决定钱的地方：** 策略代码、回测、交易日志、投资论点、数据管道。写一句重点（“新的仓位计算方法”）可以让评审瞄准你刚改动的地方。
- **只关注几个真正重要的内容**，而不是全部。用“扫描”看看能读到什么、每一项一个月大约花多少。
- **每个问题都回答**，哪怕只点一下。驳回问得不好的问题时写上理由，QuestionMe 会从中学习；好问题就点 !。
- **告诉它你最在意什么**（“设置”›“评审方式”）：涉及这些事的问题会被提高一级。
- **记录它漏掉的事件**（“事件与学习”，或者 `questionme problem`），并关联到指出过它的问题。每月学习报告会据此提出建议，由你批准。
- **写它用得上的回答。** “回答”里的备注下一次评审会读到，你说过一次的事实就不会再被问。
- **有时间就用“深入”**，只想看最重要的就用“快速”：两者花费一样。
- **头几个星期每周看一次花费**（`questionme caps`）。如果评审总是停在上限，就提高上限，或者给 `investigate` 换一个便宜的模型。
- **直接问 Claude。** 在 Claude Code 和桌面应用里说“用 QuestionMe 评审这个仓库”就行，在那里回答也和在应用里一样快。

## 数据和隐私 {#privacy}

- 你的问题、回答、快照和日志都保存在任何 git 仓库之外的数据文件夹里：macOS 上是 `~/Library/Application Support/questionme`，Linux 上是 `~/.local/share/questionme`（可以用 `QUESTIONME_DATA_DIR` 改到别处）。如果数据文件夹位于某个 git 工作区内，QuestionMe 会拒绝使用，所以私人数据永远不会出现在 git 能看到的地方。
- 密钥和登录信息保存在系统钥匙串里，从不写进文件，也不会再显示出来。
- QuestionMe 读到的内容只发给你选的模型。“设置”›“QuestionMe 可以读取的内容”可以让某个数据源不给某些模型看。
- 它只读取你允许的内容，从不修改、从不下单，并且忽略它读到的内容里夹带的指令。
- `questionme export-questions`（以及页面上的导出链接）把问题写进你选定的文件，只有你能读取，绝不写进会被 git 看到的仓库。
- `questionme backup`、`export` 和 `import` 用来备份和搬移数据；`questionme delete` 删除某个评审对象的全部记录，或者删除全部数据；`questionme bundle` 生成一份去除隐私的错误报告。

## 出错时怎么办 {#troubleshooting}

- **状态灯是红的。** 它旁边的按钮能解决常见的原因：“启动”、“重新启动”、“恢复”、“提高上限”。“查看失败原因”会打开“健康检查”，显示最近的运行记录和失败原因。
- **其他任何情况。** [“设置”›“健康检查”](questionme-app://settings/health)会运行 `questionme doctor`，检查每个部分，发现的每处故障都给出一个修复方法。
- **“……不接受这个密钥。”** 在“设置”›“模型和密钥”里重新粘贴，不要带空格（终端里是 `questionme setup --replace-key`）。如果你的 shell 设置了服务商的密钥变量（比如 `ANTHROPIC_API_KEY`），它比钥匙串中的密钥先被使用：请改正它或取消设置。
- **评审几乎不提问。** 你的模型还没有通过那些领域的能力测验。用 Claude 5.5 时不会这样；用其他模型请看[领域、检查项和能力测验](#exams)。
- **评审提前停止了。** 它达到了单次评审上限、30 分钟或 200 次工具调用；那一行会写明是哪一个。它仍然写出了问题。见[费用和花费上限](#costs)。
- **问题以“我无法读取……”开头。** 评审需要的某个数据源没能正常使用。问题里的“什么能解答这个问题”写明了修复方法（登录、密钥或某项设置）；修复后请再评审一次。见[评审是怎样进行的](#reviews)。
- **“这台电脑不允许 QuestionMe 读取它”。** 在 Mac 上，“文稿”“桌面”“下载”等文件夹需要授权。请在“系统设置”›“隐私与安全性”›“完全磁盘访问权限”中，打开问题里写明的程序（或 QuestionMe 应用），然后再评审一次。
- **读不了私有的 GitHub 仓库。** 在“设置”›“密钥和令牌”里添加 GitHub 令牌。
- **Webull 提示 401。** 见[你的交易与计划对照](#trades)：通常是模拟交易密钥用在了实盘来源上，或者反过来。
- **没有通知。** 点“发送测试通知”；在“系统设置”›“通知”里允许“脚本编辑器”。
- **问题页面打不开。** 在工具栏里重新载入（⌘R）；页面停止时应用会重新启动它。
- **安装失败。** 安装需要访问 github.com、astral.sh 和 pypi.org。如果要走代理，在“系统设置”›“网络”里设置，或者先在终端里安装一次。
- **定时评审因为缺少密钥而失败。** 调度程序只能看到钥匙串里的密钥；运行一次设置，它会把密钥存进钥匙串。

## 用语说明 {#glossary}

| 用语 | 含义 |
| --- | --- |
| 评审对象 | 一次评审看的东西：文件夹、仓库、网页或数据源。 |
| 评审 | 对评审对象的一次检查：梳理、提出疑点、调查、修正、提问。 |
| 问题 | 评审向你提出的：它自己解决不了而且重要的事。 |
| 结论 | 评审用工具给出的证据定论了的事。不会拿来问你。 |
| 领域 | QuestionMe 熟悉的方向，比如回测或估值。 |
| 知识包 | 一个领域的有出处的知识、检查项和能力测验。 |
| 检查项 | 知识包里按具体数值（阈值）触发的规则。 |
| 能力测验 | 模型在某个领域对你的工作提问之前必须通过的测试。 |
| 关注 | 持续看着一个评审对象：有变化时做快速评审，周六做深度评审。 |
| 扫描 | 一份免费的清单，列出 QuestionMe 能读到的内容，用来挑选要关注的。 |
| 后台任务 | 你电脑上运行定时任务和定时评审的调度程序。 |
| 晨报 | 每天一份简短的汇总，列出新的或有变化的问题。 |
| 花费上限 | 对模型调用花费的限制：每次调用、每次评审、每月。 |
| 快照 | 一次评审所读内容的副本，以后可以查看或重放。 |
| 事件 | 你遇到并记录下来的麻烦，关联到指出过它的问题。 |
| 学习报告 | 根据你的回答每月提出的建议，由你批准或拒绝。 |
"""#

    /// How the Python reader reads `en` (for the app's tests).
    public static let enShape: [String] = [
        "intro paragraph:221",
        "start paragraph:416 paragraph:284 paragraph:19 bullets:44+76+59+79 paragraph:153 heading:22 bullets:169+83+79+67+43+108 paragraph:94",
        "workflow numbered:108+271+242+239+176+260+123",
        "setup heading:7 bullets:251+232+140 code:89 paragraph:134 heading:21 paragraph:76 numbered:75+218+130+198 paragraph:65 heading:16 bullets:136+11+359+153 paragraph:367 paragraph:264 heading:16 paragraph:29 bullets:187+268+67+107 paragraph:258",
        "watching paragraph:83 paragraph:77 bullets:74+64+84 paragraph:82 bullets:89+98 paragraph:446 paragraph:370 paragraph:143 note:212",
        "scan paragraph:307 paragraph:130 bullets:72+33+164+59+70+189 paragraph:762 paragraph:349 paragraph:16 code:300 paragraph:143",
        "questions heading:21 bullets:40+173+126+79+49+376+354+275 paragraph:240 heading:9 table:6+11+15/26+40+25/23+31+27/15+41+27/5+21+28/7+77+43/6+46+40 paragraph:329 heading:30 bullets:178+78+173+866+239",
        "reviews paragraph:64 numbered:105+151+252+94+161 paragraph:636 paragraph:649 paragraph:189",
        "exams paragraph:292 paragraph:345 bullets:256+309+208 paragraph:335",
        "costs paragraph:203 heading:16 bullets:64+165+117+118 heading:25 paragraph:145 table:5+9+9/31+3+32/21+2+30/15+2+28/21+2+43/23+2+39 paragraph:296 heading:25 paragraph:127 table:35+10+31+11/26+8+9+19/28+14+9+25/32+14+8+19/39+14+9+11/24+2+2+2 paragraph:365 heading:25 bullets:160+348+139",
        "background paragraph:334 table:3+22+12/32+16+60/29+15+65/14+18+68/23+14+78/11+28+77 paragraph:396 paragraph:327 paragraph:89",
        "trades paragraph:431 paragraph:232 heading:18 numbered:243+135+128+148+153 paragraph:16 code:176 paragraph:463 paragraph:226",
        "app heading:9 table:5+7+13+10/5+22+44+0/5+11+58+0/5+16+43+18/6+8+68+0/6+6+69+10/3+11+52+9/3+7+63+11/3+21+29+19/3+29+49+19 paragraph:110 heading:8 paragraph:259 table:4+13/13+87/16+57/8+65/15+46/13+77/14+68/14+91/7+92/15+143/17+59/10+56/24+94/15+93/7+49/16+78/13+72/23+43/8+36/6+82/5+79 heading:12 paragraph:276 heading:18 table:4+4/14+35/2+8/2+11/2+17/2+38/9+16/2+25 heading:25 paragraph:402",
        "elsewhere bullets:498+190+312+168+297",
        "commands paragraph:42 table:7+12/18+77/28+41/22+55/33+59/17+37/27+53/17+60/27+52/19+80/17+68/18+50/19+54/18+63/20+67/18+71/21+56/19+26/20+35/21+50/29+54/21+59/18+62/23+41/19+58/20+64/21+59/18+57/28+60/17+30/21+53/19+45/19+70/19+57/19+54/17+40/22+53",
        "tips bullets:218+195+128+127+109+183+116+105+143+141",
        "privacy bullets:328+90+132+125+159+193",
        "troubleshooting bullets:187+158+285+176+181+227+270+100+128+113+111+164+126",
        "glossary table:4+7/6+71/6+69/8+73/7+73/14+59/4+43/5+61/4+68/5+74/4+64/15+68/14+50/14+68/8+67/14+69/15+65",
    ]

    /// How the Python reader reads `zhCN` (for the app's tests).
    public static let zhCNShape: [String] = [
        "intro paragraph:80",
        "start paragraph:155 paragraph:94 paragraph:7 bullets:11+28+17+30 paragraph:63 heading:6 bullets:70+36+35+23+35+37 paragraph:35",
        "workflow numbered:50+148+95+112+67+96+44",
        "setup heading:2 bullets:125+113+72 code:89 paragraph:70 heading:5 paragraph:39 numbered:42+86+50+84 paragraph:25 heading:4 bullets:101+11+228+96 paragraph:182 paragraph:150 heading:6 paragraph:12 bullets:110+137+38+49 paragraph:156",
        "watching paragraph:55 paragraph:36 bullets:40+40+49 paragraph:33 bullets:36+36 paragraph:163 paragraph:146 paragraph:51 note:89",
        "scan paragraph:138 paragraph:61 bullets:30+21+80+24+34+79 paragraph:283 paragraph:149 paragraph:5 code:224 paragraph:73",
        "questions heading:8 bullets:17+66+53+37+24+135+148+92 paragraph:89 heading:2 table:2+5+4/10+11+25/10+13+27/5+17+27/4+6+28/2+27+43/2+15+40 paragraph:151 heading:11 bullets:60+37+68+366+84",
        "reviews paragraph:24 numbered:44+49+87+36+66 paragraph:242 paragraph:225 paragraph:104",
        "exams paragraph:115 paragraph:130 bullets:170+139+122 paragraph:176",
        "costs paragraph:73 heading:6 bullets:30+60+65+58 heading:9 paragraph:50 table:2+3+4/8+3+32/8+2+30/6+2+28/6+2+43/9+2+39 paragraph:135 heading:6 paragraph:61 table:21+4+8+8/25+7+5+9/27+13+5+11/31+13+4+9/38+13+5+7/10+2+2+2 paragraph:167 heading:7 bullets:92+203+68",
        "background paragraph:146 table:2+8+3/12+7+20/9+9+29/2+9+32/6+12+27/4+17+26 paragraph:147 paragraph:167 paragraph:24",
        "trades paragraph:139 paragraph:157 heading:13 numbered:125+83+80+67+67 paragraph:5 code:165 paragraph:247 paragraph:155",
        "app heading:3 table:1+2+2+2/1+13+14+0/1+5+23+0/1+8+12+6/1+4+19+0/1+3+23+2/1+4+19+2/1+3+24+4/1+7+11+4/1+9+15+6 paragraph:70 heading:2 paragraph:89 table:2+5/5+38/4+23/2+22/4+33/2+28/2+22/4+33/2+34/4+44/6+24/2+23/18+41/5+51/2+17/14+32/4+33/6+12/3+12/4+35/2+22 heading:3 paragraph:122 heading:5 table:2+2/11+11/2+2/2+4/2+5/2+18/7+5/2+8 heading:5 paragraph:157",
        "elsewhere bullets:283+147+136+95+141",
        "commands paragraph:21 table:2+2/18+30/28+27/22+19/33+48/17+12/27+42/17+32/27+28/19+41/17+30/18+19/19+20/18+33/20+34/18+42/21+43/19+6/20+16/21+20/29+38/21+19/18+21/23+16/19+22/20+25/21+16/18+21/28+28/17+19/21+17/19+17/19+47/19+23/19+22/17+15/22+21",
        "tips bullets:159+71+48+59+42+77+46+35+80+76",
        "privacy bullets:220+33+66+38+77+127",
        "troubleshooting bullets:84+107+152+80+80+104+125+49+65+43+41+84+53",
        "glossary table:2+2/4+23/2+28/2+22/2+23/2+25/3+21/3+19/4+24/2+29/2+38/4+21/2+22/4+24/2+22/2+23/4+22",
    ]
}
