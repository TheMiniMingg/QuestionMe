"""The review loop driver: frame, then hypothesize, investigate, test and revise until the
loop stops, then ask only about what the tools could not settle.

This is the one place that writes a review's records to the store. Components (framer,
generators, investigator, evaluator, asker) only read and propose; the driver enforces the
rules that make the loop trustworthy:

* **Settled only by tools.** A hypothesis becomes ``supported`` or ``refuted`` only when the
  evaluator cites evidence that a tool call or tested calculation produced (it carries a
  :class:`~questionme.schemas.Verification`). A conclusion without such evidence is not a
  finding; the hypothesis is investigated again or left unresolved.
* **Findings, not questions.** Anything settled becomes a Finding and is never asked.
* **Never ask what the tools can answer.** Before a question is shown, the quality gates
  check whether the tools could settle it; if so the hypothesis goes back to investigation.
* **Most consequential first.** Open hypotheses are investigated in stake order, so a budget
  that runs out leaves only the least important ones uninvestigated.
* **Budget in code.** Tool calls, seconds and dollars are metered; the loop stops when they
  are spent, when an iteration changes nothing material, or at an iteration cap.
* **The understanding gate.** When intent or a key fact is missing and no tool found it, the
  loop does not guess: it asks one clarifying question and stops (``needs_context``).
"""

from __future__ import annotations

import json
import logging
import re
import threading
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from pydantic import Field

from questionme.config.priorities import Priority, raise_one_step, touched
from questionme.connectors.mingstreet import TARGET_SCHEME as MINGSTREET_SCHEME
from questionme.i18n import N_, ZH_CN, current, item_sep, labelled, term, tr
from questionme.review.attention import coverage, select
from questionme.review.base import (
    Asker,
    DefaultStopRule,
    Evaluator,
    Framer,
    HypothesisGenerator,
    Investigator,
    ReviewContext,
    StopRule,
    Verdict,
    by_stake,
)
from questionme.review.budget import BudgetExhaustedError, BudgetMeter
from questionme.review.gate import GateAssessment, assess
from questionme.review.llm import StepError
from questionme.review.quality import (
    GateAction,
    QualityGate,
    QualityGates,
    Screening,
    SelfAnswerCheck,
    Sharpener,
    normalize_text,
)
from questionme.review.scope import apply_domains
from questionme.review.tools import ToolBox, target_reads
from questionme.schemas import (
    SETTLED_STATUSES,
    CheckedItem,
    Domain,
    Evidence,
    EvidenceStatus,
    Finding,
    Hypothesis,
    HypothesisStatus,
    QMModel,
    Question,
    QuestionCategory,
    QuestionKind,
    QuestionProvenance,
    Review,
    ReviewIteration,
    ReviewScope,
    ReviewStatus,
    Severity,
    SourceProblem,
    StopReason,
    Target,
    utcnow,
)
from questionme.store import Store, VersionConflictError

if TYPE_CHECKING:
    from questionme.exams.standing import Standing
    from questionme.memory.hooks import MemoryHooks, MemoryPlan
    from questionme.review.sources import SourceCheck

log = logging.getLogger(__name__)

#: Extra calls the ask step may make to recover questions a failed or partial answer lost
#: (a failed batch is tried again in halves; skipped concerns are asked once more).
ASK_RETRIES = 4


class ReviewCancelledError(RuntimeError):
    pass


class ReviewStateError(RuntimeError):
    """The review is not in a state that can be run."""


@runtime_checkable
class Clarifier(Protocol):
    """Writes the one clarifying question asked when the understanding gate holds."""

    async def clarify(self, ctx: ReviewContext, gate: GateAssessment) -> Question: ...


class DefaultClarifier:
    """A plain clarifying question built from what the gate says is missing, in the
    language questions are written in."""

    def __init__(self, language: str | None = None) -> None:
        from questionme.i18n import EN, normalize

        self.language = normalize(language) or EN

    async def clarify(self, ctx: ReviewContext, gate: GateAssessment) -> Question:
        from questionme.i18n import tr_in

        lang = self.language
        missing = gate.missing or [tr_in(lang, "what this target is for")]
        text = tr_in(
            lang, "Before reviewing {name}: {missing}?", name=ctx.target.name, missing=missing[0]
        )
        return Question(
            id=Question.make_id(),
            target_id=ctx.target.id,
            review_id=ctx.review.id,
            kind=QuestionKind.CLARIFYING,
            text=text[:1000],
            why_it_matters=tr_in(
                lang,
                "QuestionMe asks substantive questions only about what it understands; without "
                "this it would be guessing.",
            ),
            what_would_resolve=tr_in(
                lang, "A short answer, or a pointer to where QuestionMe can read it."
            ),
            categories=[QuestionCategory.MISSING_CONTEXT],
            severity=Severity.MEDIUM,
            checked=[CheckedItem(what=r) for r in gate.reasons[:5]],
            why_tools_cannot_answer=tr_in(
                lang,
                "Its read-only tools found no source for this: {reasons}",
                reasons="; ".join(gate.reasons),
            )[:2000],
            provenance=QuestionProvenance(provider="questionme", model="deterministic"),
        )


class ExamPolicy:
    """Switches on only the domains whose exam every model the review uses has passed.

    Exam results are stored per exact model version. ``model`` may be the configured name;
    a passed exam recorded for a dated snapshot of it (``<model>-YYYYMMDD``,
    ``<model>@YYYYMMDD`` or ``<model>-YYYY-MM-DD``) also counts, but a different model whose
    name merely starts with it does not. Runs on the public items and on the private
    held-out items both count.

    The rule is :mod:`questionme.exams.standing`'s: every full-length run on the current
    version of a topic's exam (from ``packs``, the packs this review loaded) is pooled, and
    the topic is on while the pooled score reaches the pass mark. A topic none of ``packs``
    has an exam for is judged on its recorded runs, whatever their exam version.

    ``also`` names the other (provider, model) pairs a review sends steps to
    (``review:<step>`` in ``step_models``): a topic is on only when each has passed too.

    ``published`` holds the runs published with QuestionMe that count for this setup
    (:func:`questionme.exams.published.published_for_review`); they are pooled with the
    stored ones.
    """

    def __init__(
        self,
        store: Store,
        provider: str,
        model: str,
        *,
        also: Sequence[tuple[str, str]] = (),
        required: bool = True,
        packs: Sequence[Any] = (),
        published: Sequence[Any] = (),
    ) -> None:
        self.store = store
        self.provider = provider
        self.model = model
        self.models: list[tuple[str, str]] = list(dict.fromkeys([(provider, model), *also]))
        self.required = required
        self._packs = list(packs)
        self._published = list(published)
        self._exams: dict[Domain, Any] | None = None

    def standing(
        self, domain: Domain, provider: str | None = None, model: str | None = None
    ) -> Standing:
        """``domain``'s standing for one of the review's models (default: the first)."""
        from questionme.exams.published import merged
        from questionme.exams.standing import current_exams, standing

        if self._exams is None:
            self._exams = current_exams(self._packs)
        pv = provider or self.provider
        rows = merged(
            self.store.exam_results.find(provider=pv, domain=domain),
            [r for r in self._published if r.provider == pv and r.domain == domain],
        )
        return standing(rows, domain, model or self.model, exam=self._exams.get(domain))

    def passed(self, domain: Domain) -> bool:
        return all(self.standing(domain, p, m).passed for p, m in self.models)

    def split(self, domains: Sequence[Domain]) -> tuple[list[Domain], list[Domain]]:
        if not self.required:
            return list(domains), []
        on: list[Domain] = []
        off: list[Domain] = []
        for d in domains:
            (on if self.passed(d) else off).append(d)
        return on, off


@dataclass
class LoopSettings:
    max_iterations: int = 6
    """Safety cap on iterations; reaching it stops the loop as a budget stop."""
    max_attempts_per_hypothesis: int = 2
    max_new_hypotheses_per_iteration: int = 8
    max_reinvestigations: int = 1
    """How many times a hypothesis can be sent back to investigation by the self-answer gate."""
    open_reasoning_slots: int = 3
    """Of the new hypotheses an iteration takes, how many are kept for open reasoning (the
    model's own, target-specific ones) when pack checks alone would fill the cap."""


class LoopReport(QMModel):
    """What happened in a run beyond the stored records: the transparency log."""

    review_id: str
    gate_state: str | None = None
    gate_reasons: list[str] = Field(default_factory=list)
    screening: list[Screening] = Field(default_factory=list)
    held_question_texts: list[str] = Field(default_factory=list)
    """Screened questions held back by the attention budget."""
    tool_calls: list[dict[str, object]] = Field(default_factory=list)
    unanswerable: dict[str, str] = Field(default_factory=dict)
    presentations_dropped: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> why the question's chart, table or other format was refused."""
    points_dropped: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> why places its question named (files, lines, pages) were not kept."""
    memory: dict[str, Any] | None = None
    """What memory carried over, marked stale, deduplicated or reopened."""
    step_failures: list[str] = Field(default_factory=list)
    """Model steps that failed (errored, refused, filled the context window or did not
    validate). The review went on without them and says so in its ``error``."""
    unwritten: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> why no question could be written for it."""
    plain_written: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> why its question was written without a model (the budget left no
    call for it): plain wording from what its tools found, labelled as such."""
    tested_first: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> tested calculations offered in place of code its plan wrote, and
    whether the next plan used them (tested calculations come first; code is computed ad
    hoc)."""
    wording_refused: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> why the numbers gate refused its question, when no other question
    for it got through: the concern is left without a question, and the result says so."""


@dataclass
class ReviewEngine:
    """Everything one review run needs. Build one per review (components hold per-run state)."""

    framer: Framer
    generators: Sequence[HypothesisGenerator]
    investigator: Investigator
    evaluator: Evaluator
    asker: Asker
    meter: BudgetMeter
    toolbox: ToolBox | None = None
    stop_rule: StopRule = field(default_factory=DefaultStopRule)
    self_answer: SelfAnswerCheck | None = None
    clarifier: Clarifier = field(default_factory=DefaultClarifier)
    exam_policy: ExamPolicy | None = None
    tool_fact_gaps: Callable[[Hypothesis], list[str]] | None = None
    settings: LoopSettings = field(default_factory=LoopSettings)
    cancel_event: threading.Event | None = None
    log_dir: Path | None = None
    """Where to write the transparency log (in the data folder; never inside a repo)."""
    memory: MemoryHooks | None = None
    """Memory across reviews: resume, stale propagation, prior answers, dedup and reopens."""
    priorities: Sequence[Priority] = ()
    """The user's priorities: hypotheses and questions touching one are raised to its severity."""
    sharpener: Sharpener | None = None
    """Rewrites a vague question once so it names what is involved and what it could cause."""
    question_style: Sequence[str] = ()
    """The user's own guidance on how questions should be written (``settings.question_style``),
    shown with what their answers and taps say to the steps that write questions."""
    scope: ReviewScope | None = None
    """Topics and files the user asked this review to cover or leave out (with their
    standing defaults). Files are enforced by the connectors; topics here."""
    source_check: SourceCheck | None = None
    """Checks the sources the review needs before any model call, and raises each gap as a
    question shown first (``review/sources.py``). ``None`` skips it (replays)."""
    language: str | None = None
    """The language questions are written in (``display.question_language``)."""


class ReviewLoop:
    """Runs one review to completion and stores every record it produces."""

    def __init__(self, store: Store, engine: ReviewEngine) -> None:
        self.store = store
        self.engine = engine
        self._attempts: Counter[str] = Counter()
        self._bounces: Counter[str] = Counter()
        self._tried_out: set[str] = set()
        """Hypotheses whose last investigation gathered nothing new: their tools are tried
        out, so a missing tool fact is no reason to send their question back again."""
        self._generation_failed = False
        self._failing_iterations = 0
        """Iterations in a row whose reads and calculations all failed."""
        self.report: LoopReport | None = None
        self._source_asked: list[str] = []
        """Questions the source check asked in this review."""
        self._source_carried: list[str] = []
        """Earlier source questions still open about a problem it found again."""
        self._source_problems: list[SourceProblem] = []
        self._source_fps: set[str] = set()

    # -- public -------------------------------------------------------------------------

    async def run(self, review_id: str) -> Review:
        store, engine = self.store, self.engine
        review = store.reviews.require(review_id)
        if review.status not in (ReviewStatus.QUEUED, ReviewStatus.RUNNING):
            raise ReviewStateError(
                tr(
                    "review {id} is {status}; start a new one",
                    id=review_id,
                    status=term(review.status),
                )
            )
        self.report = LoopReport(review_id=review_id)
        if review.status is ReviewStatus.QUEUED:
            review = self._save_review(
                review, status=ReviewStatus.RUNNING, started_at=review.started_at or utcnow()
            )
        target = store.targets.require(review.target_id)
        ctx: ReviewContext | None = None
        try:
            if engine.source_check is not None:
                review, stopped = await self._check_sources(review, target)
                if stopped:
                    return review
            ctx = await engine.framer.frame(review, target)
            ctx = self._persist_frame(ctx)
            if engine.question_style:
                ctx.writing = ctx.writing.model_copy(
                    update={"guidance": list(engine.question_style)}
                )
            if engine.memory is not None:
                ctx = engine.memory.after_frame(ctx)
            if engine.scope is not None and (engine.scope.domains or engine.scope.skip_domains):
                # Before the exam gate, so a topic the user left out reads as theirs.
                ctx.domains, ctx.left_out = apply_domains(engine.scope, ctx.domains)
            if engine.exam_policy is not None:
                on, off = engine.exam_policy.split(ctx.domains)
                ctx.domains = on
                ctx.skipped_domains = _unique([*ctx.skipped_domains, *off])
            gate = self._gate(ctx)
            if gate.holds_loop:
                return await self._finish_clarifying(ctx, gate)
            stop = await self._iterate(ctx, generate=True)
            return await self._ask_and_finish(ctx, stop)
        except ReviewCancelledError:
            return self._finish_cancelled(review_id, ctx)
        except BudgetExhaustedError as exc:  # spent before the loop could start
            return self._fail(review_id, f"budget spent before the target was mapped: {exc}")
        except StepError as exc:
            # An expected failure (the model is unreachable, refused or answered nonsense):
            # its message says what happened, so no traceback.
            log.warning("review %s failed: %s", review_id, exc)
            return self._fail(review_id, f"{type(exc).__name__}: {exc}")
        except Exception as exc:
            log.exception("review %s failed", review_id)
            return self._fail(review_id, f"{type(exc).__name__}: {exc}")
        finally:
            self._write_report()

    # -- sources ------------------------------------------------------------------------

    async def _check_sources(self, review: Review, target: Target) -> tuple[Review, bool]:
        """The source check, before any model call. Returns the review and whether it
        stopped there (nothing of the target could be read). A check that breaks is logged
        and the review goes on as it would have without it."""
        check = self.engine.source_check
        assert check is not None
        self._check_cancel(review.id)
        try:
            found = await check.before(target)
            review = self._record_sources(review, target, found)
        except BudgetExhaustedError:
            raise
        except Exception:
            log.exception("source check failed for review %s; reviewing without it", review.id)
            return review, False
        if not check.whole_target:
            return review, False
        names = item_sep().join(_problem_line(p) for p in self._source_problems[:5])
        if any(p.question_id for p in self._source_problems):
            note = tr(
                "It could not read the target itself, so no model was asked anything: "
                "{sources}. The first question says how to fix it; then review again.",
                sources=names,
            )
        else:  # asked and answered before, and it has not read fine since: not asked again
            note = tr(
                "It could not read the target itself, so no model was asked anything: "
                "{sources}. Its question was answered before and is not asked again until "
                "the source reads fine; the fix in that question still applies.",
                sources=names,
            )
        log.info("review %s stopped before any model call: %s", review.id, names)
        return (
            self._save_review(
                review,
                status=ReviewStatus.FAILED,
                finished_at=utcnow(),
                budget_used=self.engine.meter.usage(),
                error=note[:4000],
                **self._source_fields(),
            ),
            True,
        )

    def _record_sources(self, review: Review, target: Target, found: Sequence[Any]) -> Review:
        """Store questions for newly found source problems and keep them on the review."""
        from questionme.review.sources import fingerprint, record

        if not found:
            return review
        done = record(
            self.store,
            review,
            target,
            found,
            language=self.engine.language,
            already=self._source_fps,
        )
        self._source_asked += [i for i in done.asked if i not in self._source_asked]
        self._source_carried += [i for i in done.carried if i not in self._source_carried]
        self._source_problems += done.problems
        self._source_fps |= {fingerprint(p.issue, p.source) for p in done.problems}
        return self._save_review(review, **self._source_fields(final=False))

    def _late_sources(self, ctx: ReviewContext) -> None:
        """Source problems in the reads the review made after the check (a source that went
        down or refused the key halfway), and open source questions whose source now reads
        fine marked as possibly settled."""
        check = self.engine.source_check
        if check is None:
            return
        try:
            late = check.after()
            if late:
                ctx.review = self._record_sources(ctx.review, ctx.target, late)
            from questionme.review.sources import mark_recovered

            mark_recovered(self.store, ctx.target.id, check.sources_read(), self._source_problems)
        except Exception:
            log.exception("source check after review %s failed", ctx.review.id)

    def _source_fields(self, *, final: bool = True) -> dict[str, object]:
        """The review's fields the source check fills."""
        check = self.engine.source_check
        if check is None:
            return {}
        fields: dict[str, object] = {"source_problems": list(self._source_problems)}
        if self._source_asked:
            fields["question_ids"] = list(self._source_asked)
        if self._source_carried:
            fields["carried_question_ids"] = list(self._source_carried)
        if final:
            fields["sources_read"] = check.sources_read()
        return fields

    def _sources_note(self) -> str | None:
        """The source problems in a few words, for the review's ``error`` note."""
        if not self._source_problems:
            return None
        return tr(
            "{count} source(s) it needed could not be used as they should: {sources}",
            count=len(self._source_problems),
            sources=item_sep().join(_problem_line(p) for p in self._source_problems[:5]),
        )

    # -- framing ------------------------------------------------------------------------

    def _persist_frame(self, ctx: ReviewContext) -> ReviewContext:
        store = self.store
        review = ctx.review
        if ctx.snapshot is not None:
            snap = ctx.snapshot
            if store.snapshots.get(snap.id) is None:
                if snap.parent_id is None:
                    previous = store.snapshots.find(
                        target_id=ctx.target.id, order_by="taken_at", descending=True, limit=1
                    )
                    if previous:
                        snap = snap.model_copy(update={"parent_id": previous[0].id})
                store.snapshots.add(snap)
            ctx.snapshot = snap
            if review.snapshot_id != snap.id:
                review = self._save_review(review, snapshot_id=snap.id)
        claims = []
        for claim in ctx.claims:
            if store.claims.get(claim.id) is None:
                store.claims.add(claim)
            claims.append(claim)
        ctx.claims = claims
        seeded: list[Hypothesis] = []
        for h in ctx.hypotheses:
            h = h.model_copy(update={"review_id": review.id, "target_id": ctx.target.id})
            if store.hypotheses.get(h.id) is None:
                store.hypotheses.add(h)
            seeded.append(h)
        ctx.hypotheses = seeded
        ctx.review = review
        return ctx

    def _gate(self, ctx: ReviewContext) -> GateAssessment:
        gate = assess(ctx)
        assert self.report is not None
        self.report.gate_state = gate.state.value
        self.report.gate_reasons = gate.reasons
        target = self.store.targets.require(ctx.target.id)
        if target.gate_state is not gate.state:
            try:
                target = self.store.targets.update(
                    target.model_copy(update={"gate_state": gate.state, "updated_at": utcnow()})
                )
            except VersionConflictError:
                target = self.store.targets.require(ctx.target.id)
        ctx.target = target
        return gate

    # -- the loop -----------------------------------------------------------------------

    def _check_cancel(self, review_id: str) -> None:
        if self.engine.cancel_event is not None and self.engine.cancel_event.is_set():
            raise ReviewCancelledError(review_id)
        current = self.store.reviews.get(review_id)
        if current is not None and current.status is ReviewStatus.CANCELLED:
            raise ReviewCancelledError(review_id)

    async def _iterate(self, ctx: ReviewContext, *, generate: bool) -> StopReason:
        engine = self.engine
        while True:
            self._check_cancel(ctx.review.id)
            before = engine.meter.usage()
            number = ctx.iteration_number
            started = utcnow()
            calls_before = len(engine.toolbox.calls) if engine.toolbox else 0
            added: list[str] = []
            changed: list[str] = []
            material = False
            exhausted = False
            try:
                if generate:
                    proposals: list[Hypothesis] = []
                    for generator in engine.generators:
                        # Each generator sees what the ones before it proposed this
                        # iteration (pack checks first), so open reasoning does not
                        # re-propose a pack check's concern in its own words.
                        view = (
                            ctx.model_copy(update={"hypotheses": [*ctx.hypotheses, *proposals]})
                            if proposals
                            else ctx
                        )
                        try:
                            proposals.extend(await generator.propose(view))
                        except StepError as exc:
                            # Nothing it would have proposed was looked at, so no domain of
                            # this review can read "checked, nothing material".
                            self._step_failed(N_("proposing concerns"), exc)
                            self._generation_failed = True
                    for h in self._accept_new(ctx, proposals, number):
                        self.store.hypotheses.add(h)
                        ctx.hypotheses.append(h)
                        added.append(h.id)
                        if h.stake_severity is not Severity.INFO:
                            material = True
                for h in ctx.open_hypotheses():
                    self._check_cancel(ctx.review.id)
                    engine.meter.ensure_loop_available()
                    if await self._investigate_one(ctx, h):
                        changed.append(h.id)
                        if h.stake_severity is not Severity.INFO:
                            material = True
            except BudgetExhaustedError:
                exhausted = True
            iteration = ReviewIteration(
                id=ReviewIteration.make_id(),
                review_id=ctx.review.id,
                number=number,
                started_at=started,
                finished_at=utcnow(),
                budget_used=engine.meter.since(before),
                hypotheses_added=added,
                hypotheses_changed=changed,
                material_change=material,
                summary=self._iteration_summary(ctx, added, changed, exhausted)
                + (f"; {stuck}" if (stuck := self._stuck_on_failed_reads(calls_before)) else ""),
            )
            self.store.review_iterations.add(iteration)
            ctx.iterations.append(iteration)
            if exhausted or engine.meter.loop_exhausted:
                return StopReason.BUDGET
            if stuck:
                # Another round would plan around the same failed reads and pay for the
                # model calls again; nothing it could read would change.
                return StopReason.NO_MATERIAL_CHANGE
            reason = engine.stop_rule.should_stop(ctx, iteration)
            if reason is not None:
                return reason
            if len(ctx.iterations) >= engine.settings.max_iterations:
                return StopReason.BUDGET
            generate = True

    def _accept_new(
        self, ctx: ReviewContext, proposals: Sequence[Hypothesis], number: int
    ) -> list[Hypothesis]:
        seen = {(h.kind, normalize_text(h.statement)) for h in ctx.hypotheses}
        accepted: list[Hypothesis] = []
        for h in proposals:
            key = (h.kind, normalize_text(h.statement))
            if key in seen or any(h.id == x.id for x in ctx.hypotheses):
                continue
            seen.add(key)
            # The user's priorities raise it one step (never lowered): how soon it is
            # investigated, and the severity its question starts from.
            stake = raise_one_step(
                h.stake_severity,
                touched(self.engine.priorities, domains=h.domains, texts=[h.statement, h.stake]),
            )
            accepted.append(
                h.model_copy(
                    update={
                        "stake_severity": stake,
                        "target_id": ctx.target.id,
                        "review_id": ctx.review.id,
                        "iteration": number,
                        "status": HypothesisStatus.OPEN,
                        "evidence_ids": [],
                        "resolution_note": None,
                    }
                )
            )
        accepted = sorted(accepted, key=lambda h: _severity_rank(h.stake_severity))
        cap = self.engine.settings.max_new_hypotheses_per_iteration
        if len(accepted) <= cap:
            return accepted
        # Pack checks cut by the cap are offered again next iteration; open reasoning cut
        # here is lost. Without a share of its own it lost every tie to the pack checks
        # (proposed first), so the target-specific hypotheses were never investigated.
        own = [
            h
            for h in accepted
            if (h.provenance is None or not h.provenance.check_id)
            and h.stake_severity is not Severity.INFO
        ]
        chosen = {h.id for h in own[: min(self.engine.settings.open_reasoning_slots, cap)]}
        for h in accepted:
            if len(chosen) >= cap:
                break
            chosen.add(h.id)
        return [h for h in accepted if h.id in chosen]

    async def _investigate_one(self, ctx: ReviewContext, h: Hypothesis) -> bool:
        engine = self.engine
        new_evidence: list[Evidence] = []
        try:
            gathered = await engine.investigator.investigate(ctx, h)
        except StepError as exc:
            self._step_failed(N_("investigating a concern"), exc)
            gathered = []
        tested_first = getattr(engine.investigator, "tested_first", None)
        if self.report is not None and isinstance(tested_first, dict) and h.id in tested_first:
            # Kept as it happens, so a review that stops early still logs it.
            self.report.tested_first[h.id] = str(tested_first[h.id])
        for ev in gathered:
            if ev.target_id != ctx.target.id or self.store.evidence.get(ev.id) is not None:
                continue
            ev = ev.model_copy(
                update={
                    "snapshot_id": ev.snapshot_id or (ctx.snapshot.id if ctx.snapshot else None)
                }
            )
            if ev.status in (EvidenceStatus.SUPPORTED, EvidenceStatus.CONTRADICTED):
                # Only the evaluator's verdict, applied below, may set these.
                ev = ev.model_copy(update={"status": EvidenceStatus.UNCHECKED})
            self.store.evidence.add(ev)
            ctx.evidence.append(ev)
            new_evidence.append(ev)
        self._attempts[h.id] += 1
        known = {e.id: e for e in ctx.evidence}
        mine = [known[i] for i in h.evidence_ids if i in known] + new_evidence
        try:
            verdict = await engine.evaluator.evaluate(ctx, h, mine)
        except StepError as exc:
            self._step_failed(N_("evaluating a concern"), exc)
            verdict = Verdict(
                hypothesis_id=h.id,
                status=HypothesisStatus.OPEN,
                note=f"The evaluation step failed: {exc}"[:4000],
            )
        # A failed tool call still yields an INSUFFICIENT record; only verified evidence is new.
        gathered_new = any(ev.verification is not None for ev in new_evidence)
        if gathered_new:
            self._tried_out.discard(h.id)
        else:
            self._tried_out.add(h.id)
        updated, finding = self._apply_verdict(ctx, h, verdict, mine, gathered_new)
        stored = self.store.hypotheses.update(updated)
        ctx.hypotheses = [stored if x.id == h.id else x for x in ctx.hypotheses]
        if finding is not None:
            self.store.findings.add(finding)
            ctx.findings.append(finding)
            self._mark_evidence(ctx, finding)
        return stored.status is not h.status

    def _apply_verdict(
        self,
        ctx: ReviewContext,
        h: Hypothesis,
        verdict: Verdict,
        evidence: Sequence[Evidence],
        gathered_new: bool,
    ) -> tuple[Hypothesis, Finding | None]:
        by_id = {e.id: e for e in evidence}
        evidence_ids = _unique([*h.evidence_ids, *(e.id for e in evidence)])
        status = verdict.status if verdict.hypothesis_id == h.id else HypothesisStatus.OPEN
        note = verdict.note
        if status in SETTLED_STATUSES:
            cited = [
                i for i in verdict.evidence_ids if i in by_id and by_id[i].verification is not None
            ]
            if not cited:
                status = HypothesisStatus.OPEN
                note = (
                    "Not settled: the conclusion did not cite evidence a tool produced. " + note
                )[:4000]
            else:
                finding = self._finding(ctx, h, verdict, status, cited)
                return (
                    h.model_copy(
                        update={
                            "status": status,
                            "evidence_ids": evidence_ids,
                            "resolution_note": note,
                            "updated_at": utcnow(),
                        }
                    ),
                    finding,
                )
        if status is HypothesisStatus.OPEN:
            attempts = self._attempts[h.id]
            if attempts >= self.engine.settings.max_attempts_per_hypothesis or not gathered_new:
                status = HypothesisStatus.UNRESOLVED
                reason = (
                    "no tool could gather more evidence"
                    if not gathered_new
                    else f"investigated {attempts} times without settling it"
                )
                note = f"Its tools could not settle this ({reason}). {note}"[:4000]
        return (
            h.model_copy(
                update={
                    "status": status,
                    "evidence_ids": evidence_ids,
                    "resolution_note": note,
                    "updated_at": utcnow(),
                }
            ),
            None,
        )

    def _finding(
        self,
        ctx: ReviewContext,
        h: Hypothesis,
        verdict: Verdict,
        status: HypothesisStatus,
        cited: list[str],
    ) -> Finding:
        calc_refs = set(self.engine.toolbox.calc_results) if self.engine.toolbox else set()
        proposed = verdict.finding
        summary = proposed.summary if proposed is not None else verdict.note
        figures = [f for f in (proposed.figures if proposed else []) if f.calc_ref in calc_refs]
        return Finding(
            id=Finding.make_id(),
            target_id=ctx.target.id,
            review_id=ctx.review.id,
            hypothesis_id=h.id,
            outcome=status,
            summary=summary[:2000],
            severity=h.stake_severity if status is HypothesisStatus.SUPPORTED else Severity.INFO,
            domains=h.domains,
            evidence_ids=cited,
            figures=figures,
        )

    def _mark_evidence(self, ctx: ReviewContext, finding: Finding) -> None:
        new_status = (
            EvidenceStatus.SUPPORTED
            if finding.outcome is HypothesisStatus.SUPPORTED
            else EvidenceStatus.CONTRADICTED
        )
        for i, ev in enumerate(ctx.evidence):
            if ev.id in finding.evidence_ids and ev.verification is not None:
                if ev.status is new_status:
                    continue
                try:
                    stored = self.store.evidence.update(
                        ev.model_copy(update={"status": new_status, "updated_at": utcnow()})
                    )
                except VersionConflictError:
                    continue
                ctx.evidence[i] = stored

    def _stuck_on_failed_reads(self, calls_before: int) -> str | None:
        """Why the loop should stop because its tools are getting nowhere, or ``None``.

        Every tool call of an iteration repeated a read that had already failed, or every
        call failed two iterations in a row: the next iteration would plan around the same
        failures (a postmortem once asked for the same unreadable record about 50 times).
        Iterations that made no tool call (generation only) do not count either way."""
        toolbox = self.engine.toolbox
        if toolbox is None:
            return None
        made = toolbox.calls[calls_before:]
        if not made:
            return None
        if all(c.ok is False for c in made):
            self._failing_iterations += 1
        else:
            self._failing_iterations = 0
            return None
        if all(c.failed_before for c in made):
            return "stopped: every read it planned had already failed"
        if self._failing_iterations >= 2:
            return "stopped: every read failed two iterations in a row"
        return None

    def _iteration_summary(
        self, ctx: ReviewContext, added: list[str], changed: list[str], exhausted: bool
    ) -> str:
        statuses = Counter(h.status.value for h in ctx.hypotheses if h.id in changed)
        parts = [f"{len(added)} new hypotheses"]
        if statuses:
            parts.append(", ".join(f"{n} {s}" for s, n in sorted(statuses.items())))
        open_left = len(ctx.open_hypotheses())
        if open_left:
            parts.append(f"{open_left} still open")
        if exhausted:
            parts.append("budget spent mid-iteration")
        return "; ".join(parts)

    # -- asking -------------------------------------------------------------------------

    def _gates(self) -> QualityGates:
        engine = self.engine
        toolbox = engine.toolbox
        return QualityGates(
            # With memory, earlier reviews are matched by memory (dedup, carry, reopen), which
            # also catches rewordings; the gates' exact-text novelty check would pre-empt it.
            store=None if engine.memory is not None else self.store,
            self_answer=engine.self_answer,
            tool_fact_gaps=engine.tool_fact_gaps,
            untrusted_texts=(lambda: toolbox.untrusted_texts) if toolbox else None,
            calc_refs=(lambda: set(toolbox.calc_results)) if toolbox else None,
            may_reinvestigate=lambda hid: (
                self._bounces[hid] < engine.settings.max_reinvestigations
                and not engine.meter.loop_exhausted
            ),
            reinvestigated=lambda hid: self._bounces[hid] > 0,
            tools_tried_out=lambda hid: hid in self._tried_out,
            priorities=engine.priorities,
            sharpener=engine.sharpener,
            may_sharpen=lambda: not engine.meter.exhausted,
            calc_numbers=(lambda refs: _tested_numbers(toolbox, refs)) if toolbox else None,
        )

    async def _ask_and_finish(self, ctx: ReviewContext, stop: StopReason) -> Review:
        engine = self.engine
        gates = self._gates()
        assert self.report is not None
        # Questions screened in an earlier pass are kept: a later pass asks only about the
        # hypotheses sent back to investigation (and any the second look added), so a failed
        # or refused later ask never loses what the first pass wrote, and nothing is paid
        # for twice.
        kept: list[Question] = []
        asked_ids: set[str] = set()
        while True:
            self._check_cancel(ctx.review.id)
            gate = self._gate(ctx)
            if gate.holds_loop:
                return await self._finish_clarifying(ctx, gate, stop=stop)
            asked = [
                h
                for h in ctx.askable_hypotheses()
                if h.stake_severity is not Severity.INFO and h.id not in asked_ids
            ]
            asked_ids.update(h.id for h in asked)
            candidates = await self._ask(ctx, asked) if asked else []
            candidates = [self._complete_question(ctx, q) for q in candidates]
            screened = await gates.screen(ctx, gate, candidates)
            self.report.screening.extend(screened.log)
            kept = self._merge_screened(kept, screened.accepted)
            if screened.reinvestigate and stop is not StopReason.USER_CANCELLED:
                for hid, plan in screened.reinvestigate.items():
                    self._reopen(ctx, hid, plan)
                    asked_ids.discard(hid)
                again = await self._iterate(ctx, generate=False)
                # A budget or iteration-cap stop stays on record: the short second look
                # after it does not make the review one that ran to completion.
                if stop is not StopReason.BUDGET:
                    stop = again
                self._close_reopened(ctx, list(screened.reinvestigate))
                continue
            break
        written_for = {q.hypothesis_id for q in kept}
        for entry in self.report.screening:
            if (
                entry.gate is QualityGate.NUMBERS
                and entry.action is GateAction.DROPPED
                and entry.hypothesis_id
                and entry.hypothesis_id not in written_for
            ):
                self.report.wording_refused[entry.hypothesis_id] = entry.reason[:500]
        dropped = getattr(engine.asker, "presentations_dropped", None)
        if isinstance(dropped, dict):
            self.report.presentations_dropped = {str(k): str(v) for k, v in dropped.items()}
        for entry in self.report.screening:  # and the ones the quality gate took off
            if entry.gate is QualityGate.PRESENTATION and entry.hypothesis_id:
                self.report.presentations_dropped[entry.hypothesis_id] = entry.reason[:500]
        points_dropped = getattr(engine.asker, "points_dropped", None)
        if isinstance(points_dropped, dict):
            self.report.points_dropped = {str(k): str(v) for k, v in points_dropped.items()}
        unanswerable = getattr(engine.asker, "unanswerable", None)
        if isinstance(unanswerable, dict):
            self.report.unanswerable = {str(k): str(v) for k, v in unanswerable.items()}
            for hid, reason in self.report.unanswerable.items():
                self._note_unknown(ctx, hid, reason)
        accepted, plan = self._remember(ctx, kept)
        # A reopened question asks for attention like a new one, so it counts against the
        # same budget (a critical, evidence-backed one still always surfaces).
        reopening = plan.reopening() if plan is not None else []
        shown, held = select(ctx.review, [*accepted, *reopening])
        self.report.held_question_texts = [q.text for q in held]
        if plan is not None and reopening:
            reopen_ids = {q.id for q in reopening}
            plan.hold_reopens({q.id for q in shown if q.id in reopen_ids})
            shown = [q for q in shown if q.id not in reopen_ids]
        return self._finish(ctx, stop, shown, plan)

    def _step_failed(self, step: str, exc: Exception) -> None:
        """Record a failed model step: the review goes on, and its result says so."""
        assert self.report is not None
        log.warning("%s failed: %s", step, exc)
        line = labelled(tr(step), str(exc))[:500]  # step is an N_() name
        if line not in self.report.step_failures:
            self.report.step_failures.append(line)

    async def _ask(self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]) -> list[Question]:
        """Questions for ``hypotheses``, without one failed answer losing all of them.

        Every question is written in one call, so a refusal, an answer cut off at its length
        limit or a full context window (often caused by one concern, or by how many there are)
        lost them all. A failed call is tried again in halves, and a concern the model skipped
        is asked once more on its own, within :data:`ASK_RETRIES` extra calls.

        Concerns are asked most severe first. A call the budget refuses (refused before it is
        sent, so it costs nothing) is tried again in halves down to one concern at a time, as a
        smaller prompt may fit what is left. A concern no call could be afforded for still gets
        a plain question written without a model from what its tools found
        (``LoopReport.plain_written``): on 2026-12-09 a review that found 14 concerns ended with
        none asked. What still has no question is recorded (``LoopReport.unwritten``) and named
        in the review's result.
        """
        assert self.report is not None
        asker = self.engine.asker
        batches = [by_stake(hypotheses)]
        retries = 0
        retried_skips = False
        refusals = 0
        refused: BudgetExhaustedError | None = None
        out: list[Question] = []
        unaffordable: list[Hypothesis] = []
        while batches:
            batch = batches.pop(0)
            try:
                got = await asker.ask(ctx, batch)
            except BudgetExhaustedError as exc:
                refusals += 1
                refused = exc
                if (
                    len(batch) > 1
                    and self.engine.meter.halted is None
                    and refusals <= 2 * len(hypotheses)
                ):
                    log.info("writing %d questions does not fit the budget; halves", len(batch))
                    half = len(batch) // 2
                    batches[:0] = [batch[:half], batch[half:]]
                    continue
                for h in batch:
                    self.report.unwritten[h.id] = tr(
                        "the budget ran out first: {error}", error=exc
                    )[:500]
                unaffordable += batch
                if self.engine.meter.halted is not None:
                    # A spend cap from settings: nothing more may be spent, so no smaller
                    # call is tried; the rest get plain questions too.
                    for b in batches:
                        for h in b:
                            self.report.unwritten[h.id] = tr(
                                "the budget ran out first: {error}", error=exc
                            )[:500]
                        unaffordable += b
                    batches = []
                continue
            except StepError as exc:
                if len(batch) > 1 and retries + 2 <= ASK_RETRIES:
                    retries += 2
                    log.info("writing %d questions failed; trying again in halves", len(batch))
                    half = len(batch) // 2
                    batches += [batch[:half], batch[half:]]
                    continue
                self._step_failed(N_("writing questions"), exc)
                for h in batch:
                    self.report.unwritten[h.id] = str(exc)[:500]
                continue
            out += got
            answered = {q.hypothesis_id for q in got} | set(getattr(asker, "unanswerable", {}))
            for hid in answered:
                if hid:
                    self.report.unwritten.pop(hid, None)
            skipped = [h for h in batch if h.id not in answered]
            if not skipped:
                continue
            if not retried_skips and retries < ASK_RETRIES:
                retried_skips = True
                retries += 1
                batches.append(skipped)
                continue
            for h in skipped:
                self.report.unwritten[h.id] = tr("the model wrote no question for it")
        out += self._plain_questions(ctx, unaffordable)
        if refused is not None and any(h.id in self.report.unwritten for h in unaffordable):
            self._step_failed(N_("writing questions"), refused)
        return out

    def _plain_questions(
        self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]
    ) -> list[Question]:
        """Questions written without a model for concerns the budget left no call for."""
        assert self.report is not None
        plain = getattr(self.engine.asker, "plain", None)
        if not callable(plain):
            return []
        out: list[Question] = []
        for h in hypotheses:
            try:
                q = plain(ctx, h)
            except Exception:  # a plain question is a fallback: it never fails the review
                log.exception("plain question for %s failed", h.id)
                continue
            if not isinstance(q, Question):
                continue
            out.append(q)
            self.report.plain_written[h.id] = self.report.unwritten.pop(h.id, "")
        return out

    def _target_unread(self, ctx: ReviewContext) -> bool:
        """True when the target is something a connector reads (or a Mingstreet name) and the
        review holds nothing read from it: its questions could not be checked against it."""
        if ctx.snapshot is not None and ctx.snapshot.items:
            return False
        locator = ctx.target.locator
        if locator.startswith(MINGSTREET_SCHEME) or target_reads(ctx.target):
            return True  # a decision that names what to read counts the reads it named
        toolbox = self.engine.toolbox
        return toolbox is not None and toolbox.can_read(locator)

    def _incomplete_note(self, ctx: ReviewContext, shown: Sequence[Question]) -> str | None:
        """What a failed step left undone, for the review's ``error``. ``None`` if nothing."""
        assert self.report is not None
        unread = self._target_unread(ctx)
        if (
            not self.report.step_failures
            and not self.report.unwritten
            and not self.report.wording_refused
            and not self.report.plain_written
            and not unread
        ):
            return None
        parts: list[str] = []
        if unread:
            parts.append(
                tr(
                    "it could not read the target itself, so nothing it asks was checked "
                    "against the target's own data"
                )
            )
        if self._generation_failed:
            parts.append(tr("proposing concerns failed, so parts of the target were not looked at"))
        shown_for = {q.hypothesis_id for q in shown}
        lost = [
            h
            for h in by_stake(ctx.hypotheses)
            if h.id in self.report.unwritten
            and h.id not in shown_for
            and h.stake_severity is not Severity.INFO
        ]
        if lost:
            parts.append(
                tr(
                    "{count} concern(s) it found have no question because writing one failed: "
                    "{concerns}",
                    count=len(lost),
                    concerns=item_sep().join(
                        f"[{term(h.stake_severity)}] {h.statement[:200]}" for h in lost[:5]
                    ),
                )
            )
        plain = [h for h in ctx.hypotheses if h.id in self.report.plain_written]
        if plain:
            parts.append(
                tr(
                    "its budget ran out before {count} question(s) could be worded, so they "
                    "were written without a model, in plain words from what it found",
                    count=len(plain),
                )
            )
        refused = [
            h
            for h in by_stake(ctx.hypotheses)
            if h.id in self.report.wording_refused
            and h.id not in shown_for
            and h.id not in self.report.unwritten
            and h.stake_severity is not Severity.INFO
        ]
        if refused:
            parts.append(
                tr(
                    "{count} concern(s) it found have no question because the question showed "
                    "numbers no calculation or source gave: {concerns}",
                    count=len(refused),
                    concerns=item_sep().join(
                        f"[{term(h.stake_severity)}] {h.statement[:200]}" for h in refused[:5]
                    ),
                )
            )
        if (
            not parts
            and not self.report.step_failures
            and not self.report.unwritten
            and not self.report.plain_written
        ):
            return None  # every refused one is a minor concern or got a question after all
        if not parts:
            parts.append(
                tr("some concerns were judged without the investigation or check they needed")
            )
        failed = item_sep().join(self.report.step_failures[:3]) or (
            tr("the model wrote no question")
            if self.report.unwritten
            else tr("the review's budget ran out before its questions were worded")
            if self.report.plain_written
            else tr("the numbers check refused the question's wording")
            if self.report.wording_refused
            else tr(
                "nothing of the target could be read: every read failed, was refused or was "
                "too large (see the review's log)"
            )
        )
        sentences = ("。" if current() == ZH_CN else ". ").join(parts)
        return tr(
            "Incomplete: {parts}. What failed: {failed}. Review again.",
            parts=sentences,
            failed=failed,
        )[:4000]

    def _merge_screened(self, kept: Sequence[Question], new: Sequence[Question]) -> list[Question]:
        """Questions kept from earlier passes plus this pass's, without a word-for-word repeat."""
        assert self.report is not None
        out = list(kept)
        seen = {normalize_text(q.text) for q in out}
        for q in new:
            key = normalize_text(q.text)
            if key in seen:
                self.report.screening.append(
                    Screening(
                        gate=QualityGate.NOVELTY,
                        action=GateAction.DROPPED,
                        hypothesis_id=q.hypothesis_id,
                        question_text=q.text[:1000],
                        reason="duplicate within this review",
                    )
                )
                continue
            seen.add(key)
            out.append(q)
        return out

    def _remember(
        self, ctx: ReviewContext, accepted: Sequence[Question]
    ) -> tuple[list[Question], MemoryPlan | None]:
        """Match screened questions against earlier ones (dedup, carry, reopen)."""
        if self.engine.memory is None:
            return list(accepted), None
        plan = self.engine.memory.dedupe(ctx, accepted)
        return plan.kept, plan

    def _complete_question(self, ctx: ReviewContext, q: Question) -> Question:
        """Fill the fields the driver owns, whatever the asker wrote in them."""
        update: dict[str, object] = {
            "target_id": ctx.target.id,
            "review_id": ctx.review.id,
            "snapshot_id": ctx.snapshot.id if ctx.snapshot else None,
            "status": "open",
        }
        return Question.model_validate({**q.model_dump(), **update})

    def _reopen(self, ctx: ReviewContext, hid: str, plan: str) -> None:
        current = next((h for h in ctx.hypotheses if h.id == hid), None)
        if current is None:
            return
        self._bounces[hid] += 1
        self._attempts[hid] = 0
        stored = self.store.hypotheses.update(
            current.model_copy(
                update={
                    "status": HypothesisStatus.OPEN,
                    "resolution_note": f"Back to investigation, its tools may answer it: {plan}"[
                        :4000
                    ],
                    "updated_at": utcnow(),
                }
            )
        )
        ctx.hypotheses = [stored if h.id == hid else h for h in ctx.hypotheses]

    def _close_reopened(self, ctx: ReviewContext, hids: Sequence[str]) -> None:
        """A reopened hypothesis gets one more pass; if that did not settle it, ask about it.

        Without this, one left OPEN (the pass found something but not enough, or the budget
        ran out first) would end the review as neither a question nor a finding.
        """
        for hid in hids:
            current = next((h for h in ctx.hypotheses if h.id == hid), None)
            if current is None or current.status is not HypothesisStatus.OPEN:
                continue
            note = "Its tools could not settle this after another look. " + (
                current.resolution_note or ""
            )
            stored = self.store.hypotheses.update(
                current.model_copy(
                    update={
                        "status": HypothesisStatus.UNRESOLVED,
                        "resolution_note": note[:4000],
                        "updated_at": utcnow(),
                    }
                )
            )
            ctx.hypotheses = [stored if h.id == hid else h for h in ctx.hypotheses]

    def _note_unknown(self, ctx: ReviewContext, hid: str, reason: str) -> None:
        current = next((h for h in ctx.hypotheses if h.id == hid), None)
        if current is None or current.status is not HypothesisStatus.UNRESOLVED:
            return
        note = f"{current.resolution_note or ''} Recorded as an unknown: {reason}".strip()
        stored = self.store.hypotheses.update(
            current.model_copy(update={"resolution_note": note[:4000], "updated_at": utcnow()})
        )
        ctx.hypotheses = [stored if h.id == hid else h for h in ctx.hypotheses]

    # -- finishing ----------------------------------------------------------------------

    async def _finish_clarifying(
        self, ctx: ReviewContext, gate: GateAssessment, *, stop: StopReason | None = None
    ) -> Review:
        question = await self.engine.clarifier.clarify(ctx, gate)
        question = self._complete_question(ctx, question)
        gates = QualityGates(
            store=None if self.engine.memory is not None else self.store,
            priorities=self.engine.priorities,
        )
        screened = await gates.screen(ctx, gate, [question])
        assert self.report is not None
        self.report.screening.extend(screened.log)
        accepted, plan = self._remember(ctx, screened.accepted)
        if plan is not None:
            accepted += _still_needed(plan)
        return self._finish(ctx, StopReason.NEEDS_CONTEXT if stop is None else stop, accepted, plan)

    def _finish(
        self,
        ctx: ReviewContext,
        stop: StopReason,
        shown: Sequence[Question],
        plan: MemoryPlan | None = None,
    ) -> Review:
        self._late_sources(ctx)
        stored_ids: list[str] = []
        carried: list[str] = []
        reopened: list[str] = []
        with self.store.transaction():
            for q in shown:
                self.store.questions.add(q)
                stored_ids.append(q.id)
            if self.engine.memory is not None:
                remembered = self.engine.memory.finish(ctx, plan or _empty_plan())
                carried, reopened = remembered.carried_ids, remembered.reopened_ids
        extra_off: list[Domain] = []
        if stop is StopReason.BUDGET:
            # Cut short: a domain nothing was even proposed for was never looked at, so it
            # must not read "checked, nothing material" (its pack checks were still queued).
            touched = {d for h in ctx.hypotheses for d in h.domains}
            extra_off = [d for d in ctx.domains if d not in touched]
        # Not finished either: a material hypothesis still open when the review stopped (never
        # settled or asked), or a pack check that applies but was never proposed. Its domain
        # was only partly looked at, so it must not read "checked, nothing material".
        unfinished = {
            d
            for h in ctx.hypotheses
            if h.status is HypothesisStatus.OPEN and h.stake_severity is not Severity.INFO
            for d in h.domains
        }
        for generator in self.engine.generators:
            pending = getattr(generator, "pending_domains", None)
            if callable(pending):
                found = pending(ctx)
                if isinstance(found, set | frozenset | list | tuple):
                    unfinished |= {d for d in found if isinstance(d, Domain)}
        if self._generation_failed:
            # What a failed step would have proposed was never looked at.
            unfinished |= set(ctx.domains)
        extra_off += [d for d in ctx.domains if d in unfinished and d not in extra_off]
        cov = coverage(ctx, shown, extra_not_inspected=extra_off)
        # A failed step is named in the result. With nothing to show as well, the review
        # failed: "done" with no questions would read as nothing found, and a schedule would
        # stay silent (it reports failed reviews and suppresses empty ones).
        note = self._incomplete_note(ctx, shown)
        sources = self._sources_note()
        if sources and note:
            note = (note + " " + tr("Also: {sources}.", sources=sources))[:4000]
        elif sources and any(p.question_id for p in self._source_problems):
            note = tr(
                "Incomplete: {sources}. The first question says how to fix it.", sources=sources
            )[:4000]
        elif sources:
            note = tr(
                "Incomplete: {sources}. Its question was answered before and is not asked "
                "again until the source reads fine.",
                sources=sources,
            )[:4000]
        # Source questions are shown first, and count as something to show.
        any_shown = bool(shown or self._source_asked or self._source_carried)
        return self._save_review(
            ctx.review,
            status=ReviewStatus.FAILED if note and not any_shown else ReviewStatus.DONE,
            error=note,
            finished_at=utcnow(),
            iterations=len(ctx.iterations),
            budget_used=self.engine.meter.usage(),
            stop_reason=stop,
            finding_ids=[f.id for f in ctx.findings],
            coverage=cov,
            reopened_question_ids=reopened,
            **{
                **self._source_fields(),
                "question_ids": [*self._source_asked, *stored_ids],
                "carried_question_ids": list(dict.fromkeys([*self._source_carried, *carried])),
            },
        )

    def _finish_cancelled(self, review_id: str, ctx: ReviewContext | None) -> Review:
        return self._save_review(
            self.store.reviews.require(review_id),
            status=ReviewStatus.CANCELLED,
            finished_at=utcnow(),
            iterations=len(ctx.iterations) if ctx else 0,
            budget_used=self.engine.meter.usage(),
            stop_reason=StopReason.USER_CANCELLED,
            finding_ids=[f.id for f in ctx.findings] if ctx else [],
            **self._source_fields(),
        )

    def _fail(self, review_id: str, error: str) -> Review:
        sources = self._sources_note()
        if sources:
            error = f"{error} " + tr("Also: {sources}.", sources=sources)
        return self._save_review(
            self.store.reviews.require(review_id),
            status=ReviewStatus.FAILED,
            finished_at=utcnow(),
            budget_used=self.engine.meter.usage(),
            error=error[:4000],
            **self._source_fields(),
        )

    def _save_review(self, review: Review, **changes: object) -> Review:
        """Update the review, retrying on a concurrent change (for example a cancel)."""
        for _ in range(5):
            latest = self.store.reviews.require(review.id)
            if latest.status is ReviewStatus.CANCELLED and changes.get("status") not in (
                None,
                ReviewStatus.CANCELLED,
            ):
                changes = {
                    **changes,
                    "status": ReviewStatus.CANCELLED,
                    "stop_reason": StopReason.USER_CANCELLED,
                }
            updated = Review.model_validate({**latest.model_dump(), **changes})
            try:
                return self.store.reviews.update(updated)
            except VersionConflictError:
                continue
        raise VersionConflictError(f"review {review.id} kept changing; could not save")

    def _write_report(self) -> None:
        report = self.report
        log_dir = self.engine.log_dir
        if report is not None and self.engine.memory is not None:
            report.memory = self.engine.memory.report()
        if report is None or log_dir is None:
            return
        toolbox = self.engine.toolbox
        if toolbox is not None:
            report.tool_calls = [json.loads(c.model_dump_json()) for c in toolbox.calls]
        try:
            log_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            (log_dir / f"{report.review_id}.json").write_text(report.model_dump_json(indent=2))
        except OSError as exc:
            log.warning("could not write the review log: %s", exc)


def is_version_of(exact: str, configured: str) -> bool:
    """True when ``exact`` is ``configured`` itself or a dated snapshot of it.

    Dated snapshots are ``<model>-YYYYMMDD`` and ``<model>@YYYYMMDD`` (Anthropic, Vertex) and
    ``<model>-YYYY-MM-DD`` (OpenAI answers ``gpt-4o`` with ``gpt-4o-2024-08-06``), the same
    suffixes the price table accepts.
    """
    if exact == configured:
        return True
    from questionme.models.mock import MOCK_ALIASES, MOCK_MODEL_VERSION

    if configured in MOCK_ALIASES:  # `setup --provider mock` saves "mock"
        return exact == MOCK_MODEL_VERSION
    dated = r"(?:[-@]\d{8}|-\d{4}-\d{2}-\d{2})"
    return re.fullmatch(re.escape(configured) + dated, exact) is not None


def _tested_numbers(toolbox: ToolBox, refs: Sequence[str]) -> set[str]:
    """Numbers shown by what ``refs`` name: the outputs of tested calculations, and the whole
    of each read (an evidence excerpt keeps only part of it, so a value the record holds
    outside the parts kept, such as an exit rule's -40, was refused although it was read).
    Code the review wrote is left out: its numbers reach a question only as figures
    labelled "computed ad hoc"."""
    from questionme.review.quality import _allowed_numbers, output_numbers
    from questionme.review.tools import item_text
    from questionme.sandbox.base import CodeOrigin

    out: set[str] = set()
    for ref in refs:
        item = toolbox.fetched.get(ref)
        if item is not None:
            out |= _allowed_numbers([item_text(item)])
            continue
        result = toolbox.calc_results.get(ref)
        if result is None or not result.outputs or result.origin is CodeOrigin.MODEL_WRITTEN:
            continue
        out |= output_numbers(result.outputs)
    return out


def _unique[T](items: Sequence[T]) -> list[T]:
    out: list[T] = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


def _empty_plan() -> MemoryPlan:
    from questionme.memory.hooks import MemoryPlan

    return MemoryPlan()


def _still_needed(plan: MemoryPlan) -> list[Question]:
    """The clarifying question memory would drop because an earlier copy was resolved.

    The review cannot start without its answer, so it is asked again rather than dropped:
    otherwise a thumbs up or a Dismiss on it, with no answer, would leave every later review
    stopping with nothing to show.
    """
    from questionme.memory.reopen import Action

    dropped = plan.with_action(Action.DROP_RESOLVED, Action.DROP_NOT_MATERIAL)
    plan.placed = [p for p in plan.placed if p not in dropped]
    return [
        p.candidate.model_copy(
            update={
                "why_it_matters": (
                    "The review cannot start without this, and it still has no answer to it: "
                    "tap Answer (or review with --intent) and the next review starts. "
                    + p.candidate.why_it_matters
                )[:2000]
            }
        )
        for p in dropped
    ]


def _severity_rank(severity: Severity) -> int:
    from questionme.schemas import SEVERITY_RANK

    return SEVERITY_RANK[severity]


def review_log_path(log_dir: Path, review_id: str) -> Path:
    return log_dir / f"{review_id}.json"


__all__ = [
    "Clarifier",
    "DefaultClarifier",
    "ExamPolicy",
    "LoopReport",
    "LoopSettings",
    "ReviewCancelledError",
    "ReviewEngine",
    "ReviewLoop",
    "ReviewStateError",
    "review_log_path",
]


def _problem_line(problem: SourceProblem) -> str:
    """``label (reason)`` for a source problem, in the current language."""
    from questionme.review.sources import problem_line

    return problem_line(problem)
