# Reviews: the loop, the MCP server and the CLI

Built by workstream W6. Contracts are in `review/base.py` and `docs/contracts.md`.

## How a review runs

A review is an iterative, evidence-driven loop, not a pipeline (`review/loop.py`):

1. **Frame.** The framer reads the target with read-only tools, snapshots it (hashes and
   citations) and maps it into claims. Each claim cites a source or is marked inferred; only
   the user declares intent. The understanding gate (`review/gate.py`) then decides what the
   review may do. If the intent or a key fact is missing and no tool found it, the loop does
   not guess: it asks **one clarifying question** and stops with `needs_context`.
2. **Hypothesize.** Generators propose blind spots, hidden assumptions, contradictions,
   failure modes and unknowns, each with its stake: pack checks for the matched domains
   (`review/packs.py`) and open reasoning by the model (`review/steps.py`). Open reasoning
   sees the pack checks proposed in the same iteration, so it does not raise their concerns
   again in its own words, and it keeps 3 of an iteration's 8 places for its own,
   target-specific hypotheses (pack checks cut by the cap come back next iteration). It is
   also asked to raise an *unknown* when a consequential choice (an architecture change, a
   threshold, a sizing or exit rule, a data source) has no stated reason: what it was meant
   to achieve is worth asking even when nothing looks broken. It is shown the questions you
   already answered about this target (thumbs up, thumbs down, Dismiss with its reason) and
   told not to raise them again in new words unless what they rest on changed. Checks the
   model said do not apply are not offered to it again, and checks it already picked (cut by
   the cap) are proposed later without asking it again.
3. **Investigate.** Open hypotheses are investigated **most consequential first** with the
   toolbox (`review/tools.py`): connectors and tested calculations, every call metered and
   logged. Evidence summaries are written by code, and each successful call carries a
   verification that names it. To keep each planning call small, only a shortlist of
   calculations is shown with its input schema (the ones the pack check names, the ones
   already tried for that hypothesis, and the 12 closest matches to it), the next 24
   closest by name and summary, and the rest by name only, grouped by module; a call that
   fails on its inputs gets the schema next time.
   The planner is shown the shape of everything already read (see
   [What the model sees of what it read](#what-the-model-sees-of-what-it-read)), so it can
   ask for the exact parts it needs and take a calculation's data straight from a read
   instead of typing numbers.
4. **Test and revise.** The evaluator marks each hypothesis supported, refuted, unresolved or
   still open. The driver accepts *supported* or *refuted* only when the verdict cites
   evidence a tool produced; otherwise the hypothesis is investigated again or left
   unresolved. Settled hypotheses become **findings**, and whether a finding is true is never
   asked. A problem its tools established still gets one question, the judgement it leaves
   for the user (intended or not, acceptable or not, what changes), asked with the finding
   listed first under what was checked: a triggered pack check (its `[question]` in the pack
   file is the suggested pattern), and the review's own supported hypothesis about a
   contradiction, failure mode, hidden assumption or blind spot at medium stake or more. A
   low-stake one, a refuted one and a settled *unknown* are findings only. That question
   skips the self-answer gate, since no tool can make the judgement. Without it, the better
   a review understood its target, the fewer of its biggest problems reached you as a
   question.
5. **Stop.** When the budget (tool calls, seconds, dollars) is spent, when an iteration
   changes nothing material, or at an iteration cap. The reason is stored on the review.
   Investigation stops with a fifth of the seconds and dollars left, so the questions about
   what it could not settle can still be written. Every call is checked against the
   review's budget at its worst case (the full output room), so near the end of a small
   budget a call's output room is lowered to what is left (not below 4,096 tokens) rather
   than refused, and a refusal by the review's own budget ends the investigating but not
   the asking. Every investigating call (anything but `ask`, `sharpen`, `self_answer` and
   `clarify`) is checked against the budget less that fifth before it is made, so one
   concern's calls can no longer run past the line between checks (a review on 2026-12-09
   spent $4.66 of $5 investigating and could not afford its ask). An ask the budget
   refuses is tried again in halves, most severe concerns first, down to one concern at a
   time (a refused call costs nothing). A concern no ask can be afforded for still gets a
   plain question written without a model: its pack check's own question, or plain words
   around what its tools found, marked "Written without a model" in what was checked and
   in the review's note.
6. **Ask.** Only unresolved, consequential hypotheses and the problems its tools
   established (above) become questions, and each candidate
   passes the quality gates (`review/quality.py`): linkage, understanding, relevance,
   **priority**, materiality, **specificity**, grounding, untrusted text, numbers, novelty
   and **self-answerable**. A
   question its own tools could answer goes **back to investigation** instead of to you
   (the self-answer check sees the evidence the question rests on and an outline of
   everything the review read, so an answer already sitting in a read counts too). A pack
   check's missing tool facts send its question back only while its tools still find
   something: when the last look gathered nothing new, the model's check alone decides;
   after that second look only the questions sent back are written again, and the others
   are kept as they were. Each question carries one to three labels (edge case, logic flaw,
   assumption, data integrity, timing, risk, execution, process, missing context,
   alternative): a pack check's own label first, then the model's, and one from the
   hypothesis's kind when neither gave any. Its severity is the hypothesis's unless the
   evidence makes it differ, and a pack check's question is never shown below the check's
   severity.
   The question writer is shown what you told QuestionMe before and how you responded
   (see below), so questions build on your answers instead of asking again.
   The attention budget (`review/attention.py`) then keeps quick reviews to 3-5 questions
   and standard ones to 5-8; a critical, evidence-backed risk always surfaces, and one slot
   is kept for a constructive question.
7. **Respond and remember.** Responses are stored from the first question. Only your own
   taps change a question; anything an assistant sends is a proposal.

## The source check, before any model

A review that could not read part of what it reviews still finishes and still asks, so the
gap would be silent: a sign-in that expired, a key for the other environment, a server that
is down or a feed that stopped updating would leave whole parts unchecked while the result
looks complete. So before step 1, the source check (`review/sources.py`) tries what the
review needs, **with no model and at no cost**, and raises each gap as the review's
**first question**: "I couldn't read X (why), so Y went unchecked", with the fix in
*What would resolve it*.

- **What it reads.** The target's own reads, through the review's toolbox (so the framer
  reuses them and nothing is read or paid twice): a Mingstreet target's read plan, a folder's
  listing, a file, a repository, a web page (read, since listing a page reads nothing). A
  folder that lists nothing QuestionMe reads (empty, or only hidden, ignored or
  secret-looking files) is raised as having nothing to read, not as moved. A locator no connector reads is explained from the
  connectors as configured: not allowed (with the `questionme allow` value), a tool not on an
  MCP server's allowed list, an MCP server or a free data source not set up or turned off,
  or a source policy that keeps it from this review's model.
- **What counts.** Four kinds, each with its check id: `QM-SRC-UNREADABLE` (cannot be
  reached, timed out, rate-limited, a server error, or the item is gone),
  `QM-SRC-KEY` (sign-in expired, key not stored or refused), `QM-SRC-BLOCKED` (settings
  do not let QuestionMe read it, a website refused the page, or the computer refused to open
  the files: on a Mac, a folder such as Documents that the program running QuestionMe has no
  access to; the fix names the program and Full Disk Access) and `QM-SRC-STALE` (the source's own `STALE` warning, or
  daily Mingstreet data that missed a full trading session: a session counts once it closed
  6 hours before the read; 3 or more is high severity). Failures are sorted by
  `connectors/health.py` from the connector's own words, never from a server's untrusted
  error text. A safety refusal (a file that looks like it holds secrets), a scope you set and
  a wrong locator the model planned are never source problems.
- **When nothing of the target can be read**, the review stops there with status `failed`
  and a note, before any model is asked: the model would only be paid to say it has nothing
  to look at.
- **Halfway.** A failure that says the whole source refused the key marks it down for the
  rest of the review: later reads of it are not tried, and the gap is raised when the
  review finishes, with what it tried to read. A source that drops (it cannot be reached,
  times out, limits requests or answers a server error) is left alone for 15 seconds, then
  one read tries it again; a second drop waits 60 seconds, and a third keeps it out for the
  rest of the review. Each read that failed only because of a drop is tried once more when
  the source is back, never a third time. A drop the source came back from is not raised
  as a question (on 2026-12-09 Mingstreet stopped answering for 18 seconds, and every
  later Mingstreet read of that review used to be skipped).
- **Pages with a tool of their own.** Mingstreet answers a `get_feature` read of a page it
  reads with another tool with `USE_TOOL` and names the tool. When that tool is on
  QuestionMe's own read list and allowed in your settings, the page is read with it once,
  keeping the arguments it takes; the first read is logged with where it went. When the
  tool needs an argument the read did not have, the next plan is told to use it.
- **Asked once.** Each question has the fingerprint `source:<issue>:<source>` on its target.
  Still open: carried, not asked again. Answered: asked again only after a later review read
  the source without the same problem and it then came back (`Review.sources_read`). An open one whose source
  reads fine again is marked stale, so it reads as possibly settled; only your tap closes it.
- **Trade sources.** The scheduled trade check (`brokers/job.py`, also model-free) raises a
  trade source whose read failed the same way, on its own target `trade-source:<name>`, with
  the broker's own fix when QuestionMe recognises it (a Webull paper key used on a live
  source, or the other way round). Its "read fine since" is the trades database's last good
  read of that source.
- **Where it shows.** First in every question list (the web page, the Mac app's Questions,
  `questionme questions`, the digest within its group and notifications), with a chip naming
  the kind (*Source key or sign-in*), and on the review: `source_problems` in
  `questionme reviews <id> --json` and the MCP `get_review`, a *Sources it could not use*
  list on its web page, and the note on its Watching row ("Incomplete: …"). Turn it off for
  an engine with `EngineConfig.check_sources=False` (replays do, since they read saved
  copies).

## What the model sees of what it read

A model step only understands what fits in its prompt, and a fetched record is often far
wider than that. Code decides what is shown (`review/tools.py`, `review/steps.py`):

- **Folded, not cut.** A record too wide for its window is shown with its deepest parts
  folded first, each fold saying what it hides (`{12 keys: ev, evUsd, pop, ...}`,
  `[40 items]`), and the smallest folds opened again while room is left. A record with too
  many fields to list even folded shows its first fields and then the names of the rest.
  A cut in the middle of a JSON record used to hide every field after the first 1,500
  characters.
- **An outline of every read.** The investigation planner sees each read's key outline
  (paths only, `data.items[*].eg.evUsd`), even for fields the excerpt folded.
- **Focused reads.** A fetch may name up to 8 paths (`"focus": ["data.items[*].eg"]`); the
  evidence then keeps exactly those parts, up to 3,000 characters, and says which paths it
  kept and which it did not (past the eighth). A path that is not in the data is named as
  such, not silently empty; under `[*]`, an item without the field shows `null` beside the
  others' values.
- **Data references for calculations.** A calculation input may be
  `{"from": "<read or evidence id>", "path": "data.results.bars[*].c", "as": "returns"}`
  instead of typed numbers: code reads the values from the full fetched item (or an earlier
  calculation's result) and can turn a price series into `values`, `returns`,
  `log_returns` or `diff`. The evidence notes what was read and how many values. A
  reference to something not yet read is refused with "fetch it first", so a series is
  never typed by hand from a cut excerpt.
- **How old the data is.** Each reading shows when its data is from (`data_as_of`) and how
  old it already was when it was read (`age_when_read`, such as "9 days 4 h"), worked out
  by code because a model cannot tell the present date. The steps that propose, plan,
  judge and ask are told that data describes its own moment, not the present, and that
  data older than the decision needed is a problem in itself. A source's own `as_of`,
  `warnings` (such as a `STALE_SOURCE` flag) and `limitations` are never folded away. A
  replay dates its reads at the replayed moment, so ages there are the ages then.
- **No repeats.** Evidence shown once in a prompt is not shown again for the next
  hypothesis; it says "same content as shown above".
- **One read per item.** Asking again for something this review already read (the same
  locator, MCP arguments in any order) hands back the copy in hand: nothing is read again,
  no tool call is counted, and every part of the review sees the same data. The log marks
  it "already read; copy reused", and its evidence names when it was first read. A listing
  is reused the same way when the first one went at least as far.
- **A target's own name.** A plan may name a Mingstreet target itself
  (`mingstreet:position/AMD`). Fetching the name reads the target's main read (a position's
  book exposure, a top pick's entry, a stock, a feature or the engines comparison), and
  listing it gives every read it stands for. The log shows the name asked for.
- **Locators that work.** The tool list shows how each source's locators look
  (`edgar:submissions/AAPL`, `fred:DGS10`, `mcp:mingstreet/<tool>?<argument>=<value>`), and
  a locator nothing can read gets the same list in its error, so the next plan can fix it.
- **Code sees the real field names.** Data handed to a calculation the review wrote itself by
  reference arrives as the values at its path, with the key names the read's outline
  shows. When the code still looks up a key or an item that is not there, its error says
  whether that key is anywhere in the inputs, the names closest to it (`moves` → `move_pct`)
  and the outline of what the code was given (keys and list lengths, never values). The
  error is evidence for that concern, so the next plan for it uses the real names.
- **The map and the topic, per concern.** Planning and judging one concern are shown the
  claims of the target's map that share the most words with it (up to 8, each with the
  source it cites). Judging and asking are also shown up to 3 bullets of the packs' cited
  knowledge on its topic: a pack check's own notes, or for the model's own concern the
  notes of its domains that share enough rare words with it for both their lengths (a
  loose match on words such as "trade", "rule" or "day" shows nothing). A note scoring
  under a third of the best one is left out, and a long note is cut at a sentence with its
  citation kept. They are marked as general knowledge, not evidence about the target, and
  their numbers may not be copied.
- **Known failure modes from every domain.** Open reasoning is shown up to 40 pack checks
  as known failure modes, taken in turn from each switched-on domain, most severe first,
  leaving out the ones already proposed, picked and waiting their turn, or judged not to
  apply. It is also shown every hypothesis already proposed (each statement whole) and the
  findings so far, so it does not propose one again. A domain name the model
  writes a little differently ("probability", "execution", "Market regime") still counts;
  an ambiguous one ("data") is dropped and logged, never guessed.
- **Counts and JSON numbers in facts.** A pack fact that counts things (`int`) is accepted
  when the model lists the items and every one is in the evidence; the count is the number
  of distinct items, so a count need not be written in the source. A number quoted from
  compact JSON (`"evUsd":-13`) is recognised as a number. A quote is matched forgiving
  only spacing after a colon or comma and the quote marks around it, so a quote of
  compact JSON that starts inside a key's quote marks still counts. The same evidence is
  not read again for the same facts.
- **Numbers a question may show.** A question may quote a value exactly as a read it cites
  shows it, anywhere in that read (not only the excerpt kept of it), or a tested
  calculation's output; never rounded or converted (0.426 is not 43%). A source's
  `"paths":2000` is a count, not a year, so "2,000 paths" may be quoted.
- **Data a question may show.** The ask step lists the reads and calculations a picture may
  use with their shape; a record read again for another concern names the first read
  instead of repeating its shape.

## Specific questions

A question is only quick to act on when it says exactly what is involved and what could go
wrong. The ask step is told to name the models, trades, rules, engines, files, fields, dates
and sources as the evidence names them, to show a long list as a table, and to say in "why
it matters" what the problem could cause. Code then checks every question:

- It points at a group without naming its members ("several models", "some of the trades",
  "at least four grade models").
- Its "why it matters" is too short to say what the problem would cause.

A question with either problem goes back to the model once (the `sharpen` step), along with
the evidence it cites. The rewrite is kept only if it is more specific than the original, and
it then passes every later gate, numbers included. A rewrite that a later gate would drop
(a number no calculation produced, copied fetched text) is refused and the original kept,
so sharpening never costs a question. If no better wording comes back, the
question is kept as written and the problem is noted in the review's transparency log. A
review rewrites at most 6 questions, and none once its budget is spent. A question may name
a count or value in its text when it is exactly an output of a tested calculation the
question cites ("the 9 grade models behind 47 trades"); any other number needs a figure.

## How you answered before shapes the questions

Memory decides *whether* a concern is asked again (see [memory.md](memory.md)). Your
responses also shape *how* the next questions are written. The steps that write questions
(ask, the sharpen rewrite and the clarifying question) are shown:

- **What you told QuestionMe about this target**: your answers and notes, newest first, so
  a question builds on them ("You said fills come from the broker; ...") instead of asking
  again.
- **Questions you valued**: ones you marked "!", tagged `changed_my_decision`, or marked
  thumbs down (the question found something to fix). For this target their wording is
  shown; across all your targets only what they have in common, as counts (kinds, formats,
  how many showed numbers, labels), so nothing read for another target reaches this
  review's prompts.
- **Why you dismissed questions**: your own reasons from any target, with the dismissed
  question when it was about this target. A dismissal you later reopened does not count.
- **Your own guidance**, if you write some under `question_style` in `settings.json` (up to
  20 short lines, each at most 300 characters):

```json
{
  "question_style": [
    "Name the models, trades and numbers involved, and say what the problem could cause.",
    "When a design choice has no stated reason, ask what it was meant to achieve."
  ]
}
```

Only your own taps count; a proposal from Claude teaches nothing until you accept it. This
shapes wording, detail and emphasis only: the rules on evidence and numbers, the quality
gates and your priorities still apply to every question.

## Your priorities

What counts as severe depends on who is asking. For a trading system's owner, anything that
touches its data, its engines' trade decisions or its budget is high; someone else may care
most about something different. List what matters most to you under `priorities` in
`settings.json` (in the data folder):

```json
{
  "priorities": [
    {
      "name": "Data",
      "about": "Data that feeds the engines' decisions; a data problem should reach me early.",
      "domains": ["data_systems_integrity"],
      "categories": ["data_integrity"],
      "min_severity": "high"
    },
    {
      "name": "Trade decisions",
      "about": "Anything that changes what an engine buys, sells, sizes or exits.",
      "keywords": ["engine", "trade", "position", "sizing", "take-profit", "stop"],
      "min_severity": "high"
    },
    {
      "name": "Budget",
      "keywords": ["cost", "budget", "spend"],
      "min_severity": "high"
    }
  ]
}
```

Each priority is recognised by any of its `domains`, question `categories` or `keywords`
(whole words, ignoring case, plurals included). The model is told your priorities when it
proposes hypotheses and writes questions, and code applies them:

- A concern that touches a priority is raised by one severity step: low to medium, or
  medium to high. It is never raised past its priority's `min_severity`, and never to
  critical (a critical question always shows past the attention limit, so only the review's
  own judgement makes one). A hypothesis raised this way is investigated sooner, and its
  question starts from that severity without being raised again.
- A question lists the priorities it touches, so you can see why it has that severity, and
  any raise is written to the review's transparency log.
- A priority never lowers a severity. It never raises an `info` question either, because
  that question's answer would change nothing.

With no priorities set, severity is whatever the review judged.

## Your thresholds

A pack check fires when a fact crosses a number, such as buybacks over 20% of free cash
flow. Most of those numbers are judgement calls, and each check's basis says why it was
chosen; [thresholds.md](thresholds.md) lists all of them. If one does not fit how you work,
set your own:

```sh
questionme thresholds show FIN-FA-002          # what fires, the basis, an example
questionme thresholds set FIN-FA-002 buyback_share_of_fcf 0.3
questionme thresholds list --changed
questionme thresholds reset FIN-FA-002         # back to the pack's value
```

The values live in `settings.json` under `thresholds` (by check id, then key). A review
uses them from its next run, and a question or finding from that check ends with
"(Your threshold: buyback_share_of_fcf 0.3 instead of 0.2.)" so you always know which line
it used. A setting that no check has any more (a pack update renamed it) is skipped and
flagged by `questionme doctor`. The PR check reads the same map from `[packs.thresholds]`
in its config ([pr-check.md](pr-check.md)).

A check that never fits your work can be turned off instead, alone or with its whole pack:
`questionme packs off FIN-FA-002` (or `questionme packs off fundamentals`). Packs of your
own, and edited copies of the built-in ones, join with `questionme packs add-folder`
([packs.md](packs.md#turning-packs-on-or-off-and-packs-of-your-own)).

## What a review covers, and a preview before it starts

**Scope.** You decide which topics and files a review may look at. For one review:

```sh
questionme review ./engine --domain backtesting --domain 4    # only these topics
questionme review ./engine --skip-domain valuation            # never this topic
questionme review ./engine --skip "tests/*" --skip "*.ipynb"  # never read these files
questionme review ./engine --only "src/*"                     # read only these files
```

A topic is named by its slug (`quant_backtesting`), its number in the roadmap's domain
table (`3`; core reasoning is `0`) or its pack id (`backtesting`). File patterns are
shell-style and match a file's path inside the target; `*` also crosses folders, and a
pattern without a `/` (`node_modules`, `*.ipynb`) matches at any depth, as in a
`.gitignore`. They apply to folders, git repositories and GitHub; a diff or pull request is
read as one item. In Claude, `review_target` takes the same as `domains`, `skip_domains`,
`only_files` and `skip_files`.

For every review, scheduled ones included:

```sh
questionme settings set skip-domains "valuation, 13"
questionme settings set skip-files "node_modules, *.ipynb, data/raw/*"
```

The code enforces both. Topics are narrowed right after the target is mapped, before the
exam gate, so a topic you left out is never questioned and the coverage line says "Left out
as you asked", never "not inspected". Files outside the scope are never listed or read: the
connectors refuse them, as they refuse a source a source policy keeps from the model, so
they cannot reach a prompt. The review's own scope is stored on it (`questionme reviews <id>`
shows it); your standing skips are added when it runs.

**Preview.** Before a review you start from the command line, QuestionMe shows what it is
about to do and asks before it runs:

```
About to review engine (file:/Users/you/code/engine)
  depth: standard, 5 to 8 questions
  topics it may question: 9 whose exams your model passed; 21 more once their exams are passed (`questionme exams run`)
  never reads files matching: tests/*
  reads: the target through files; free public data: fred, treasury, bls, cftc, finra, fedreg; tested calculations and its own short calculations in the sandbox
  looks things up at: api.stlouisfed.org, ...
  model: anthropic claude-opus-5-5
  estimated cost: more than this review's $2.00 cap (typical use for a review at your model's price), so it will likely stop at $2.00 with some concerns left unchecked; $3.40 of $50.00 spent this month
Start it? (`--yes` skips this; `questionme settings set preview off` stops asking) [Y/n]
```

The estimate is the spread of your last reviews of the same depth once there are three,
and before that a typical review's token use at your model's price, thinking included.
When even the low end is above the cap, it says the review will likely stop at the cap. It can be wrong; the
cap beside it cannot, because the code stops the review there (see [costs.md](costs.md)).
`--yes` skips the question once, `questionme settings set preview off` always, and nothing
is asked when no one is at the terminal (`--json`, scripts). In Claude, `review_target`
returns the same preview with the review id, and `preview_only` returns it without
starting anything. Scheduled reviews have no preview; the spend caps limit them.

## The coverage line

Every review ends with a coverage line: domains questioned, checked with nothing material,
and not inspected or not finished. A domain is not inspected when the model has not passed
its exam, and not finished when the review stopped (budget or iteration cap) with one of its
material hypotheses still open or a pack check that applies to it never proposed, so it
never reads "checked, nothing material" on a partial look.

## Rules the code enforces

| Rule | Where |
| --- | --- |
| Never ask what the tools can answer | self-answerable gate; pack facts marked `source = "tool"` send the review back to investigation |
| Settled only by tools | `ReviewLoop._apply_verdict` requires cited evidence with a verification |
| Code computes every number | questions with numbers not from a figure, the user's own words, a cited source or an output of a tested calculation the question cites are dropped; figures are filled from calculation outputs by code; numbers from code the review wrote itself appear only as figures, charts and findings labelled "computed ad hoc" (`docs/calc.md`) |
| Untrusted text is data | fetched text is wrapped in `<untrusted_data>` blocks; questions with instruction-like or long copied text are dropped |
| Read-only | the toolbox refuses connectors with write-like methods |
| Only exam-passed domains | `ExamPolicy` switches on domains with a passed exam for the model |
| Spend caps | `BudgetMeter` refuses calls once the review's budget is spent |
| Questions name what is involved | the specificity gate sends a question that points at a group ("several models", "at least four trades") or does not say what it could cause back to the model once to name the members and the effect; a rewrite is kept only if it is more specific, at most 6 per review |
| Your priorities raise by one step | the priority gate raises a question touching one of your `priorities` by one severity step, up to its `min_severity` and never past high (never lowers); `config/priorities.py` |
| A failed step is never "nothing found" | a model step that errors, refuses, fills its context window or never validates is named in the review's `error` ("Incomplete: ..."), with any concern left without a question; a failed concern-proposing step leaves the review's domains not finished; with nothing to show, the review is `failed` (so a schedule reports it, and a failed weekly deep review does not count as that week's), and a scheduled digest also reports a finished review with a failed step |
| One bad answer does not lose every question | all questions are written in one call, so a failed call is tried again in halves and a concern the model skipped (or wrote blank or invalid) is asked once more on its own, at most 4 extra calls (`ASK_RETRIES`); a question about something no tool verified gets the concern as its labelled premise when the model leaves it out |

## What a review did

Every run writes its log to `<data folder>/review-logs/<review id>.json`, and every model
call is a cost record. Both can be read, in the interface language:

```sh
questionme reviews rev_... --log          # text
questionme reviews rev_... --log --json   # the same as data
```

`get_review` in Claude takes `include_log`, and the review page of `questionme open` folds
the log under "What this review did". The log shows every tool call (what it read, with the
connector and locator, or computed, whether it worked and how long it took), the sources
used, every model call (step, model, tokens, cost), the understanding gate's state and
reasons, why each candidate question was kept, reworked or dropped, the questions the
attention budget held back, and what could not be answered, written or presented. Text from
the target is cut and cleaned before it is shown. A review that has not run, or ran in
another data folder, says it has no log.

Each review also keeps a copy of everything it read (secrets removed, in `blobs/`), and its
log records the hash of each read. `questionme replay rev_...` runs the review again on
exactly those copies, with today's model and packs, and shows its questions next to the
original's; see [replay.md](replay.md#your-own-past-reviews).

## MCP server (main interface)

`questionme setup` adds it to Claude Code (for every project) and to the Claude desktop
app, pointed at the exact install you ran setup from. By hand:

```
claude mcp add --scope user questionme -- /absolute/path/to/questionme mcp
```

| Tool | What it does |
| --- | --- |
| `review_target` | Queues a review and returns its id at once, with its preview (scope, what it may read, models, estimated cost); it runs in the background. `preview_only` previews without starting; `domains`, `skip_domains`, `only_files` and `skip_files` set its scope |
| `question_decision` | Records a decision you are about to make and queues a quick review of it |
| `list_questions` | Questions, most severe first, plus the review's status, findings and coverage |
| `get_review` | One review in full; `include_log` adds what it did (tool calls, model calls, why each question was kept) |
| `show_question` | One question with its picture (chart, table, timeline...) as an image, its text version, a page you can open, and where it points (files with line numbers, pages, data series); see [question-formats.md](question-formats.md) |
| `respond` | Records a **proposal** (Claude cannot tap for you); where the app can show a form, it asks you to confirm in one click, which makes it your own response |
| `cancel_review` | Stops a queued or running review |
| `log_problem` | Records a problem you hit and suggests earlier questions that may have named it; see [memory.md](memory.md#problems) |
| `list_problems` | Logged problems, newest first, and whether an earlier question named each one |

Every question these tools return carries `where` (each place it points at: kind, label,
link, local `path:line`, lines, revision, why it is listed and an `editor_url`) and, when
a pack check raised it, `check` (id and title). See
[question-formats.md](question-formats.md#where-a-question-points).

**Answering from Claude.** Tell Claude your answer ("thumbs up on the second one"). Claude
can only propose it, so the server asks you directly: the app shows a small form with the
question and your answer, and your click makes it your own response (tagged
`confirmed_in_app`). The model cannot fill the form in. An app that cannot show forms gets a
proposal back, which you accept on the page (`questionme open`) or with
`questionme respond --accept all`.

Reviews run in the background because Claude apps can cut off a tool call that runs past
about a minute. On the first tool call after the server starts, it picks up what a stopped
server left behind: queued reviews run, and a review left running past its time budget (plus
five minutes) is marked failed so it can be started again.

## An optional hook in Claude Code

Off by default. `questionme hook on` adds one `Stop` hook to Claude Code's user settings
(`~/.claude/settings.json`, or `$CLAUDE_CONFIG_DIR/settings.json`; nothing else in the file
changes, and a file that does not parse is left alone). From the next Claude Code session,
when Claude finishes a turn in a git repository, the hook looks at what changed: uncommitted
changes and commits not pushed to the upstream branch yet. If a changed file is engine or
data code, it asks Claude to call `review_target` on those files, show you the preview
(scope, models, estimated cost) and the review id; the questions arrive in the same session
with `list_questions`. The same change is raised once; a further edit raises it again.

```
questionme hook on [--repo PATH]   # every repository, or only these
questionme hook status [--json]
questionme hook off                # removes it from Claude Code's settings too
```

"Engine or data code" is `claude_hook.paths` in settings.json, matched against the file's
path in the repository (by default names with engine, backtest, strategy, signal, pricing,
portfolio, position, risk, data, pipeline, etl or ingest in them, and `.sql` files), minus
`claude_hook.skip` (docs, text, lock files and images). The hook runs only git and hashes
the changed files; it calls no model, and any error leaves Claude's turn alone. File names
reach Claude cleaned and quoted, with a note to treat them as names only. Each review it
asks for stays within your spend limits like any other.

## CLI

```
questionme review <target> [--kind engine] [--intent ...] [--angle ...] [--depth quick] [--tag backtest]
                  [--domain T] [--skip-domain T] [--only PATTERN] [--skip PATTERN] [--yes] [--background] [--json]
questionme reviews [<review id>] [--cancel] [--log]
questionme questions [--review <id>] [--status all] [--json]   # numbered
questionme respond <number | question id | part of an id> up|down|good|dismiss|defer|answer|reopen [--note ...] [--reason ...]
questionme respond --accept <response id | all>  # accept proposals Claude made
questionme open                                  # the page with tap buttons
questionme mcp
questionme hook on|off|status                    # the optional Claude Code hook
```

## Targets

A target can be named the way people write it; it is stored in the form the connectors read.
A local path becomes `file:/abs/path` (or `git:/abs/path` for a git checkout), a GitHub URL or
`owner/repo` becomes `github:owner/repo` (with `/pull/N` for a pull request), and `mcp:...`,
a site preset's own locators and other web URLs are kept as given.

A review that reads nothing of a target it should be able to read (every read failed, was
refused or was too large) says so: its result starts "Incomplete: it could not read the target itself", on its
page, in the Reviews list and on its row in the Mac app, and with no question to show it is
marked failed.

## Plugging in the other workstreams

The loop depends only on the protocols in `*/base.py`. `review/engine.py` builds an engine
from an `EngineConfig`:

| Piece | Comes from | Until it lands |
| --- | --- | --- |
| `provider`, `model` | W2 model layer and settings | tests use a scripted mock provider |
| `connectors` | W4 (git, GitHub, files, web, MCP client), W5 (free data) | tests use a fake MCP connector |
| `packs` | W7 `load_packs()` | tests use two fake packs shaped like W7's checks |
| `calc`, `sandbox` | W5 `CalcRegistry` and runner | tests use two fake tested functions |

The MCP server and CLI get their engine from a factory: `service.set_engine_factory(...)`,
or `QUESTIONME_ENGINE_FACTORY=module:function` (for example in the private repo). Otherwise,
once `questionme setup` has saved a model, the default factory
(`review.engine.default_engine_factory`) is used. It builds:

- the review model from settings (`step_models["review"]`, else `default_model`), and a
  model of its own for each step settings name (`step_models["review:<step>"]`, set with
  `questionme models set`), all called through the model layer's `ModelClient`, so the
  user's spend caps and source policies apply to every review call and each call writes
  exactly one cost record. A domain is switched on only when every model the review uses
  has passed its exam, and a source is read only when every one of those models may see
  it, because what one step reads reaches later steps' prompts;
- the connectors the user allowed in `settings.connectors` (W4's `build_registry`), plus
  the free-data sources (FRED, Treasury, BLS and the others; SEC EDGAR once the SEC contact
  is set; any listed in `free_data.disabled` left out), all read-only;
- W5's calculation registry and sandbox, and W7's packs once W7's loader is installed.

Each prompt is sent with the sources it may carry: every connector that returned something
in this review, and each locator it read (without arguments). A `never` policy on a source
refuses the call (the step fails; a review whose target is forbidden fails with that
reason). A user spend cap stops the review the same way its own budget does: it stops with
reason `budget` and keeps what it found. Until a model is saved, `review` explains that a
model provider must be set up first.
