# Exams

Each pack's `exam/spec.toml` lists item families (see [packs.md](packs.md#exams)). This
page covers the code that turns a family into fresh items, grades answers, and runs an
exam against a model. It lives in `src/questionme/exams/`.

## Rules

- **Code computes every number.** A numeric answer key must be a `Computed` value, which
  only `GenContext.calc` produces: it runs a registered, tested function (W5's
  `questionme.calc`) through a sandbox runner and tags every number in the output with
  that run's `calc:` reference. A plain float is refused, and so is a number derived by
  hand from a computed one (arithmetic on a `Computed` returns a plain `float`). Each
  numeric key is checked against the output of the call it cites, and an input the call
  merely echoes back does not count.
- **The answer check is the one the spec names.** For `answer_check = "calc:<capability>"`
  every item must call at least one function that `calc.capabilities.functions_for`
  lists for that capability. `rubric:<name>` families are graded on choices and flags.
- **Fresh and reproducible.** Each run gets new numbers from its seed; the same seed gives
  the same prompts and answer keys. The `calc:` references are provenance for each run's
  calculations, so they differ between runs. Generators draw randomness only from `ctx.rng` or `ctx.np_rng`.
- **Held-out items stay private.** They live in the private repo and are passed to
  `run_exam(..., items=...)`, which marks the result `held_out`.

## Writing a generator

One module per pack, `src/questionme/exams/generators/<pack_id>.py`. Modules there are
imported automatically (names starting with `_` are helpers); a private package can add
generators through the `questionme.exams` entry-point group.

```python
from questionme.exams import ExamGenerationError, GenContext, ItemDraft, flag, generator, number


@generator("PR-EX-02")
def drawdown_limit(ctx: GenContext) -> ItemDraft:
    equity = [100.0]
    for _ in range(250):
        equity.append(round(equity[-1] * (1 + ctx.rng.gauss(0.0004, 0.012)), 4))
    limit = round(ctx.rng.uniform(0.08, 0.2), 2)
    out = ctx.calc("risk.drawdown", {"values": equity})
    if abs(out["max_drawdown"] - limit) <= 0.01 * limit:
        # A number right within its tolerance could fall either side of the limit.
        raise ExamGenerationError("drawdown too close to the limit; draw again")
    return ItemDraft(
        prompt=f"An account stops trading at a {limit:.0%} drawdown from its peak ...",
        data={"equity": equity},
        answers=[
            number(
                "max_drawdown",
                out["max_drawdown"],
                rel_tol=0.01,
                describe="largest peak-to-trough fall, as a positive decimal",
            ),
            flag(
                "limit_hit",
                out["max_drawdown"] >= limit,
                describe="true if the stop would have triggered",
            ),
        ],
    )
```

Answer kinds:

| Builder | Model returns | Graded as |
|---|---|---|
| `number(name, computed, rel_tol=, abs_tol=)` | a number (or numeric string; commas only as thousands separators; a typeset minus counts) | within tolerance; a key at or near zero needs `abs_tol` |
| `choice(name, value, options)` | one option (for options such as `"5"`, the number 5 counts) | case-insensitive match |
| `flag(name, value)` | `true`/`false` (or `"yes"`/`"no"`) | must match |
| `pick(name, values, options)` | a list of options | exact set |

An item is correct only when every key is right. Say units in `describe` ("as a decimal,
0.05 = 5%"). A generator that raises `ExamGenerationError` (for example, a degenerate
random draw the calculation rejects) is retried with a new draw, up to 20 times.

Every numeric key's line in the question ends with its band, for example "(Graded right
within 1% of the answer or 0.01, whichever is wider.)", so the model knows how far it may
round. When `abs_tol` is worked out from something the model has to compute (printing it
would give part of the answer away), the generator passes `abs_tol_note` and the band is
described in words instead ("or 2% of the largest key-rate DV01 in size").

`Pack.exam()` returns the exam once every family in the spec has a generator, and `None`
until then. `tests/exams/test_pack_exams.py` requires a generator for every family of every
shipped pack, and checks that every computed key grades as correct.

`rubric:` families (the core reasoning pack's) have no number to compute: their keys are
choices, flags and picks the generator knows from how it built the item. Most families
with a planted flaw leave it out of some items, so a model that flags a flaw every time
loses marks.

## Running an exam

```python
from questionme.exams import run_exam

run = await run_exam(pack.exam(), provider, "claude-...", seed=20261203)
run.result  # ExamResult: exact model version, score, pass/fail, cost record ids, answers
```

Each item goes to the model once at temperature 0 (where the model takes one; OpenAI's
reasoning models do not) with a JSON answer schema and 8,192 tokens of output room. Current
models think before they answer and the thinking counts against that room, so a reply cut
off at the limit is asked once more with twice the room (both calls are recorded). A reply
that still cannot be parsed grades as wrong; each answer keeps the model's stop reason, so a
reply cut off at the limit is told apart from a wrong one. The reply is read as one JSON
object (with surrounding prose or a fenced block allowed: when the text holds several, the
last one with any of the answer's keys counts, so a model that corrects itself is graded on
its final answer and an echoed data object is not taken for it; `NaN` and `Infinity` are
not numbers). If the run stops part-way (a provider error, a spend cap, or answers from more
than one model version), `ExamRunAborted.cost_records` still holds a record for every call
made and `ExamRunAborted.answers` every answer already paid for. `run_exam(...,
resume=answers)` re-grades those against the items rebuilt from the same seed and asks only
the rest. Held-out items are checked first: each must belong to one of
the pack's families and carry a well-formed answer key. Exams on a
real model run on the user's own machine with their own key; tests use the mock provider.

Each result keeps the model's answer to every item and its grade (`ExamResult.answers`:
the answer's graded keys, or the start of the reply when no answer could be read). The
items come back from the run's seed, so the run can be graded again later
(`questionme exams verify`, below). `questionme exams run` also records the server the
calls went to (`ExamResult.endpoint`). Runs from QuestionMe 0.2.0 and earlier kept neither.

**A stopped run resumes.** `questionme exams run` keeps each exam's answers in the data
folder (`exams/partial/`) after every question. If the run stops (a spend cap, the network,
Ctrl-C, the Mac app pausing it), the next `questionme exams run` of that exam on the same
model says how many answers it kept, leaves them out of the cost estimate, rebuilds the same
questions from the same seed and asks only the rest. Kept answers are dropped, never mixed
in, when the exam has changed since, when a different `--items` or `--seed` is asked for, or
when the model now answers as another version (that exam then starts again at once, after
one call). The kept file is removed only once the finished result is stored. Starting a run asks for a plain yes (Enter alone
does not start it), and when QuestionMe has no price for the model it says the cost is not
known.

**A readable report.** `questionme exams report [PACK...] [--out FOLDER]` writes, for each
review model, an `index.md` with each exam's score and one page per exam: the score by
question type, then every question exactly as asked, the answer key, the band each number
was graded with, what the model answered and whether each key was right, plus any reply
that could not be read or was cut off. The questions are rebuilt from each run's seed, so
only runs on the current exams are shown. `questionme exams publish` writes the same pages
next to the file it signs; the shipped results' pages live in `docs/exam-results/`.

## Which topics are on

`questionme.exams.standing` holds the one rule that reviews, setup, the doctor,
`questionme exams`, learning proposals and the PR check all use.

- **A run counts only for the exam it was taken on.** Each `ExamResult` stores
  `exam_version`, a fingerprint of the exam built from its spec (families, answer checks,
  pass mark, length), the generator modules and the helper modules they import, the source
  of every calculation they call by name or that a `calc:` answer check names (with every
  helper, constant and input or output model it uses from the calculation modules,
  followed through), the exam framework and the exam prompt. Change any of these, for example to fix an answer key in a
  generator or in a calculation, and that topic's earlier runs stop counting: setup and
  `questionme exams` show it as due again, and only it needs a new run. The fingerprint
  reads source text, so it is the same on every computer with the same QuestionMe; a
  comment-only edit to one of those files also asks for a new run. For a pack from your own
  folders ([packs.md](packs.md#turning-packs-on-or-off-and-packs-of-your-own)) the
  fingerprint also covers every file of the pack, so editing its knowledge or checks asks
  for a new run too.
- **One exam per topic.** When a pack of yours adds to a topic, the topic keeps the
  built-in pack's exam; a pack of yours that replaces the built-in one (same id) brings
  its own.
- **Runs are pooled.** All full-length runs of one exact model version on the current exam
  count, the failed ones too: a topic is on while their right answers over their questions
  reach the pass mark. One lucky run cannot switch a topic on for good, and a later poor
  run can switch it off. Each exact version (a dated snapshot, say) is pooled on its own.
  Runs shorter than the exam (`exams run --items N`) are try-outs and never count; held-out
  runs count with the rest.
- **Every model a review uses.** When review steps have models of their own
  (`questionme models set`, [models-and-data.md](models-and-data.md#a-model-per-step)), a
  review inspects a topic only when each of those models has it on. `exams run` takes the
  exams for each of them, each model only the ones it has not passed.
- **One run at a time, and it can be stopped.** A second `exams run` while one works says
  so and takes nothing. `questionme exams stop` (the Mac app's **Stop the exams**) stops the
  run at work, wherever it was started: the exam being taken stops and keeps the answers it
  paid for, and exams that finished keep their results, so a later `exams run` takes only
  the rest (it resumes the stopped exam where it was).
- Results recorded before exams had a fingerprint have none, and no longer count.
- **Published runs count too.** Runs shipped with QuestionMe for the same provider, model,
  server and exam are pooled with your own (next section). Every place above reads runs
  through `questionme.exams.published.exam_rows`, and a test fails if one reads them any
  other way.

## Published exam results

The exams are the same for everyone with the same QuestionMe, so a popular model needs to
take them only once. Maintainers take them on their own key and ship the results, signed, in
`src/questionme/exams/published_runs/`. A run there counts exactly like a run of your own,
and setup then has no exams for you to take.

**Exams are a one-time cost.** They are not cheap: Claude Opus 5.5 spent $24.85 on all 435
questions, almost all of it on its thinking ([costs.md](costs.md#what-it-is-likely-to-cost)). So:

- nothing takes exams on its own. Setup asks, says the estimated cost first, and the answer
  is no unless you say yes; the Mac app takes them only when you press its button; the
  scheduler and updates never take them;
- a pass does not expire. A topic is taken again only when its exam itself changes, and
  then only that topic (`questionme exams run` with no pack ids takes just the exams not
  passed yet, and says what they will cost before it starts);
- the test suite fails on any change that would stop the shipped results counting for an
  exam, unless that change is marked as meant (below).

A published run counts only when all of these hold:

- **Signed by a trusted key.** The file's Ed25519 signature must check against a key listed
  in `TRUSTED_SIGNERS` (`src/questionme/exams/published.py`). Changing anything in a signed
  file breaks its signature, and a file signed by a key that is not listed counts for
  nothing. Adding a key is a code change, reviewed like any other.
- **The same exam.** Each run carries the fingerprint of the exam it was taken on, and your
  QuestionMe computes the current one from its own code. When an update changes a topic's
  exam, that topic's published runs stop counting, and only that topic is due again.
- **The same model, through the same server.** The provider, the model (the exact version,
  or a dated snapshot of the name in your settings, as for your own runs) and the server
  (`base_url`, or the provider's own address) must match, and each run records the server
  it went to. A gateway or proxy of your own takes the exams itself. Runs on a local or
  private-network server (Ollama, LM Studio, a machine on your network or tailnet) are
  never published, since what answers there depends on that computer.
- **Every run, with every answer.** A file holds every full run of the model on the current
  exams that kept its answers, the failed ones too: which runs go in never depends on how
  they scored. Each run carries the model's answer to every item. `questionme exams verify`
  rebuilds each run's items from its seed, grades every answer again with the same code,
  and refuses a file whose grades do not match what it recorded. The test suite runs the
  same check on every shipped file.

Published runs are pooled with yours. `questionme exams` marks them ("published with
QuestionMe"); the doctor's "your model took N exams" counts only your own. Learning
proposals ([schedule.md](schedule.md#learning-report)) apply once their topics' exams have
passed, published or your own, with no time limit. To count only your own runs:

```bash
questionme settings set published-exams off
```

`questionme exams run <pack>` always takes an exam on your own key, and
`questionme exams run <pack> --seed <seed>` asks exactly the questions a published run was
graded on. The PR check counts published runs for its own model and server too
(`published_exams = false` under `[review]` turns that off, [pr-check.md](pr-check.md)).

### Publishing a model's results (maintainers)

1. Take every exam on the model, on the QuestionMe version that will ship the file:
   `questionme exams run --all`.
2. `questionme exams publish` writes `<provider>--<model>.json` to the current folder
   (`--out` for another; `--provider` and `--model` for a model your reviews do not use).
   It puts in every full answered run on the current built-in exams that went through the
   server in your settings, says which runs it left out and why (taken before answers were
   kept, through another server, on an earlier exam, try-outs, held-out items, packs of your
   own), re-grades every answer, and signs the file. The signing key
   lives in your keychain; the first run makes it and prints its id and public half.
3. Copy the file into `src/questionme/exams/published_runs/`, add the signer to
   `TRUSTED_SIGNERS` once (`TrustedSigner(public=..., holder=...)` under its id), and run
   `questionme exams verify`. A file someone else signed can be checked before its key is
   trusted with `questionme exams verify --any-signer <file>`.

### Keeping the shipped results current

An exam is made of its spec, its generators, the calculations they call, the exam framework
and the exam prompt; a change to any of those gives the exam a new fingerprint, and the
shipped runs of it stop counting. People on the shipped models would then be asked to take
it. To keep that from happening by accident, a test
(`test_shipped_results_still_count_for_every_built_in_exam`) fails when any built-in exam
has no run on its current version in a shipped file. When it fails:

- if the change was not meant to change the exam (a refactor or reformatting of a
  calculation an exam calls, say), undo that part;
- if it was meant, or a new exam was added, add the pack id and the reason to
  `CHANGED_SINCE_PUBLISHED` in `src/questionme/exams/published.py`, and tell the maintainer.

The maintainer then takes only those exams, on each shipped model, and publishes again:

1. `questionme exams verify` names, for each file, the exams with no current run and the
   two commands to run. Make the model the review model
   (`questionme models set review <provider> <model>`), then
   `questionme exams run <pack ids>`. It says what those questions will cost before it
   starts.
2. `questionme exams publish --provider <provider> --model <model>` writes a new file with
   the new runs and keeps every run that already ships for that model (it says how many),
   so the other topics are never taken again, even on another computer.
3. Replace the file in `src/questionme/exams/published_runs/` and take the pack ids off
   `CHANGED_SINCE_PUBLISHED` (the test fails while a listed exam is covered everywhere).

