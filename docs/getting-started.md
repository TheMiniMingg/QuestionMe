# Getting started

From a fresh install to your first questions, using one of the example projects. The
examples are made-up data with problems planted on purpose, so you can check what
QuestionMe found against an answer key before you point it at anything of your own.

Everything below runs on your own machine. macOS first; Linux works too.

## 1. Install and set up

```sh
curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh
```

That installs QuestionMe (and uv, if you don't have it) and then runs `questionme setup`.
Other ways to install, Windows (WSL) and troubleshooting are in [install.md](install.md).
From a clone, run `uv sync` and then commands as `uv run questionme ...`.

`questionme setup` is the only setup command. It asks only for what it cannot find out
itself, usually just your model key, and then:

- stores the key in the system keychain (never a file), with spend caps per review, per
  month and per call;
- connects Mingstreet when you use it: the address comes from Claude Code if it has it,
  and you sign in once in the browser (the token stays in the keychain and refreshes on
  its own);
- adds QuestionMe to Claude Code (for every project) and to the Claude desktop app;
- installs the background scheduler (morning digest, Top Picks follow-ups, sweeps);
- on macOS, offers to install `terminal-notifier` so a notification click opens your
  questions;
- offers to take the exams in the background (see step 2);
- ends with a health check.

Run it again whenever you like: every step notices what is already done. No data-source
sign-ups are needed (`questionme setup --more-keys` adds optional ones for higher limits).
Each step has a flag to skip it (`--no-mingstreet`, `--no-claude`, `--no-schedule`,
`--no-exams`); `--yes` never asks anything.

```sh
questionme doctor            # what works, and the one command that fixes what does not
questionme doctor --online   # also checks for a newer release and reads Mingstreet once
```

To try the plumbing offline with no key at all, use `questionme setup --yes --provider
mock`. The mock model asks nothing useful; it is there for tests and demos.

## 2. Run the exams

```sh
questionme exams        # which domains your model has passed
questionme exams run    # take the ones not passed yet (one model call per question)
```

A review only inspects a domain, such as backtesting or your own trading process, once the
review model has passed that domain's exam (and every other model you gave a review step
with `questionme models set`). The exams are generated fresh each run with
answers computed by code, and they test judgement: picking the right calculation and
inputs, and reading what comes out. Results are saved per exact model version, so switching
models means taking them again. A topic is on while all of its full runs score the pass
mark together, and when a QuestionMe update changes a topic's exam, only that exam needs
taking again (`questionme exams` shows which). You can run a subset: `questionme exams run
own_process portfolio_risk`, or take every exam again with `questionme exams run --all`.
When most answers cannot be read, the run says so: the model or its server is not returning
JSON.

## 3. Copy an example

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

## 4. Review it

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
were not inspected because their exam has not been passed, or not finished because the
review's budget ran out first.

## 5. Compare with the answer key

```sh
questionme examples answers trade-journal
```

Each planted issue names the pack check that covers it (for example `FIN-OP-001`,
overrides that cluster after losses). A good review finds most of them as findings or
questions. The backtest example also runs on its own: `python backtest.py` in the copy.

## 6. Respond

The quickest ways, in order:

- **In Claude:** say what you think ("thumbs up on the first one, dismiss the second, it
  doesn't apply"). The app shows a small form to confirm, and your click records it.
- **On the page:** `questionme open` (or click a notification) and tap.
- **In the terminal:**

```sh
questionme questions                  # numbered, most severe first
questionme respond 1 up               # addressed, no action needed
questionme respond 2 down             # addressed, needs work
questionme respond 3 good             # good question
questionme respond 4 dismiss --reason "..."
questionme respond --accept all       # accept every answer Claude proposed
```

Your responses tune what QuestionMe asks next time. See [review.md](review.md) for the
MCP tools.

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
domains it switched on. Every domain has an exam; a domain whose exam the model has not
passed stays off.
