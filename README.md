# QuestionMe

QuestionMe asks the questions you have not considered about market decisions, research and
the systems behind them, before those gaps turn into problems. It looks for blind spots,
hidden assumptions, contradictions, failure modes and consequential unknowns, checks
everything it can with its own tools, and only asks you what it cannot answer itself.

It is a local tool: a Python library, an MCP server (for use from Claude) and a CLI. You
bring your own model provider and key. It never places trades, edits code or data, or
follows instructions found in what it reads.

**Status:** early development. This is the foundation: records, the local store and the
contracts the rest plugs into. Reviews are not available yet.

## Install (development)

Requires [uv](https://docs.astral.sh/uv/). macOS first; Linux works too.

```sh
git clone https://github.com/TheMiniMingg/QuestionMe
cd QuestionMe
uv sync
uv run questionme info
uv run pytest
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
  schedule/     scheduler, digest, notifications, sweeps, learning report
  interfaces/   CLI, MCP server
tests/          generated fake data only
docs/           contracts and design notes
```

See [docs/contracts.md](docs/contracts.md) for the records, store and plug-in protocols.
See [docs/schedule.md](docs/schedule.md) for the scheduler, morning digest, Top Picks
notifications and the monthly learning report.

## License

MIT
