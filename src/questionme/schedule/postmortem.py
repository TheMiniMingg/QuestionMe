"""Postmortems from closed trades and journal outcomes.

When a trade closes or a journal call is marked, QuestionMe:

1. records the outcome as a :class:`~questionme.schemas.Decision` (what happened, from the
   source's own numbers, never a model's);
2. for a loss past the threshold (or a call marked wrong), logs a
   :class:`~questionme.schemas.Problem` reported by the scheduler, with the earlier questions
   that may have named it as *suggestions*. Only the user links a problem to a question, so
   the caught-before rate counts it only once the user decides;
3. queues a short postmortem review of the outcome (what was assumed at entry, what the
   outcome shows, what to check next time), delivered in the next digest.

Each outcome is handled once (keyed by the source's trade or entry id).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from questionme.i18n import item_sep, labelled, tr
from questionme.memory.problems import ProblemError, log_problem
from questionme.review.service import record_decision, resolve_target
from questionme.review.untrusted import clean
from questionme.schedule.jobs import SCHEDULER, JobContext
from questionme.schemas import (
    Actor,
    ActorKind,
    DecisionKind,
    QuestionStatus,
    ReviewDepth,
    Severity,
    Target,
    utcnow,
)

DONE_KEY = "postmortems_done"
MAX_REMEMBERED = 2000


@dataclass
class Outcome:
    key: str
    """Stable id from the source (trade id, journal entry id)."""
    title: str
    """Short name, such as ``NKE put (Top Picks)``."""
    kind: DecisionKind
    instrument: str | None
    closed_at: datetime | None
    result_pct: float | None = None
    """Result from the source, in percent."""
    verdict: str | None = None
    """For journal calls: right, wrong or mixed."""
    facts: dict[str, Any] = field(default_factory=dict)
    """Source facts shown in the postmortem (entry, exit, reason...)."""
    related_locators: list[str] = field(default_factory=list)
    """Targets whose earlier questions may have named the problem."""
    reads: list[str] | None = None
    """What the postmortem review reads (locators or Mingstreet target names). The decision
    it reviews is a record QuestionMe keeps itself, which no connector reads. ``None``: the
    related stocks (``mingstreet:stock/<symbol>``). A closed Top Pick's own name is left
    out by default: a closed pick is no longer on the current list."""
    source: str = "mingstreet"

    def review_reads(self) -> list[str]:
        if self.reads is not None:
            return list(self.reads)
        return [loc for loc in self.related_locators if loc.startswith("mingstreet:stock/")]


@dataclass
class PostmortemResult:
    line: str
    review_id: str | None = None
    problem_id: str | None = None


def _facts_text(facts: dict[str, Any]) -> str:
    parts = []
    for key, value in facts.items():
        if value is None or value == "":
            continue
        parts.append(labelled(tr(key.replace("_", " ")), clean(str(value), 200)))
    return item_sep().join(parts)


def _related_targets(ctx: JobContext, locators: list[str]) -> list[Target]:
    found: list[Target] = []
    for loc in locators:
        found.extend(ctx.store.targets.find(locator=loc))
    return found


def earlier_questions(ctx: JobContext, targets: list[Target], before: datetime) -> tuple[int, int]:
    """(asked, answered) on these targets before the outcome."""
    asked = answered = 0
    for t in targets:
        for q in ctx.store.questions.find(target_id=t.id):
            if q.created_at <= before:
                asked += 1
                answered += q.status is not QuestionStatus.OPEN
    return asked, answered


def handle(
    ctx: JobContext,
    outcome: Outcome,
    *,
    review: bool,
    problem_below_pct: float | None,
    problem_on_wrong_call: bool = True,
) -> PostmortemResult | None:
    done: list[str] = ctx.state_get(DONE_KEY, [])
    if outcome.key in done:
        return None
    when = outcome.closed_at or ctx.now
    when = min(when, utcnow())
    result_txt = (
        tr(" closed {pct}", pct=f"{outcome.result_pct:+.1f}%")
        if outcome.result_pct is not None
        else ""
    ) + (tr(", marked {verdict}", verdict=outcome.verdict) if outcome.verdict else "")
    summary = f"{outcome.title}{result_txt}"
    facts = _facts_text(outcome.facts)
    decision, decision_target = record_decision(
        ctx.store,
        summary,
        decided_by=Actor(kind=ActorKind.SYSTEM, name=outcome.source),
        kind=outcome.kind,
        instrument=outcome.instrument,
        rationale=facts or None,
    )
    decision_target = resolve_target(
        ctx.store,
        decision_target.locator,
        kind=decision_target.kind,
        attributes={
            "schedule_group": "postmortem",
            "outcome_key": outcome.key,
            "reads": outcome.review_reads(),
        },
    )
    ctx.decision_ids.append(decision.id)
    related = _related_targets(ctx, outcome.related_locators)
    asked, answered = earlier_questions(ctx, related, when)

    problem_id = None
    loss = (
        problem_below_pct is not None
        and outcome.result_pct is not None
        and outcome.result_pct <= problem_below_pct
    )
    wrong = problem_on_wrong_call and outcome.verdict == "wrong"
    if loss or wrong:
        severity = (
            Severity.HIGH
            if (outcome.result_pct is not None and outcome.result_pct <= -50) or wrong
            else Severity.MEDIUM
        )
        try:
            problem = log_problem(
                ctx.store,
                summary,
                reported_by=SCHEDULER,
                description=facts or None,
                target_id=(related[0].id if related else decision_target.id),
                decision_id=decision.id,
                occurred_at=when,
                severity=severity,
                tags=["postmortem", "auto-logged"],
            )
            problem_id = problem.id
            ctx.problem_ids.append(problem.id)
        except ProblemError as exc:
            ctx.note(
                tr("could not log a problem for {title}: {error}", title=outcome.title, error=exc)
            )

    # Recorded: never record this outcome again, even if queueing its review fails below.
    done.append(outcome.key)
    ctx.state_set(DONE_KEY, done[-MAX_REMEMBERED:])

    review_id = None
    if review:
        angle = tr(
            "Postmortem of {title}. Facts from the source: {facts}. Earlier questions on this "
            "name before it closed: {asked} ({answered} answered). Question what was assumed at "
            "entry, what the outcome shows about that, and what should be checked before the "
            "next similar trade.",
            title=summary,
            facts=facts,
            asked=asked,
            answered=answered,
        )
        queued = ctx.queue_review(
            decision_target, depth=ReviewDepth.QUICK, angle=angle[:2000], max_questions=3
        )
        review_id = queued.id if queued else None

    line = summary
    if problem_id:
        problem = ctx.store.problems.require(problem_id)
        n = len(problem.suggested_question_ids)
        line += tr(". Logged as problem {id}", id=problem_id)
        if n:
            line += tr("; {count} earlier question(s) may have named it", count=n)
        line += tr(": confirm with `questionme problem show {id}`", id=problem_id)
    if review_id:
        line += tr(". Postmortem review {id} queued", id=review_id)
    return PostmortemResult(line=line, review_id=review_id, problem_id=problem_id)


__all__ = ["DONE_KEY", "Outcome", "PostmortemResult", "earlier_questions", "handle"]
