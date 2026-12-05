"""Attention budget and the coverage line (Roadmap v3, Core concepts).

* Quick review 3 to 5 questions, standard 5 to 8, deep batched by topic.
* A critical, evidence-backed risk always surfaces, even past the limit.
* A small share is reserved for constructive questions (alternatives, opportunities).
* Every review ends with a coverage line: domains questioned, checked with nothing
  material, and not inspected.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from questionme.review.base import ReviewContext
from questionme.schemas import (
    DEPTH_QUESTION_RANGE,
    SEVERITY_RANK,
    Coverage,
    Domain,
    HypothesisStatus,
    Question,
    QuestionKind,
    Review,
    ReviewDepth,
    Severity,
)

#: Constructive questions get at least this many slots when there is room (limit >= 4).
CONSTRUCTIVE_SLOTS = 1


def question_limit(review: Review) -> int:
    if review.max_questions is not None:
        return review.max_questions
    return DEPTH_QUESTION_RANGE[review.depth][1]


def _rank(q: Question) -> tuple[int, int, int]:
    has_evidence = 0 if q.evidence_ids and not q.is_hypothetical else 1
    clarifying_first = 0 if q.kind is QuestionKind.CLARIFYING else 1
    return (clarifying_first, SEVERITY_RANK[q.severity], has_evidence)


def _learning_overrides(ordered: list[Question]) -> tuple[list[Question], list[Question]]:
    """Apply approved learning-report overrides (weights, switched-off checks), if any.

    A critical, evidence-backed question is never held back or pushed down by them.
    """
    try:
        from questionme.schedule.overrides import apply, load_overrides

        return apply(ordered, load_overrides())
    except Exception:  # overrides are optional; never break a review over them
        return ordered, []


def select(review: Review, candidates: Sequence[Question]) -> tuple[list[Question], list[Question]]:
    """Split screened candidates into (shown, held back) within the attention budget."""
    limit = question_limit(review)
    ordered, switched_off = _learning_overrides(sorted(candidates, key=_rank))
    always = [
        q
        for q in ordered
        if q.severity is Severity.CRITICAL and q.evidence_ids and not q.is_hypothetical
    ]
    rest = [q for q in ordered if q not in always]
    constructive = [q for q in rest if q.kind is QuestionKind.CONSTRUCTIVE]
    defects = [q for q in rest if q.kind is not QuestionKind.CONSTRUCTIVE]
    room = max(0, limit - len(always))
    reserved = min(CONSTRUCTIVE_SLOTS, len(constructive)) if limit >= 4 else 0
    shown = always + defects[: max(0, room - reserved)]
    room_left = max(0, limit - len(shown))
    shown += constructive[:room_left]
    if len(shown) < limit:  # unused constructive room goes back to defects
        extra = [q for q in defects if q not in shown]
        shown += extra[: limit - len(shown)]
    shown_ids = {q.id for q in shown}
    held = [q for q in ordered if q.id not in shown_ids] + switched_off
    shown.sort(key=_rank)
    if review.depth is ReviewDepth.DEEP:
        shown.sort(key=lambda q: (q.domains[0] if q.domains else "", _rank(q)))
    return shown, held


def coverage(
    ctx: ReviewContext, shown: Iterable[Question], *, extra_not_inspected: Iterable[Domain] = ()
) -> Coverage:
    """The coverage line for a finished review.

    ``questioned`` holds every domain where something material was raised: a shown question,
    a confirmed problem (a supported finding), or an unresolved material hypothesis whose
    question was held back or dropped. Only domains with none of these are checked-clear.
    """
    questioned: list[Domain] = []
    for q in shown:
        for d in q.domains:
            if d not in questioned:
                questioned.append(d)
    for h in ctx.hypotheses:
        if h.stake_severity is Severity.INFO:
            continue
        if h.status in (HypothesisStatus.SUPPORTED, HypothesisStatus.UNRESOLVED):
            for d in h.domains:
                if d in ctx.domains and d not in questioned:  # switched-off domains stay out
                    questioned.append(d)
    investigated: set[Domain] = set()
    untouched: set[Domain] = set()
    for h in ctx.hypotheses:
        bucket = investigated if h.status is not HypothesisStatus.OPEN else untouched
        bucket.update(h.domains)
    not_inspected: list[Domain] = []
    for d in [*ctx.skipped_domains, *extra_not_inspected]:
        if d not in not_inspected and d not in questioned:
            not_inspected.append(d)
    for d in ctx.domains:
        if (
            d in untouched
            and d not in investigated
            and d not in questioned
            and d not in not_inspected
        ):
            not_inspected.append(d)
    # A domain no concern was even proposed for was looked at but nothing in it was tested:
    # "checked, nothing material" would claim checks that never ran.
    proposed = {d for h in ctx.hypotheses for d in h.domains}
    rest = [d for d in ctx.domains if d not in questioned and d not in not_inspected]
    return Coverage(
        questioned=questioned,
        checked_clear=[d for d in rest if d in proposed],
        nothing_to_check=[d for d in rest if d not in proposed],
        not_inspected=not_inspected,
        not_examined=[d for d in not_inspected if d in ctx.skipped_domains],
        left_out=[d for d in ctx.left_out if d not in questioned],
    )


def coverage_line(cov: Coverage) -> str:
    from questionme.i18n import list_sep, term, tr

    def names(ds: list[Domain]) -> str:
        return list_sep().join(term(d) for d in ds) or tr("none")

    line = tr(
        "Questioned or found: {questioned}. Checked, nothing material: {clear}. Not inspected "
        "or not finished: {missing}.",
        questioned=names(cov.questioned),
        clear=names(cov.checked_clear),
        missing=names(cov.not_inspected),
    )
    if cov.nothing_to_check:
        line += tr(
            " Looked at, but no check applied: {domains}.", domains=names(cov.nothing_to_check)
        )
    if cov.not_examined:
        line += tr(
            " Skipped until this model passes their exam: {domains}.",
            domains=names(cov.not_examined),
        )
    if cov.left_out:
        line += tr(" Left out as you asked: {domains}.", domains=names(cov.left_out))
    return line
