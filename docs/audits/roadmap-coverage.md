# Audit: Roadmap v3 coverage and every later addition (2026-12-04)

Five rounds, 2026-12-04, one of six parallel audit threads (the others covered Chinese and
the UI, install and the README, question formats and navigation, understanding before
asking, and costs and toggles). This one asked two things: is every item of Roadmap v3 in
the code and tested, and was every addition made after the roadmap built end to end?

Mingstreet-specific findings, if any, go to the private repo's `knowledge/audits/`. This
audit found none.

## Round 1: every roadmap item traced to code and tests

Each section of the roadmap was read line by line and matched to the code that does it and
a test that shows it. Most of it was there. Ten things were not, or only in part:

| # | Roadmap v3 says | What was missing | Fixed in |
| --- | --- | --- | --- |
| G1 | Operator control **Scope**: "domains or files to include or skip" | No way to leave a topic or a file out of a review | #83 |
| G2 | Operator control **Preview**: "scope, tools and estimated cost before an on-demand run", on by default | Reviews started with no preview | #83 |
| G3 | Operator control **Packs**: "turn on or off; edit knowledge and checks (versioned, re-examined)" | Reviews always loaded the built-in packs as shipped; the private `packs/` folder had no way in | #97 |
| G4 | Operator control **Data**: "location, retention, export, delete"; "kept until deleted" | Nothing deleted stored data | #105 |
| G5 | Morning digest leads with "open positions with events ahead"; trigger "earnings on a held name" | The digest sorted a position group first, but nothing produced one | #99 |
| G6 | Digest "tests coming due"; trigger "a test reaching its read date" | Nothing read the Owner Lab tests | #99 |
| G7 | While building in Claude Code: "an optional hook (off by default) when Claude finishes a task that touches engine or data code" | No hook | #108 |
| G8 | Operator control **Transparency**: "every tool call, source and reason for a question, viewable" | Each run wrote its log, but nothing showed it | #105 |
| G9 | "From step 2 on, QuestionMe's own snapshots make replays exact" | Snapshots kept fingerprints of what was read; the code that keeps copies (`BlobStore`, `snapshot_target`) was never called outside tests, so a past review could not be re-run on what it saw | #110 (the recommended option on a decision card; built while the choice was pending) |
| G10 | Docs | `docs/costs.md` told users to run `questionme data costs`, which does not exist | #83 |

Everything else checked out, among it: the iterative loop and its gates (understanding,
self-answerable, specificity, priorities), never asking what tools can answer, code computing
every number, untrusted text as data, read-only connectors, the exam gate per domain and per
model, spend caps per call, review and month, the coverage line, the five success measures
(`questionme stats`), the evaluation set (private repo), the replay harness (W8), the PR
check, the schedules (digest, Top Picks follow-ups, sweeps, postmortems, weekly deep reviews,
learning report), watch and change triggers, the public-repo guards, setup, export, import,
backup and bundle, and the 30-domain map with its packs.

## Round 2: every later addition, end to end

Each addition was followed from its entry points (CLI, MCP, page, schedule) to what it
writes and back. Also: every backticked `questionme ...` command in the docs, README and
code (631 at the time, 679 at the end) was resolved against the real command tree, flags
included, and the MCP server's tools were compared with the docs.

| Finding | Severity | Fixed in |
| --- | --- | --- |
| `questionme export` and `backup run` copied `trades/` whole: the Webull sign-in token and every imported fill went into each backup (often a cloud-synced folder), and `questionme trades forget` left copies behind | High | #95 |
| Mingstreet added `get_event_desk` (read-only); it was not on the read allowlist, so no review could use it. Now allowed and read for held names with an event ahead | Medium | #99 |
| A missing Webull key told the user to run `questionme keys set`, which does not exist | Low | #100 |
| The MCP table in `docs/review.md` named 6 of the 9 tools | Low | #100 |
| The costs audit log named `questionme data costs` and `questionme settings language` (neither exists) | Low | #98 (that thread's PR) |

Checked and fine: feedback buttons (each tap's status and effect, only the user's own taps
count), priorities and the data-problem alerts, learning from answers and style notes
(`question_style` is set in settings.json only, as documented), the pack-check finding plus
judgement question, the replay harness, schedules and quiet defaults, one-command setup,
per-step models (exam fingerprints of built-in packs unchanged by #97, so passed exams stay
valid), thresholds and overrides, costs, caps and pause (with the costs audit), display
settings, broker trade reading (opt-in, read-only), the Mingstreet connector's allowlist.

## Round 3: lost or reverted work

- Every branch of both repositories has a merged or open pull request, except work in
  progress by other audit threads (the install audit's README branches in both
  repositories, pushed while that thread waits on the user). The one closed, unmerged PR
  (#62) was replaced by #64 with the same change.
- Of the 1,824 test functions ever added on main, 4 are gone, each replaced on purpose by a
  later design decision (free data keyless by default; model-written code allowed in the
  sandbox; wave 2 generators reorganised; a sweep without Mingstreet now skips quietly
  instead of failing).
- No revert commits on main.

## Round 4: the fixes against each other, re-audited

| Finding | Fixed in |
| --- | --- |
| Deleting a target while a review of it was queued or running would have failed that review on its next write: the delete now refuses and names the reviews | #105 |
| Compacting after a delete needs the database to itself; with the MCP server or scheduler holding it the command ended in an error after deleting. Now it deletes and skips compacting | #105 |
| `questionme hook on` without Claude Code installed created `~/.claude/settings.json` and said the hook was on | #108 |
| A first draft of `delete --everything` cleared all scheduler state, which would have lifted a `questionme pause` | caught before the PR |
| Turning a pack off must not loosen the exam gate: reviews use the packs that are on, the gate keeps every installed pack | #97 |
| Docs rows for `trades/` from #95 and the delete PR merged into one | #105 |
| Copies of what reviews read (#110) must not bring back #95's leak: they hold the item after secrets are removed, and broker trades never pass through the review's tools (the trade check reads them in code) | checked, with a test |
| `delete --target` removed only the copies its snapshots named; with #110 it also removes the copies its reviews' investigations read, keeping any another target also read | #110 |
| Source policies and file scope still apply on a replay: the stand-in connectors are wrapped like live ones | checked |

Left as is: a review that crashes before writing its log leaves the copies its
investigation read without a log naming them; `questionme delete --everything` removes them.

## Round 5: final sweep

On main after the last merge (991e1da, with every other audit thread's merged work): 8,946
tests pass (3 skipped: macOS only), and ruff, ruff format and pyright are clean. All 679
backticked `questionme ...` commands in the docs, README and code resolve, flags included,
apart from one an older audit log quotes as the bug it fixed. `questionme replay`,
`questionme delete` and `questionme hook status` were run against an empty data folder, in
English and Chinese.

Open items, none blocking:

- The private repo's README lists `packs/` as "Private packs (none yet)"; it could name
  `questionme packs add-folder`. Left to the install audit, which is editing that README.
- G9 was built on the option recommended on its decision card while the answer was
  pending; if the answer is to leave it out, reverting #110 restores fingerprint-only
  snapshots.
