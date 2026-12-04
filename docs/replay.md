# Replay

Replay answers QuestionMe's main success test: would a question have surfaced the problem
before you hit it? It rebuilds what a target looked like at a past moment, using only data
that existed then, runs an ordinary review on that view, and scores the questions against
what actually happened later. It can also run one of your own past reviews again on exactly
what it read ([below](#your-own-past-reviews)). Code lives in `src/questionme/replay/`.

```text
case (moment, decision, context)          answer key (what happened, what to ask)
        |                                              |
        v                                              |
  run_replay ── point-in-time reads ── source           |
        |        (rules, leak scan)                    |
        v                                              v
  questions shown ───────────────────────────────> score_case ──> report
```

## A case has two halves

`ReplayInput` is what the review may see: the moment (`as_of`, timezone-aware), the target's
name, the decision under review, context facts (each with when it was known) and the reads to
start from. `AnswerKey` is what it must never see: what happened, when it surfaced, the
problems a good review names and, for controls, the questions it should not ask.
`run_replay` accepts only a `ReplayInput`; passing a whole `ReplayCase` raises, so the answer
key cannot reach a prompt by mistake.

Context facts known after the moment are held back and listed in the result
(`held_back_context`).

`ReplayInput.day_tz` names the time zone the sources' bare dates are days of
(`America/New_York` for a US market source; `UTC` by default). An evening moment in New York
is already the next day in UTC, so with the wrong zone the next New York day's rows would pass
as the moment's own day. The moment's own day, `clip_day`, `clip_until`, `day_ends`, the leak
scan and the context facts all follow it, and a time written without a zone is read in it. A fact read today about an earlier state counts as known today: rebuild
it with a point-in-time read instead.

## Point-in-time reads

Every connector given to a replay is wrapped in a `PointInTimeConnector` for the moment. It
answers a read only through an `AsOfRule`:

| Part of a rule | What it does |
| --- | --- |
| `source`, `when` | Which reads it covers: a locator without arguments (`mcp:mingstreet/get_journal`) or a prefix ending in `/` or `:`, narrowed by argument values (`{"dataset": "runs"}`). The most specific rule wins. |
| `provenance` | `dated` (the source answered for the past moment: a daily archive), `rebuilt` (a current file filtered down to what existed then) or `static` (reference content). |
| `args` | Rewrites the call: `clip_day()` asks for the moment's day by default and refuses a later day; `clip_until()` ends a history window at the moment; `refuse_args(...)` refuses arguments that read later state. |
| `transform` | Filters the payload: `keep_rows(path, *date_keys, day_ends=False)` keeps rows dated at or before the moment (rows with no date are dropped; with `day_ends`, a daily row counts as known only once its day is over, so the moment's unfinished day is left out; an empty `path` filters a payload that is itself the list), `only_keys(path, *keys)` keeps an allowlist of fields, `drop_keys(*keys)` removes fields, `chain(...)` combines them. Write your own for anything else, such as moving trades that closed later back to open. A transform that cannot place an answer in time raises `NotAsOfError`, which refuses the read. |
| `future_keys` | Keys whose dates point forward by nature (an option's expiry, a scheduled report). The leak scan skips them. |

Then, for every item:

1. **No rule, no read.** A read no rule covers is refused with a reason the review can see,
   and the source is never called. Live quotes and health pages cannot be rebuilt.
2. **A dated answer must be from before the moment.** If the archive runs past it (the
   moment's own day), it is used only when the rule filters it, and then counts as rebuilt.
   The filter must be able to place every row in time: if a shape of the answer carries no
   times (a search result, say), the transform should refuse it.
3. **The leak scan fails closed.** After the rule runs, any date later than the moment left
   anywhere in the payload or its title (values, keys, inside longer strings; ISO, US short
   or month-name dates such as `Jan 29, 2026`) refuses the whole item. The report says where
   it was; the review is only told that the read was refused, never the later value. A bare date counts from the start of its
   day, so the moment's own day passes; drop same-day rows written later by their timestamps.
4. `generated_at` is removed, and a rebuilt item's own `as_of` becomes the moment.

What the scan cannot see is later state with no date on it, such as a mark or an outcome
field. That is why rules for current files should keep an allowlist of fields known at the
time (`only_keys`) rather than drop the ones they know about. Epoch numbers, compact digits
(`20260129`) and dates without a year are not read as dates either.

The case's own text (title, decision and visible context) is yours and is not scanned, since
it can rightly name forward dates such as an expiry. Write it as it stood at the moment.

## The rest of the review is closed off too

- **Only wrapped sources.** The engine gets the case document and the wrapped connectors,
  nothing else: no free-data sources, no web pages.
- **No memory.** Each replay runs in a new, empty store under the data folder's `replays/`
  folder (or `ReplaySetup.work_dir`), removed afterwards unless `keep_store` is set. Only
  passed exam results are copied in from `exams_from`, so the competence gate still applies.
- **The moment is stated.** The review's angle and the case document say to treat the moment
  as now and that later data is unavailable.
- **No model-written code unless you ask.** Model-written calculations are offered only when
  `ReplaySetup.sandbox` is set; such code could read the real clock.
- **Your priorities apply.** Pass `ReplaySetup.priorities` (your `settings.priorities`) and
  the replayed review is told your priorities and raises the severity of questions that
  touch them, as your real reviews do. Each `ReplayQuestion` lists the priorities it touches.

Two things a replay cannot close off, so reports should be read with them in mind:

- **What the model learned in training.** A model trained after the moment may know how a
  public market event turned out. Judge mainly on problems inside your own projects, which a
  model cannot have read about, and mark each case's leakage risk.
- **Knowledge written into packs after the moment.** Packs are general finance knowledge,
  but they are written today. `ReplayRun.pack_refs` names the packs behind each run's
  questions.

## Your own past reviews

Every review keeps a copy of each item it reads (secrets removed, deduplicated, in the data
folder's `blobs/`), and its log (`review-logs/<id>.json`) records the hash of every read and
what every listing returned. That makes any of your own reviews replayable exactly:

```sh
questionme replay rev_...          # asks first; --yes skips, --json prints the result
questionme replay rev_... --keep   # keep the replay's store under replays/ to look at
```

The replay serves the copies, and only those: each read the original made gets the copy of
what it got (a locator read twice is answered in the same order), and anything else is
refused and listed, so the replay can never see newer data. It runs in its own store under
`replays/` (removed afterwards unless `--keep`), so its questions never join yours, and its
model calls count toward your spend limits like any review. The model, packs, calculations
and settings are today's, so a replay shows what QuestionMe would ask now about what that
review saw; memory of earlier reviews is left out, and the target's stated purpose is the
current one. Reviews from before copies were kept, and reviews whose copies you deleted
(`questionme delete`), cannot be replayed; the command says which.

In code: `replay_review(store, review_id, config)` in `questionme.replay.saved`, where
`config` is an `EngineConfig` (`settings_engine_config(store, settings)` builds the one your
settings describe).

## Running one

```python
from questionme.replay import ReplayInput, ReplaySetup, run_replay

setup = ReplaySetup(
    provider=provider,  # MockProvider() for an offline dry run
    model="your-model",
    connectors=[mingstreet_connector],  # live, or a RecordedConnector
    rules=MY_RULES,
    packs=load_packs(),
    exams_from=user_store,  # copy passed exams; the gate still applies
)
run = await run_replay(case.input, setup)
```

`ReplayRun` lists the questions shown, every read served (with its provenance), every read
refused and why, the context held back, tool calls and cost. Pass `gateway` and
`provider_kind` to run real models through the model layer, so your spend caps apply.

## Recording, then replaying offline

Wrap the live connector in `RecordingConnector` *inside* the point-in-time wrapper, run the
reads, and save `recording.bundle()` with `RecordedBundle.save(path)`. Serve it later with
`RecordedConnector(RecordedBundle.load(path))` under the same rules. The bundle keeps the raw
answers, so the current rules filter it again on every replay. A bundle holds real data:
keep it in a private place (the public repo's data-file guard refuses one). A bundle file may
start with `#` comment lines.

## Scoring

`score_case(case, run)` matches questions to the answer key:

- **Hit**: a question names an expected problem. `TermMatcher` matches on the key's
  `match_terms`, or on enough of the problem's significant words, and marks the match as
  automatic. `Judgements` (the user's verdicts) override it.
- **Caught before**: a hit on a replay case whose problem surfaced after the moment.
  **Lead time** is the gap in days.
- **False positive**: on a control, a question naming something in `should_not_ask`.
- **Burden**: questions shown against cases caught.

Labels decide how a case counts: `confirmed` cases are positives, `rejected` cases become
extra controls (naming their problem is a false positive), `unlabelled` cases are scored but
reported apart as provisional, and `dropped` cases are skipped. `render_report` gives counts,
not percentages, as the roadmap asks until the set is large.

Mingstreet's own rules, cases and recorded bundles live in the private companion repository.
