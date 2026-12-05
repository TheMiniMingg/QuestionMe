# Contracts

The foundation (workstream W0) fixes the shapes every other part plugs into. This page lists
them and the rules for changing them. Code is the reference; this page says where to look.

## Rules

1. **Private data never sits where git can see it.** Anything that writes user data calls
   `questionme.config.paths.ensure_outside_git()` (the store does this for you). Tests use
   generated fake data and a temporary data folder; the test run fails if it writes inside
   the repository.
2. **Read-only to every target.** Connectors have no write methods; the review loop gets
   connectors and the sandbox, never anything that writes to a target.
3. **Never ask what the tools can answer.** A hypothesis the tools settle becomes a
   `Finding`. Only an `unresolved` hypothesis can become a `Question`, and the question
   records what was checked and why the tools could not answer it.
4. **Code computes every number.** A number in a question is a `Figure` citing
   `calc:<run id>`.
5. **Only the user's own taps count.** A `Response` from anyone else is a proposal and
   changes nothing (`apply_response`). No tap is ever a `Verification`.
6. **Changing a contract** (anything in `schemas/`, any `*/base.py`, the store schema) is a
   small separate PR titled `contracts: ...`, announced to the workstreams that depend on it.
   Additive changes (a new optional field, a new enum value, a new table) are preferred;
   renames and removals need a migration and a reason.

## Records (`questionme.schemas`)

| Record | ID prefix | Mutable | Purpose |
| --- | --- | --- | --- |
| `Target` | `tgt` | yes | What is reviewed. ID is stable for the same kind and locator. |
| `Snapshot` | `snp` | by convention no | Dated hashes and citations of a target's parts. |
| `Decision` | `dec` | yes | A decision the user made (trade, rule change, journal call). |
| `Claim` | `clm` | yes | A sourced statement about the target; intents kept separate. |
| `Hypothesis` | `hyp` | yes | A suspected blind spot, hidden assumption, contradiction, failure mode or unknown, with its stake. `facts` keeps a pack check's named facts for its reopen thresholds. |
| `Evidence` | `evd` | yes | What was checked; `supported`/`contradicted` only with a `Verification`. `stale` only with `stale_since`; `status_before_stale` keeps what it showed. |
| `Finding` | `fnd` | yes | A hypothesis QuestionMe settled itself. Reported; whether it is true is never asked (a triggered pack check's judgement question is, with the finding as evidence). |
| `Question` | `qst` | status only | Asked about an unresolved hypothesis, or about the judgement a triggered pack check leaves for the user. `fingerprint` finds the same question in a later review; `stale_since` marks it for a recheck; `reopens` records each time QuestionMe put it back to `open` after a material change. `presentation` (optional) shows it as a chart, table, comparison, timeline, diagram, worked example or code excerpt: resolved data with its sources and a plain-text `description`; `format` names a handler in `questionme.present`, and an unknown format still loads and shows as its description. |
| `Response` | `rsp` | no (append-only) | A tap or answer, with its responder. |
| `Problem` | `prb` | yes | A problem the user hit, and the earlier question that named it (a link counts only when the user made or accepted it). |
| `Review` | `rev` | yes | One review: status, depth, budget, budget used, stop reason (`budget`, `no_material_change`, `user_cancelled`, `needs_context`), coverage; questions carried over or reopened from earlier reviews; `resumed_from` an interrupted review; `source_problems` (sources it needed and could not use as it should: issue, source, reason, what went unchecked, the fix, its question) and `sources_read` (sources it read fine). |
| `ReviewIteration` | `itr` | yes | One pass of the loop: budget used, what changed, material or not. |
| `ExamResult` | `exm` | no (append-only) | One domain exam on one exact model version. |
| `CostRecord` | `cst` | no (append-only) | Tokens and dollars for one model call. |
| `JobRun` | `run` | yes | One scheduled run of one job for one slot (`running`, `waiting`, `done`, `skipped`, `failed`, `missed`). The ID is stable for the job and the slot's instant, so a slot can be claimed only once. |
| `Delivery` | `dlv` | yes | A digest, desktop notification, notice (failed or missed run) or report put in front of the user; `pending` until its reviews finish or `due_by` passes; `question_ids` keeps a question from being pushed twice. |
| `ChangeProposal` | `prp` | yes | A change the monthly learning report proposes (check or domain weight, disable or enable a check). Only the user approves or rejects one; it is applied only after the affected exams pass. |

Every record has `id`, `version` (bumped on each update) and `created_at` (UTC). Sources are
`SourceRef`s, untrusted by default; model output can never be marked trusted. Every actor is
an `Actor` whose `kind` is `user`, `assistant`, `system`, `scheduler` or `ci`.

Domains: `Domain` has the 30 domains of Roadmap v3 (markets plus the engineering, data,
modeling and design behind them) plus `core_reasoning`. `DOMAIN_INFO` gives each domain's
roadmap number (1 to 30; core reasoning is 0), build wave and title; `DOMAIN_BY_NUMBER`,
`DOMAIN_NUMBER` and `DOMAIN_WAVE` are derived from it. Slugs are stable; titles may change.

## Store (`questionme.store`)

- `Store.open(data_dir=None)` opens `questionme.db` in the data folder, in WAL mode with
  foreign keys on, and applies migrations. A folder inside a git working tree is refused.
- One `Repository` per record type: `store.targets`, `store.snapshots`, `store.decisions`,
  `store.reviews`, `store.review_iterations`, `store.claims`, `store.evidence`,
  `store.hypotheses`, `store.findings`, `store.questions`, `store.responses`,
  `store.problems`, `store.exam_results`, `store.cost_records`, `store.job_runs`,
  `store.deliveries`, `store.proposals`. `store.repositories()` returns them parents
  first, for export and import.
- Migration 3 also adds `job_state` (job, key, JSON value): small state a scheduled job keeps
  between runs. It is not a record; only `questionme.schedule` reads and writes it.
- `add`, `get`, `require`, `find(**filters)`, `count`, `iter_all`, `update`, `delete`.
  Filters and ordering work on each table's index columns; a list value means `IN`.
- Reads take the connection lock for the whole fetch; use `store.fetchall`/`fetchone`
  rather than `store.execute(...).fetchall()` for raw queries.
- `update` is optimistic: pass a copy of the latest stored version; it returns the record
  with `version + 1`, or raises `VersionConflictError` if someone else changed it first.
- Responses, exam results and cost records are append-only (enforced in code and by SQL
  triggers). Write a new record instead.
- `store.transaction()` groups writes; nested calls join the outer transaction.
- Schema changes are new entries at the end of `store/migrations.py`. Never edit a merged
  migration.

## Data folder (`questionme.config.paths`)

- Default: the OS per-user data folder (`~/Library/Application Support/questionme` on macOS,
  `~/.local/share/questionme` on Linux; `XDG_DATA_HOME` is honoured on both). Override with
  `QUESTIONME_DATA_DIR`.
- `ensure_outside_git(path, purpose)` refuses any path inside a git working tree, including
  paths that do not exist yet, symlinks into a repo and git worktrees. Use it for every
  folder that will hold private data: data, config, backups, exports.

## Protocols (`*/base.py`)

| Module | Protocols and models | Implemented by |
| --- | --- | --- |
| `models/base.py` | `ModelProvider` (async `complete`, `pricing`), `ModelRequest`, `ModelResponse`, `Usage`, `Pricing`, `cost_record_for` | W2 |
| `connectors/base.py` | `Connector` (async `list_items`, `fetch`; no writes), `FetchedItem`, `ItemRef`, `write_like_methods` | W4, W5 |
| `sandbox/base.py` | `CalcFunction`, `CalcRegistry`, `SandboxRunner`, `CalcRequest`, `CalcResult` (`.ref` is the figure citation) | W5 |
| `packs/base.py` | `Pack`, `Check` (three-valued `evaluate`), `Exam`, `CheckSpec` (policy format), `PackManifest`, `pack_ref` | W7 |
| `review/base.py` | `Framer`, `HypothesisGenerator`, `Investigator`, `Evaluator`, `StopRule`, `Asker`, `ReviewContext`, `Verdict`, `DefaultStopRule` | W6 |
| `brokers/plans.py` | `PlanSource` (`name`, `provides`, async `load(since, until) -> PlanBundle`), `Plan`, `Signal`, `JournalNote`, `PlanContext`; plugins through the `questionme.plan_sources` entry-point group (see [brokers.md](brokers.md)) | trade check |
| `brokers/schema.py` | `Fill`, `Instrument`, `FillSource` (read-only fills from broker exports and connections); `brokers/importers/base.py`: `Importer`, `ImportResult` | trade check |

## CLI (`questionme.interfaces.cli`)

`app.py` builds the Typer app. Any module in `interfaces/cli/commands/` that defines
`register(app: typer.Typer) -> None` is registered automatically; installed packages (such
as a private companion repo) can add commands through the `questionme.cli` entry-point group.
Keep heavy imports inside command functions so `questionme --help` stays fast.
