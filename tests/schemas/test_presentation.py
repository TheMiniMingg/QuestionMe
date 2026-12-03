"""Contracts for question formats (W15): a presentation cites its data and always has a
plain-text description; unknown formats still load."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from questionme.schemas import (
    BUILTIN_FORMATS,
    Presentation,
    PresentationSource,
    Question,
)
from questionme.store import Store

from factories import evidence, hypothesis, question, target


def _presentation(**change: object) -> Presentation:
    base: dict[str, object] = {
        "format": "chart",
        "title": "Fake closes around the entry",
        "description": "Line chart of 3 fake closes; marked: the entry day.",
        "mark_note": "the entry day",
        "spec": {"chart": "line", "series": [{"name": "close", "x": [1, 2, 3], "y": [1, 2, 3]}]},
        "sources": [PresentationSource(ref="calc:0123abcd", title="fake.fn", untrusted=False)],
    }
    base.update(change)
    return Presentation.model_validate(base)


def test_questions_carry_no_presentation_by_default() -> None:
    t = target()
    assert question(t).presentation is None


def test_presentation_round_trips_on_a_question_through_the_store() -> None:
    t = target()
    e = evidence(t)
    h = hypothesis(t)
    q = question(t, [e.id], h.id).model_copy(update={"presentation": _presentation()})
    q = Question.model_validate(q.model_dump())
    with Store.open() as store:
        store.targets.add(t)
        store.evidence.add(e)
        store.hypotheses.add(h)
        store.questions.add(q)
        loaded = store.questions.require(q.id)
    assert loaded.presentation == q.presentation
    assert loaded.presentation is not None
    assert loaded.presentation.sources[0].ref == "calc:0123abcd"


def test_a_presentation_must_cite_data_or_evidence() -> None:
    with pytest.raises(ValidationError, match="must cite"):
        _presentation(sources=[])
    ok = _presentation(sources=[], evidence_ids=["evd_0123456789abcdef0123"])
    assert ok.evidence_ids


def test_unknown_formats_still_load_as_long_as_the_slug_is_valid() -> None:
    assert _presentation(format="heatmap_v2").format == "heatmap_v2"
    with pytest.raises(ValidationError):
        _presentation(format="Not A Slug")
    assert "chart" in BUILTIN_FORMATS
    assert "code" in BUILTIN_FORMATS


def test_sources_are_calc_or_tool_refs_and_untrusted_by_default() -> None:
    src = PresentationSource(ref="tool:0193a1b2c3d4")
    assert src.untrusted is True
    with pytest.raises(ValidationError):
        PresentationSource(ref="https://example.com/data.csv")
