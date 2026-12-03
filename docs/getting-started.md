# Getting started

From a fresh install to your first questions, using one of the example projects. The
examples are made-up data with problems planted on purpose, so you can check what
QuestionMe found against an answer key before you point it at anything of your own.

Everything below runs on your own machine. macOS first; Linux works too.

## 1. Install

Requires [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/TheMiniMingg/QuestionMe
cd QuestionMe
uv sync
uv run questionme info        # where your data lives (always outside git)
```

The commands below are written as `questionme ...`. From the clone, run them as
`uv run questionme ...`.

## 2. Choose a model

```sh
questionme setup
```

Setup asks only for what it cannot find out itself: which provider, and the key if it is
not already in your environment or keychain. Keys go in the macOS keychain, never in a
file. It also sets spend caps (per review, per month, per call) that every model call is
checked against. No data-source sign-ups are needed: the free public sources work without
keys (`questionme setup --more-keys` adds optional ones for higher limits).

To try the plumbing offline with no key at all, use `questionme setup --yes --provider
mock`. The mock model asks nothing useful; it is there for tests and demos.

## 3. Run the exams

```sh
questionme exams        # which domains your model has passed
questionme exams run    # take them (one model call per question)
```

A review only inspects a domain, such as backtesting or your own trading process, once the
review model has passed that domain's exam. The exams are generated fresh each run with
answers computed by code, and they test judgement: picking the right calculation and
inputs, and reading what comes out. Results are saved per exact model version, so switching
models means taking them again. You can run a subset: `questionme exams run own_process
portfolio_risk`.

## 4. Copy an example

```sh
questionme examples                          # list them
questionme examples copy trade-journal ~/qm-examples/trade-journal
```

| Example | What it is | Domains it exercises |
| --- | --- | --- |
| `trade-journal` | A year of fake swing trades: rule signals, overrides, stated odds, exit plans | your own process |
| `backtest-repo` | A small momentum-plus-earnings backtest in plain Python, with fake prices and fundamentals | backtesting, data integrity |
| `thesis` | A long thesis on a made-up company, with fake financials and a leveraged ETF hedge | core reasoning, portfolio and risk |

`copy` copies only the project files (the answer key stays behind), lets QuestionMe read
the new folder, and prints the exact review command for it.

## 5. Review it

Paste the command `copy` printed. For the journal it looks like:

```sh
questionme review ~/qm-examples/trade-journal --kind document \
  --tag process --tag journal --tag trades --tag forecast \
  --intent "My 2025 swing-trading journal; I want to know whether my process is sound before I size up." \
  --angle "End-of-year process review"
```

The review reads the folder, checks everything it can with its own calculations, and
prints two lists: **findings** it settled itself (nothing for you to answer) and
**questions** only you can answer, most severe first, each saying what was already checked
and why the tools could not settle it. The coverage line at the end lists domains that
were not inspected because their exam has not been passed.

## 6. Compare with the answer key

```sh
questionme examples answers trade-journal
```

Each planted issue names the pack check that covers it (for example `FIN-OP-001`,
overrides that cluster after losses). A good review finds most of them as findings or
questions. The backtest example also runs on its own: `python backtest.py` in the copy.

## 7. Respond

```sh
questionme questions
questionme respond <question id> up        # addressed, no action needed
questionme respond <question id> down      # addressed, needs work
questionme respond <question id> good      # good question
questionme respond <question id> dismiss --reason "..."
```

Your responses tune what QuestionMe asks next time. From Claude, add the MCP server
(`claude mcp add questionme -- questionme mcp`) and ask it to review things there; see
[review.md](review.md).

## Recommended minimum model

The exams decide. A model is good enough for a domain when it passes that domain's exam,
and QuestionMe will not ask questions in a domain your model has not passed, so a weaker
model gives fewer, narrower reviews rather than wrong ones.

| Model | Status |
| --- | --- |
| `claude-opus-5-5` (Anthropic) | Default in `questionme setup`. Recommended. |
| `claude-sonnet-5-5` (Anthropic) | Candidate cheaper minimum. |
| Local models (Ollama, LM Studio) | Supported; expect fewer domains to pass. |

These have not been measured yet: the first real exam runs happen on macOS with a real
key, and this table will then list each model's pass rate per domain. Until then, run
`questionme exams run` with the model you want and use `questionme exams` to see which
domains it switched on. Not every domain has an exam yet; a domain without one stays off.
