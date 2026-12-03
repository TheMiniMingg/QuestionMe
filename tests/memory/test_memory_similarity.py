"""Matching the same question across reviews without a model."""

from __future__ import annotations

from questionme.memory.similarity import (
    SAME_QUESTION,
    content_words,
    fingerprint,
    question_similarity,
)
from questionme.schemas import HypothesisKind, QuestionKind, QuestionProvenance

from factories import hypothesis, question, target


def _q(text: str, check: str | None = None):
    q = question(target()).model_copy(update={"text": text})
    return q.model_copy(
        update={"provenance": QuestionProvenance(provider="mock", model="m", check_id=check)}
    )


def _h(statement: str, kind: HypothesisKind = HypothesisKind.HIDDEN_ASSUMPTION):
    return hypothesis(target()).model_copy(update={"statement": statement, "kind": kind})


def test_rewordings_of_the_same_concern_match() -> None:
    a = _q("How do you know each input was available before the decision?")
    b = _q("How do you know every input was available before each decision was made?")
    ha = _h("Inputs are assumed available at decision time")
    hb = _h("The inputs are assumed to be available at the time of the decision")
    assert question_similarity(a, b, ha, hb) >= SAME_QUESTION
    assert content_words("Fills filled filling") == {"fill"}


def test_different_kinds_and_different_checks_never_match() -> None:
    a = _q("What do you know about point A the tools could not read?")
    b = _q("What do you know about point B the tools could not read?")
    assert question_similarity(a, b) >= SAME_QUESTION  # texts alone look alike...
    ha = _h("Fills assume the model close")
    hb = _h("Fills assume the model close", HypothesisKind.FAILURE_MODE)
    assert question_similarity(a, b, ha, hb) == 0.0  # ...but they ask about different things
    assert question_similarity(_q("x y z", "FIN-1"), _q("x y z", "FIN-2")) == 0.0


def test_fingerprints() -> None:
    h = _h("Inputs are assumed available at decision time")
    assert fingerprint(_q("anything", "FIN-BT-001"), h) == "chk:FIN-BT-001"
    reworded = _h("inputs ARE assumed available, at decision time!")
    assert fingerprint(_q("one"), h) == fingerprint(_q("two"), reworded)
    clarifying = _q("What is this for?").model_copy(update={"kind": QuestionKind.CLARIFYING})
    assert fingerprint(clarifying, None).startswith("txt:")
