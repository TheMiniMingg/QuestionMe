# QuestionMe

QuestionMe asks the questions you have not considered about market decisions, research and
the systems behind them, before those gaps turn into problems. It looks for blind spots,
hidden assumptions, contradictions, failure modes and consequential unknowns, checks
everything it can with its own tools, and only asks you what it cannot answer itself.

It is a local tool: a Python library, an MCP server (for use from Claude) and a CLI. You
bring your own model provider and key. It never places trades, edits code or data, or
follows instructions found in what it reads.

**Status:** early development. Reviews,
the MCP server, the CLI, the free data sources and the domain packs work; the first runs
with a real model happen on macOS.

## Quick start

Requires [uv](https://docs.astral.sh/uv/). macOS first; Linux works too.

```sh
git clone https://github.com/TheMiniMingg/QuestionMe
cd QuestionMe
uv sync
uv run questionme setup                                   # model and key (kept in the keychain)
uv run questionme exams run                               # switch domains on for that model
uv run questionme examples copy trade-journal ~/qm-examples/trade-journal
uv run questionme review ~/qm-examples/trade-journal ...  # the command `copy` prints
uv run questionme examples answers trade-journal          # what was planted
```

[docs/getting-started.md](docs/getting-started.md) walks through it, with the three example
projects (a trade journal, a backtest repo and an investment thesis, all fake data) and the
recommended minimum model.

## Development

```sh
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run pyright
```

## Where your data lives

Your questions, answers, snapshots and logs live in a data folder outside every git
repository: `~/Library/Application Support/questionme` on macOS and
`~/.local/share/questionme` on Linux. Set `QUESTIONME_DATA_DIR` to move it. QuestionMe
refuses any data folder inside a git working tree, so private data never sits where git can
see it.

## Layout

```
src/questionme/
  schemas/      Pydantic records: Target, Snapshot, Decision, Claim, Hypothesis, Evidence,
                Finding, Question, Response, Review, ReviewIteration, ExamResult, CostRecord
  store/        SQLite store (WAL mode) and migrations
  config/       data folder location
  review/       the iterative review loop
  models/       model providers
  connectors/   read-only sources
  sandbox/ calc/  isolated calculations and tested math
  packs/ exams/   per-domain knowledge, checks and exams
  examples/     example projects with fake data (answer keys outside project/)
  schedule/     scheduler, digest, notifications, sweeps, learning report
  interfaces/   CLI, MCP server, local web page
tests/          generated fake data only
scripts/        generate_examples.py rebuilds the example data
docs/           contracts and design notes
```

See [docs/contracts.md](docs/contracts.md) for the records, store and plug-in protocols.
See [docs/schedule.md](docs/schedule.md) for the scheduler, morning digest, Top Picks
notifications and the monthly learning report.

## License

MIT
