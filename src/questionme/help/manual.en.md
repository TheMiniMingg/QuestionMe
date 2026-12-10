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
