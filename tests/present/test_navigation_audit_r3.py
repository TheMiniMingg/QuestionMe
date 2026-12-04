"""Question formats and navigation audit, round 3 (2026-12-04): a question points at the exact
lines it is about, found by their text.

Before this round a plain-text question could only point at whole files (its evidence),
and a code excerpt's marked line was a number the model counted in text it read without
line numbers, so an off-by-one marked, linked and opened the wrong line. Each test here
failed before the fix.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from present_fakes import calc, evidence_for
from questionme.connectors.base import FetchedItem
from questionme.present import PresentationError, PresentationOut, build_presentation
from questionme.present.data import DataSources
from questionme.present.lines import LineNotFound, find_lines
from questionme.present.where import WHY_ASKED, WHY_MARKED, question_places
from questionme.review.steps import MAX_POINTS, PointOut, QuestionOut, resolve_points
from questionme.schemas import (
    Question,
    QuestionPoint,
    SourceKind,
    SourceRef,
    Target,
    TargetKind,
    VerificationMethod,
)
from questionme.store import Store
from review.test_presentations_in_loop import run

from factories import evidence, hypothesis, question, review

SHA = "0123456789abcdef0123456789abcdef01234567"
SIGNAL = "\n".join(
    [
        '"""Entry signals."""',  # 1
        "",  # 2
        "from datetime import date, timedelta",  # 3
        "",  # 4
        "LOOKBACK_DAYS = 20",  # 5
        "",  # 6
        "def skip_before_earnings(symbol, today):",  # 7
        "    tomorrow = today + timedelta(days=1)",  # 8
        "    return tomorrow in earnings_dates(symbol)",  # 9
        "",  # 10
        "def skip_after_earnings(symbol, today):",  # 11
        "    tomorrow = today + timedelta(days=1)",  # 12
        "    return today in earnings_dates(symbol)",  # 13
    ]
)
CODE_LOC = f"git:/Users/me/code/engine@{SHA}:src/signal.py"


def _data() -> DataSources:
    as_of = datetime(2026, 12, 1, tzinfo=UTC)
    items = {
        "tool:0193bb01": FetchedItem(
            source=SourceRef(kind=SourceKind.GIT, locator=CODE_LOC, as_of=as_of), text=SIGNAL
        ),
        "tool:0193bb02": FetchedItem(
            source=SourceRef(kind=SourceKind.FREE_DATA, locator="fred:DGS10", as_of=as_of),
            media_type="application/json",
            data={"observations": [{"date": "2026-11-30", "value": "4.1"}]},
        ),
        "tool:0193bb03": FetchedItem(
            source=SourceRef(
                kind=SourceKind.MCP_TOOL, locator="mcp:fakestreet/bottom_tracker/x", as_of=as_of
            ),
            text="no page of its own",
        ),
    }
    bs = calc("options.black_scholes", {"spot": 100.0}, {"price": 4.88})
    evidence = [evidence_for(r, VerificationMethod.TOOL) for r in items]
    evidence.append(evidence_for(bs.ref, VerificationMethod.SANDBOX))
    return DataSources(calcs={bs.ref: bs}, fetched=items, evidence=evidence)


# --------------------------------------------------------------------------------------
# Finding lines by their text
# --------------------------------------------------------------------------------------


def test_find_lines_by_text_not_by_count() -> None:
    assert find_lines(SIGNAL, "LOOKBACK_DAYS = 20") == (5, 5)
    # Indentation and runs of spaces do not matter.
    assert find_lines(SIGNAL, "return   tomorrow in earnings_dates(symbol)") == (9, 9)
    # Several lines match consecutive lines.
    assert find_lines(
        SIGNAL,
        "def skip_before_earnings(symbol, today):\n    tomorrow = today + timedelta(days=1)",
    ) == (7, 8)


def test_find_lines_never_guesses() -> None:
    with pytest.raises(LineNotFound, match="2 places"):
        find_lines(SIGNAL, "tomorrow = today + timedelta(days=1)")
    # A number the model gave picks the closer of two places.
    assert find_lines(SIGNAL, "tomorrow = today + timedelta(days=1)", near=11) == (12, 12)
    assert find_lines(SIGNAL, "tomorrow = today + timedelta(days=1)", near=3) == (8, 8)
    with pytest.raises(LineNotFound, match="not in what was read"):
        find_lines(SIGNAL, "LOOKBACK_DAYS = 30")
    with pytest.raises(LineNotFound, match="quote more"):
        find_lines(SIGNAL, " ) ")
    with pytest.raises(LineNotFound):
        find_lines(SIGNAL, "x\n" * 20)


# --------------------------------------------------------------------------------------
# Code excerpts mark the line the question is about
# --------------------------------------------------------------------------------------


def _code(request: dict[str, Any]) -> Any:
    return build_presentation(
        PresentationOut(format="code", title="The check", mark_note="here", request=request),
        _data(),
    )


def test_code_excerpt_marks_the_quoted_line_even_when_the_count_is_off() -> None:
    # The model counted line 7 for the line that is line 8, and gave a window without it.
    p = _code(
        {
            "ref": "tool:0193bb01",
            "start": 1,
            "end": 6,
            "mark": [7],
            "mark_text": ["tomorrow = today + timedelta(days=1)"],
        }
    )
    assert p.spec["marked"] == [8]
    assert p.spec["start"] <= 8 < p.spec["start"] + len(p.spec["lines"])
    assert ">> " in p.description
    marked = next(ln for ln in p.description.splitlines() if ln.startswith(">>"))
    assert "tomorrow = today + timedelta(days=1)" in marked
    assert marked.split("|")[0].split()[-1] == "8"


def test_code_excerpt_from_quotes_alone_is_placed_around_them() -> None:
    p = _code({"ref": "tool:0193bb01", "mark_text": ["return today in earnings_dates"]})
    assert p.spec["marked"] == [13]
    assert p.spec["start"] == 9
    assert len(p.spec["lines"]) == 5  # lines 9 to 13: four before, none after the end


def test_code_excerpt_with_numbers_alone_still_works() -> None:
    p = _code({"ref": "tool:0193bb01", "start": 3, "end": 9, "mark": [8]})
    assert p.spec["marked"] == [8]
    assert p.spec["start"] == 3


@pytest.mark.parametrize(
    "request_",
    [
        {"ref": "tool:0193bb01", "mark_text": ["not in the file at all"]},
        {"ref": "tool:0193bb01", "mark_text": ["tomorrow = today + timedelta(days=1)"]},
        {"ref": "tool:0193bb01", "start": 1, "end": 5},
        {"ref": "tool:0193bb01", "mark": [3]},
    ],
)
def test_code_excerpt_that_cannot_be_placed_is_dropped(request_: dict[str, Any]) -> None:
    with pytest.raises((PresentationError, ValueError)):
        _code(request_)


# --------------------------------------------------------------------------------------
# Points: where a question is about, with or without a picture
# --------------------------------------------------------------------------------------


def test_points_are_checked_against_the_reviews_reads() -> None:
    kept, dropped = resolve_points(
        [
            PointOut(ref="tool:0193bb01", quote="return today in earnings_dates(symbol)"),
            PointOut(ref="tool:0193bb02"),
            PointOut(ref="tool:0193bb02", quote="4.1"),
            PointOut(ref="tool:0193bb01", quote="LOOKBACK_DAYS = 99"),
            PointOut(ref="tool:0193bb03"),
            PointOut(ref="tool:ffffffff"),
        ],
        _data(),
    )
    assert kept == [
        QuestionPoint(locator=CODE_LOC, lines=(13, 13), ref="tool:0193bb01"),
        QuestionPoint(locator="fred:DGS10", lines=None, ref="tool:0193bb02"),
    ]
    text = "\n".join(dropped)
    assert "not text" in text
    assert "not in what was read" in text
    assert "no place to link to" in text
    assert "tool:ffffffff: not one of this review's reads" in text
    # A locator the model writes is never taken as a place; only the review's reads are.
    kept, dropped = resolve_points([PointOut(ref="file:/etc/passwd")], _data())
    assert kept == []
    assert dropped == ["file:/etc/passwd: not one of this review's reads"]


def test_points_are_few_and_never_repeated() -> None:
    same = PointOut(ref="tool:0193bb01", quote="LOOKBACK_DAYS = 20")
    kept, _ = resolve_points([same, same, *[PointOut(ref="tool:0193bb02")] * 5], _data())
    assert len(kept) == 2
    many = [
        PointOut(ref="tool:0193bb01", quote=q)
        for q in ["LOOKBACK_DAYS", "def skip_before", "def skip_after", "from datetime"]
    ]
    kept, _ = resolve_points(many, _data())
    assert len(kept) == MAX_POINTS


def test_malformed_points_never_fail_the_question() -> None:
    out = QuestionOut.model_validate(
        {
            "hypothesis_id": "hyp_x",
            "text": "Is it meant?",
            "why_it_matters": "x",
            "what_would_resolve": "y",
            "points_at": "line 8",
        }
    )
    assert out.points_at == []


def _stored(store: Store, points: list[QuestionPoint], presentation: Any = None) -> Question:
    t = store.targets.add(
        Target.create(
            TargetKind.ENGINE, "git:/Users/me/code/engine", "Signal engine", declared_intent="x"
        )
    )
    e = store.evidence.add(evidence(t))
    h = store.hypotheses.add(hypothesis(t))
    rv = store.reviews.add(review(t))
    q = question(t, [e.id], h.id)
    update = {"points": points, "presentation": presentation, "review_id": rv.id}
    return store.questions.add(Question.model_validate(q.model_copy(update=update).model_dump()))


def test_a_plain_question_links_to_its_lines_first() -> None:
    with Store.open() as store:
        q = _stored(
            store,
            [
                QuestionPoint(locator=CODE_LOC, lines=(13, 13)),
                QuestionPoint(locator=CODE_LOC, lines=(9, 9)),
            ],
        )
        places = question_places(store, q)
    assert [(p.label, p.why) for p in places[:2]] == [
        ("src/signal.py, line 13", WHY_ASKED),
        ("src/signal.py, line 9", WHY_ASKED),
    ]
    assert places[0].editor_url() == "vscode://file/Users/me/code/engine/src/signal.py:13"
    assert places[-1].label == "engine"  # the target, last


def test_marked_lines_come_before_points() -> None:
    p = _code({"ref": "tool:0193bb01", "mark_text": ["LOOKBACK_DAYS = 20"]})
    with Store.open() as store:
        q = _stored(store, [QuestionPoint(locator="fred:DGS10")], presentation=p)
        places = question_places(store, q)
    assert [p.why for p in places[:2]] == [WHY_MARKED, WHY_ASKED]


def test_points_survive_the_store_and_older_questions_read() -> None:
    with Store.open() as store:
        q = _stored(store, [QuestionPoint(locator=CODE_LOC, lines=(8, 9), ref="tool:0193bb01")])
        again = store.questions.require(q.id)
    assert again.points[0].lines == (8, 9)
    old = json.loads(again.model_dump_json())
    del old["points"]
    assert Question.model_validate(old).points == []
    with pytest.raises(ValueError, match="1-based"):
        QuestionPoint(locator=CODE_LOC, lines=(9, 8))


# --------------------------------------------------------------------------------------
# In a review
# --------------------------------------------------------------------------------------


def test_the_ask_step_offers_points_and_logs_the_ones_it_drops() -> None:
    def make(i: str, fills: str | None, stale: str | None) -> dict[str, Any] | None:
        return None

    from review import test_presentations_in_loop as loop

    original = loop.asking

    def asking(make: Any) -> Any:
        inner = original(make)

        def handler(r: Any) -> Any:
            out = inner(r)
            fills = loop.FILLS_REF.search(loop.prompt_of(r))
            for q in out["questions"]:
                q["points_at"] = [
                    {"ref": fills.group(1) if fills else "tool:x", "quote": "model close"},
                    {"ref": "tool:made_up"},
                ]
            return out

        return handler

    loop.asking = asking
    try:
        questions, _review, log, provider = run(make)
    finally:
        loop.asking = original
    assert "points_at" in provider.prompts("ask")[-1]
    assert questions, "a bad point never costs the question"
    assert all(q.points == [] for q in questions)
    reasons = " ".join(log["points_dropped"].values())
    assert "not text" in reasons
    assert "not one of this review's reads" in reasons


# --------------------------------------------------------------------------------------
# Which check raised it
# --------------------------------------------------------------------------------------


def _from_check(check_id: str) -> Question:
    t = Target.create(TargetKind.ENGINE, "git:/x/engine", "Engine", declared_intent="x")
    q = question(t, ["evd_" + "0" * 32], "hyp_" + "0" * 32)
    provenance = q.provenance.model_copy(update={"check_id": check_id})
    return Question.model_validate(q.model_copy(update={"provenance": provenance}).model_dump())


def test_every_surface_says_which_check_raised_the_question(
    capsys: pytest.CaptureFixture[str],
) -> None:
    from questionme.interfaces.cli.commands.review import _print_question
    from questionme.packs.loader import check_title
    from questionme.present.html import question_fragment
    from questionme.review.render import question_view

    title = check_title("FIN-BT-001")
    assert title
    q = _from_check("FIN-BT-001")
    block = question_fragment(q)
    assert f"From check <code>FIN-BT-001</code>: {title}" in block
    view = question_view(q, detail=False)
    assert view["check"] == {"id": "FIN-BT-001", "title": title}
    _print_question(view)
    assert f"from check FIN-BT-001: {title}" in capsys.readouterr().out
    # A check from a private pack shows its id.
    private = question_fragment(_from_check("MS-ENG-001"))
    assert "From check <code>MS-ENG-001</code></div>" in private
    plain = _from_check("X")
    plain = plain.model_copy(
        update={"provenance": plain.provenance.model_copy(update={"check_id": None})}
    )
    assert "check" not in question_view(plain)
    assert "From check" not in question_fragment(plain)
