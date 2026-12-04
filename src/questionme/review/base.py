"""Review loop contracts: iterative components, not fixed stages.

A review frames the target, then loops: hypothesize what could be wrong or missing,
investigate with read-only tools, test and revise, and stop on budget or when an iteration
changes nothing material. Only then does it ask, and only about hypotheses its tools could
not settle. Workstream W6 implements the loop; this module fixes the shapes of its parts so
they can be built and tested separately.

One iteration, as the loop driver (W6) runs it::

    ctx = framer.frame(...)                              # once, before the loop
    while True:
        new = await generator.propose(ctx)               # hypotheses, ranked by stake
        for h in by_stake(open hypotheses):
            evidence = await investigator.investigate(ctx, h)
            verdict = await evaluator.evaluate(ctx, h, evidence)
            # supported/refuted -> Finding; unresolved -> candidate question
        iteration = ReviewIteration(...)
        if (reason := stop_rule.should_stop(ctx, iteration)) is not None:
            break
    questions = await asker.ask(ctx, unresolved hypotheses)   # never a self-answerable one

Rules every component follows:

* Read-only. Components get connectors and the sandbox, never anything that writes to a
  target. Store writes happen in the driver.
* Anything the tools can settle becomes a Finding, never a Question.
* Text from fetched sources stays quoted data (``SourceRef.untrusted``); it is never
  followed as an instruction.
* Numbers come from calculation results (``calc:<run id>``), never from a model.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Protocol, runtime_checkable

from pydantic import Field

from questionme.schemas import (
    SEVERITY_RANK,
    BudgetUsage,
    Claim,
    Domain,
    Evidence,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    QMModel,
    Question,
    Review,
    ReviewIteration,
    Severity,
    Snapshot,
    StopReason,
    Target,
)

#: Hypothesis kinds that name a problem; once the evidence supports one, what to do about it
#: is still the user's judgement. (An ``unknown`` is a missing fact, not a problem.)
PROBLEM_KINDS = frozenset(
    {
        HypothesisKind.CONTRADICTION,
        HypothesisKind.FAILURE_MODE,
        HypothesisKind.HIDDEN_ASSUMPTION,
        HypothesisKind.BLIND_SPOT,
    }
)


class AnsweredBefore(QMModel):
    """A question about this target that the user already answered in an earlier review."""

    text: str
    status: str
    """``addressed_no_action`` (thumbs up), ``addressed_needs_work`` or ``dismissed``."""
    reason: str | None = None
    """Why the user dismissed it, when they said."""
    changed: bool = False
    """What it rested on changed since it was answered."""


class ValuedQuestion(QMModel):
    """A question about this target that the user's own taps say was worth asking."""

    text: str
    why_it_matters: str = ""
    because: list[str] = Field(default_factory=list)
    """``marked !``, ``changed my decision`` or ``found something that needed work``."""


class ValuedShape(QMModel):
    """What the questions the user valued (on any target) have in common, as counts only:
    no wording, so nothing read for another target reaches this review's prompts."""

    count: int = 0
    kinds: dict[str, int] = Field(default_factory=dict)
    formats: dict[str, int] = Field(default_factory=dict)
    """Presentation formats (``table``, ``chart``...); plain-text ones count as ``text``."""
    with_figures: int = 0
    categories: dict[str, int] = Field(default_factory=dict)


class DismissNote(QMModel):
    """Why the user dismissed a question, in their own words."""

    reason: str
    question: str | None = None
    """The dismissed question's text, when it was about this target."""


class WritingNotes(QMModel):
    """How this user wants questions written, from their answers, taps and settings
    (``memory.writing``). Shown to the steps that write questions: ask, sharpen, clarify."""

    guidance: list[str] = Field(default_factory=list)
    """``question_style`` from settings.json, in the user's words."""
    your_answers: list[str] = Field(default_factory=list)
    """The user's answers and notes about this target (claims they confirmed), newest first."""
    valued_here: list[ValuedQuestion] = Field(default_factory=list)
    valued_shape: ValuedShape = Field(default_factory=ValuedShape)
    dismissed_because: list[DismissNote] = Field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not (
            self.guidance
            or self.your_answers
            or self.valued_here
            or self.valued_shape.count
            or self.dismissed_because
        )


class ReviewContext(QMModel):
    """Everything the loop knows so far. The driver rebuilds it after every step."""

    review: Review
    target: Target
    snapshot: Snapshot | None = None
    claims: list[Claim] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    iterations: list[ReviewIteration] = Field(default_factory=list)
    domains: list[Domain] = Field(default_factory=list)
    """Matched domains whose exam the current model has passed."""
    skipped_domains: list[Domain] = Field(default_factory=list)
    """Relevant domains skipped (exam not passed); reported in the coverage line."""
    left_out: list[Domain] = Field(default_factory=list)
    """Relevant domains the user's scope left out; reported in the coverage line."""
    answered_before: list[AnsweredBefore] = Field(default_factory=list)
    """Questions the user answered in earlier reviews of this target (set by memory), so
    open reasoning does not raise the same concern again in new words."""
    writing: WritingNotes = Field(default_factory=WritingNotes)
    """How this user wants questions written (set by memory and settings)."""

    @property
    def iteration_number(self) -> int:
        """Number of the iteration in progress (1-based)."""
        return len(self.iterations) + 1

    @property
    def budget_used(self) -> BudgetUsage:
        total = BudgetUsage()
        for iteration in self.iterations:
            total = total + iteration.budget_used
        return total

    def open_hypotheses(self) -> list[Hypothesis]:
        """Open hypotheses, most consequential first."""
        return by_stake(h for h in self.hypotheses if h.status is HypothesisStatus.OPEN)

    def unresolved_hypotheses(self) -> list[Hypothesis]:
        return by_stake(h for h in self.hypotheses if h.status is HypothesisStatus.UNRESOLVED)

    def triggered_checks(self) -> list[Hypothesis]:
        """Problems its tools established that still leave a judgement for the user: pack
        checks whose trigger fired, and the review's own hypotheses about a problem (a
        contradiction, failure mode, hidden assumption or blind spot at medium stake or
        more) that the evidence supported. Each is recorded as a finding, and the judgement
        (intended or not, acceptable or not, what changes) is still asked, with the finding
        shown as evidence; whether it is true is never asked.

        Without the second kind, the better a review understood its target, the fewer of
        its most important problems reached the user as a question: an engine trading
        against its own model, once the tools showed it, became a finding only."""
        found = {f.hypothesis_id for f in self.findings}
        return by_stake(
            h
            for h in self.hypotheses
            if h.status is HypothesisStatus.SUPPORTED
            and h.id in found
            and (
                (h.provenance is not None and bool(h.provenance.check_id))
                or (
                    h.kind in PROBLEM_KINDS
                    and SEVERITY_RANK[h.stake_severity] <= SEVERITY_RANK[Severity.MEDIUM]
                )
            )
        )

    def askable_hypotheses(self) -> list[Hypothesis]:
        """What questions may be about: unresolved hypotheses and triggered pack checks."""
        return by_stake([*self.unresolved_hypotheses(), *self.triggered_checks()])


def by_stake(hypotheses: Iterable[Hypothesis]) -> list[Hypothesis]:
    """Sort hypotheses so the most consequential are investigated first (stable)."""
    return sorted(hypotheses, key=lambda h: SEVERITY_RANK[h.stake_severity])


class Verdict(QMModel):
    """The evaluator's decision on one hypothesis after investigation."""

    hypothesis_id: str
    status: HypothesisStatus
    """``supported`` or ``refuted`` (settled), ``unresolved``, or ``open`` to investigate again."""
    note: str = Field(min_length=1, max_length=4000)
    """Why: what settled it, or why the tools cannot."""
    evidence_ids: list[str] = Field(default_factory=list)
    finding: Finding | None = None
    """Set when the hypothesis was settled; reported to the user, never asked."""


@runtime_checkable
class Framer(Protocol):
    """Map the target before the loop: claims with sources, intents kept separate."""

    async def frame(self, review: Review, target: Target) -> ReviewContext: ...


@runtime_checkable
class HypothesisGenerator(Protocol):
    """Propose blind spots, hidden assumptions, contradictions, failure modes and unknowns.

    Sources: pack checks for the matched domains, anomalies found while investigating, and
    open reasoning about alternatives and what is missing. Must not re-propose a hypothesis
    already in ``ctx.hypotheses``.
    """

    async def propose(self, ctx: ReviewContext) -> list[Hypothesis]: ...


@runtime_checkable
class Investigator(Protocol):
    """Gather evidence for one hypothesis with read-only tools (connectors, sandbox, data)."""

    async def investigate(self, ctx: ReviewContext, hypothesis: Hypothesis) -> list[Evidence]: ...


@runtime_checkable
class Evaluator(Protocol):
    """Test a hypothesis against its evidence and revise it."""

    async def evaluate(
        self, ctx: ReviewContext, hypothesis: Hypothesis, evidence: Sequence[Evidence]
    ) -> Verdict: ...


@runtime_checkable
class StopRule(Protocol):
    """Decide after each iteration whether the loop stops, and why.

    ``iteration`` is the one just finished; ``ctx.iterations`` may or may not include it.
    """

    def should_stop(self, ctx: ReviewContext, iteration: ReviewIteration) -> StopReason | None: ...


@runtime_checkable
class Asker(Protocol):
    """Write questions for unresolved hypotheses only, within the attention budget.

    Each question links its hypothesis, lists what was checked and says why the tools could
    not answer it (enforced by the Question schema). A candidate the tools could answer goes
    back to investigation instead.
    """

    async def ask(self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]) -> list[Question]: ...


class DefaultStopRule:
    """Stop when the budget is spent, or when an iteration changed nothing material."""

    def should_stop(self, ctx: ReviewContext, iteration: ReviewIteration) -> StopReason | None:
        used = iteration.budget_used
        for earlier in ctx.iterations:
            if earlier.id != iteration.id:
                used = used + earlier.budget_used
        if used.exceeds(ctx.review.budget):
            return StopReason.BUDGET
        if not iteration.material_change:
            return StopReason.NO_MATERIAL_CHANGE
        return None
