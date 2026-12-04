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
| `number(name, computed, rel_tol=, abs_tol=)` | a number (or numeric string; commas only as thousands separators) | within tolerance; a key at or near zero needs `abs_tol` |
| `choice(name, value, options)` | one option | case-insensitive match |
| `flag(name, value)` | `true`/`false` (or `"yes"`/`"no"`) | must match |
| `pick(name, values, options)` | a list of options | exact set |

An item is correct only when every key is right. Say units in `describe` ("as a decimal,
0.05 = 5%"). A generator that raises `ExamGenerationError` (for example, a degenerate
random draw the calculation rejects) is retried with a new draw, up to five times.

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
run.result  # ExamResult: exact model version, score, pass/fail, cost record ids
```

Each item goes to the model once at temperature 0 (where the model takes one; OpenAI's
reasoning models do not) with a JSON answer schema and 8,192 tokens of output room. Current
models think before they answer and the thinking counts against that room, so a reply cut
off at the limit is asked once more with twice the room (both calls are recorded). A reply
that still cannot be parsed grades as wrong. If the run stops part-way (a provider error, or
answers from more than one model version), `ExamRunAborted.cost_records` still holds a
record for every call made. Held-out items are checked first: each must belong to one of
the pack's families and carry a well-formed answer key. Exams on a
real model run on the user's own machine with their own key; tests use the mock provider.

## Which topics are on

`questionme.exams.standing` holds the one rule that reviews, setup, the doctor,
`questionme exams`, learning proposals and the PR check all use.

- **A run counts only for the exam it was taken on.** Each `ExamResult` stores
  `exam_version`, a fingerprint of the exam built from its spec (families, answer checks,
  pass mark, length), the generator modules and the helper modules they import, the source
  of every calculation they call by name or that a `calc:` answer check names, the exam
  framework and the exam prompt. Change any of these, for example to fix an answer key in a
  generator or in a calculation, and that topic's earlier runs stop counting: setup and
  `questionme exams` show it as due again, and only it needs a new run. The fingerprint
  reads source text, so it is the same on every computer with the same QuestionMe; a
  comment-only edit to one of those files also asks for a new run. A calculation's own
  helpers and its input and output models are not part of it. For a pack from your own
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
- Results recorded before exams had a fingerprint have none, and no longer count.

