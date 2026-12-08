"""Stored questions in every format, for the export tests."""

from __future__ import annotations

from present_fakes import requests, sources
from questionme.present import PresentationOut, build_presentation
from questionme.schemas import Question, QuestionCategory, Severity
from questionme.store import Store

from factories import evidence, finding, hypothesis, question, review, target

FORMATS = ("chart", "table", "comparison", "timeline", "diagram", "worked_example", "code")


def stored_questions(
    store: Store, *, formats: tuple[str, ...] = FORMATS, locator: str = "/tmp/fake-engine"
) -> list[Question]:
    """One plain question and one per format, in one review of one target."""
    t = store.targets.add(target(locator))
    e = store.evidence.add(evidence(t))
    h = store.hypotheses.add(hypothesis(t))
    f = store.findings.add(finding(t, h, e.id))
    rv = store.reviews.add(review(t))
    data, refs = sources()
    reqs = requests(refs)
    out: list[Question] = []
    severities = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
    for i, fmt in enumerate((None, *formats)):
        base = question(t, [e.id], h.id)
        update: dict[str, object] = {
            "review_id": rv.id,
            "text": f"Question {i} about {fmt or 'plain text'}?",
            "severity": severities[i % len(severities)],
            "categories": [QuestionCategory.TIMING, QuestionCategory.DATA_INTEGRITY],
        }
        if fmt is not None:
            update["presentation"] = build_presentation(
                PresentationOut(format=fmt, title=f"The {fmt}", request=reqs[fmt]), data
            )
        q = Question.model_validate(base.model_copy(update=update).model_dump())
        out.append(store.questions.add(q))
    store.reviews.update(
        rv.model_copy(update={"question_ids": [q.id for q in out], "finding_ids": [f.id]})
    )
    return out
