"""The exam answer-key audit (2026-12-05): grading, the runner, resuming a stopped run, the
readable report, the fingerprint and the calculation fixes that came with it."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from questionme.calc.fixed_income import RatingGapInput, spread_rating_gap
from questionme.calc.probability import PowerInput, power_analysis
from questionme.calc.stats import ForecastInput, calibration_table
from questionme.config.settings import ModelChoice, ProviderKind, Settings, save_settings
from questionme.exams import standing as st
from questionme.exams.framework import (
    AnswerField,
    ItemDraft,
    _field_ok,
    _render,
    grade_answer,
    number,
)
from questionme.exams.partial import PartialRun, load_partial, partial_path, save_partial
from questionme.exams.report import field_verdicts, render_run, write_report
from questionme.exams.runner import ExamRunAborted, parse_answer, run_exam
from questionme.exams.standing import exam_version
from questionme.interfaces.cli.app import build_app
from questionme.models.base import ModelError
from questionme.models.mock import MockProvider
from questionme.packs.base import ExamItem
from questionme.packs.loader import load_packs
from questionme.store import Store


@pytest.fixture(scope="module")
def packs() -> dict[str, Any]:
    return {p.id: p for p in load_packs()}


# ------------------------------------------------------------------ grading and prompts


def _computed(value: float) -> Any:
    from questionme.exams.framework import Computed

    return Computed(value, ref="calc:x", function="f", path="p")


def test_every_number_tells_the_model_its_band() -> None:
    a = number("x", _computed(2.0), rel_tol=0.01, abs_tol=0.05, describe="dollars")
    b = number("y", _computed(2.0), rel_tol=0.002, describe="decimal")
    c = number(
        "z", _computed(2.0), rel_tol=0.02, abs_tol=7.3, abs_tol_note="1% of the gross", describe="d"
    )
    text = _render(ItemDraft(prompt="Q", answers=[a, b, c]))
    assert "- x: a number. dollars (Graded right within 1% of the answer or 0.05, whichever" in text
    assert "- y: a number. decimal (Graded right within 0.2% of the answer.)" in text
    # A band worked out from something the model must compute is said in words, not printed.
    assert "or 1% of the gross, whichever is wider" in text
    assert "7.3" not in text


@pytest.mark.parametrize("got", ["2", 2, 2.0, " 2 "])
def test_numeric_string_options_take_a_number(got: object) -> None:
    pick_spec = {"kind": "pick", "value": ["2", "5"], "options": ["1", "2", "5"]}
    assert _field_ok(pick_spec, [got, 5])
    choice_spec = {"kind": "choice", "value": "2", "options": ["1", "2", "5"]}
    assert _field_ok(choice_spec, got)
    assert not _field_ok(choice_spec, True)  # a bool is never a number here
    assert not _field_ok(pick_spec, [2.5, 5])


def test_a_typeset_minus_is_a_minus() -> None:
    spec = {"kind": "number", "value": -0.05, "rel_tol": 0.01, "abs_tol": 0.0}
    assert _field_ok(spec, "\u22120.05")
    assert not _field_ok(spec, "0.05")


# ------------------------------------------------------------------ reading replies


def test_parse_answer_finds_the_object_among_prose_and_braces() -> None:
    assert parse_answer('{"a": 1}') == {"a": 1}
    assert parse_answer('Using {x} as before, the answer is {"a": 1}. Done {ok}.') == {"a": 1}
    assert parse_answer('```json\n{"a": [1, 2]}\n```') == {"a": [1, 2]}
    # A model that corrects itself is graded on its last answer; an echoed data object
    # without any answer key is not taken for the answer, and nested objects are not answers.
    assert parse_answer('first {"a": 1} then, corrected, {"a": 2}') == {"a": 2}
    assert parse_answer('data {"spot": 3} so {"a": 1} and {"spot": 4}', ["a"]) == {"a": 1}
    assert parse_answer('so {"a": {"b": 1}} end') == {"a": {"b": 1}}
    assert parse_answer('{"a": NaN}') is None
    assert parse_answer('{"a": Infinity}') is None
    assert parse_answer("no json here") is None


# ------------------------------------------------------------------ the runner


def _always(answer: dict[str, object]) -> Any:
    from questionme.models.mock import MockReply

    return lambda request: MockReply(data=answer)


def test_a_run_keeps_each_stop_reason(packs: dict[str, Any]) -> None:
    run = asyncio.run(run_exam(packs["own_process"].exam(), MockProvider(), "mock", seed=3, n=2))
    assert [a.stop_reason for a in run.result.answers] == ["end_turn", "end_turn"]


def test_a_stopped_run_resumes_with_what_it_paid_for(packs: dict[str, Any]) -> None:
    exam = packs["own_process"].exam()
    whole = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=11, n=4))

    provider = MockProvider()
    kept: list[Any] = []
    original = provider.complete
    calls = 0

    async def flaky(request: Any) -> Any:
        nonlocal calls
        calls += 1
        if calls == 3:
            raise ModelError("network down")
        return await original(request)

    provider.complete = flaky  # type: ignore[method-assign]
    with pytest.raises(ExamRunAborted) as stopped:
        asyncio.run(
            run_exam(
                exam,
                provider,
                "mock",
                seed=11,
                n=4,
                on_answer=lambda answers, versions: kept.append((answers, versions)),
            )
        )
    assert [a.item_id for a in stopped.value.answers] == [i.id for i in whole.items[:2]]
    assert stopped.value.versions == ["mock-1.0.0"]
    assert len(kept) == 2
    assert len(kept[-1][0]) == 2

    fresh = MockProvider()
    resumed = asyncio.run(
        run_exam(
            exam,
            fresh,
            "mock",
            seed=11,
            n=4,
            resume=stopped.value.answers,
            resume_versions=stopped.value.versions,
        )
    )
    assert len(fresh.calls) == 2  # only the questions not answered yet
    assert resumed.result.items_correct == whole.result.items_correct
    assert [a.item_id for a in resumed.result.answers] == [i.id for i in whole.items]

    # Answers to other questions are refused, never graded against the wrong item.
    with pytest.raises(ValueError, match="first items"):
        asyncio.run(
            run_exam(exam, MockProvider(), "mock", seed=12, n=4, resume=stopped.value.answers)
        )


def test_kept_answers_survive_a_round_trip(tmp_path: Path, packs: dict[str, Any]) -> None:
    exam = packs["own_process"].exam()
    run = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=5, n=2))
    path = partial_path(tmp_path, "own_process", "mock", "mock/odd:name")
    assert path.parent == tmp_path / "exams" / "partial"
    kept = PartialRun(
        pack_ref=exam.pack_ref,
        exam_version=exam_version(exam) or "",
        provider="mock",
        model="mock/odd:name",
        seed=5,
        items=2,
        versions=["mock-1.0.0"],
        answers=run.result.answers,
        cost_record_ids=["a", "b"],
    )
    save_partial(path, kept)
    assert load_partial(path) == kept
    path.write_text("{not json", encoding="utf-8")
    assert load_partial(path) is None


runner = CliRunner()


def _invoke(*args: str, input: str | None = None) -> Any:
    return runner.invoke(build_app(plugins=False), list(args), input=input)


def test_the_cli_resumes_a_stopped_exam(monkeypatch: pytest.MonkeyPatch) -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    real = MockProvider.complete
    calls = {"n": 0}

    async def fails_second(self: MockProvider, request: Any) -> Any:
        calls["n"] += 1
        if calls["n"] == 2:
            raise ModelError("network down")
        return await real(self, request)

    monkeypatch.setattr(MockProvider, "complete", fails_second)
    first = _invoke("exams", "run", "own_process", "--items", "3", "--seed", "7", "--yes")
    assert first.exit_code == 1
    assert "1 answer(s) kept" in first.output
    monkeypatch.setattr(MockProvider, "complete", real)

    again = _invoke("exams", "run", "own_process", "--items", "3", "--yes")
    assert again.exit_code == 0, again.output
    assert "1 answer(s) from stopped runs are kept" in again.output
    assert "resuming a stopped run" in again.output
    with Store.open() as store:
        (result,) = store.exam_results.find(provider="mock")
    assert (result.seed, result.items_total, len(result.answers)) == (7, 3, 3)
    # The answer paid for before the stop is cited too.
    assert len(result.cost_record_ids) == 3

    # Finished: nothing is left to resume.
    third = _invoke("exams", "run", "own_process", "--items", "3", "--yes", "--seed", "8")
    assert "resuming" not in third.output


def test_starting_exams_takes_a_plain_yes() -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    pressed_enter = _invoke("exams", "run", "own_process", "--items", "1", input="\n")
    assert pressed_enter.exit_code == 1
    with Store.open() as store:
        assert store.exam_results.find(provider="mock") == []


# ------------------------------------------------------------------ the report


def test_the_report_shows_each_question_key_band_and_verdict(
    tmp_path: Path, packs: dict[str, Any]
) -> None:
    exam = packs["probability"].exam()
    run = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=3, n=3)).result
    page = render_run(run, exam, packs["probability"])
    items = exam.generate(3, 3)
    assert "0 of 3 right" in page
    for item in items:
        assert item.prompt.splitlines()[0] in page
        for name in item.expected:
            assert f"| `{name}` |" in page
    assert "| wrong |" in page

    index = write_report(tmp_path / "r", [run], {exam.domain: exam}, packs.values(), title="T")
    assert index.read_text(encoding="utf-8").count("](probability.md)") == 1
    assert (tmp_path / "r" / "probability.md").is_file()


def test_field_verdicts_follow_the_grader() -> None:
    item = ExamItem(
        id="i",
        family="F",
        prompt="p",
        expected={
            "x": {"kind": "number", "value": 1.0, "rel_tol": 0.01, "abs_tol": 0.0},
            "c": {"kind": "choice", "value": "a", "options": ["a", "b"]},
        },
    )
    answer = {"x": 1.005, "c": "b"}
    verdicts = {v.name: v for v in field_verdicts(item.expected, answer)}
    assert verdicts["x"].ok
    assert verdicts["x"].band == "±1%"
    assert not verdicts["c"].ok
    assert grade_answer(item, answer).correct is False


def test_the_report_command_writes_pages(tmp_path: Path) -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    assert (
        _invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes").exit_code
        == 0
    )
    out = _invoke("exams", "report", "own_process", "--out", str(tmp_path))
    assert out.exit_code == 0, out.output
    folder = tmp_path / "mock--mock"
    assert (folder / "index.md").is_file()
    assert "Question 2" in (folder / "own_process.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ the fingerprint


def test_a_helper_a_calculation_uses_is_in_the_fingerprint(
    packs: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """FI-EX-02 calls rates.callable_bond, which prices on a tree in a helper: a fix to the
    helper changes the exam's questions, so it must change the fingerprint too."""
    exam = packs["fixed_income"].exam()
    other = packs["core_reasoning"].exam()
    monkeypatch.setattr(st, "_CACHE", {})
    before, before_other = exam_version(exam), exam_version(other)
    defs, imports = st._module_index("questionme.calc.fixed_income")
    assert "_ho_lee_price" in defs
    edited = dict(defs)
    edited["_ho_lee_price"] = defs["_ho_lee_price"] + "\n# fixed"
    monkeypatch.setitem(st._MODULE_INDEX, "questionme.calc.fixed_income", (edited, imports))
    monkeypatch.setattr(st, "_CACHE", {})
    assert exam_version(exam) != before
    assert exam_version(other) == before_other


def test_calc_sources_follow_helpers_across_modules() -> None:
    from questionme.calc import all_calcs

    fn = type(next(c for c in all_calcs() if c.name == "stats.calibration_table"))._fn
    text = st._calc_sources(fn)
    assert "# questionme.calc.stats._bins" in text


# ------------------------------------------------------------------ calculation fixes


def test_rating_gap_counts_real_notches() -> None:
    table = [
        {"rating": r, "median_spread_bp": s}
        for r, s in [("AA", 60), ("A", 90), ("BBB", 140), ("BB", 250), ("B", 400), ("CCC", 900)]
    ]
    out = spread_rating_gap(
        RatingGapInput(spread_bp=420, agency_rating="BBB", rating_table=table)  # type: ignore[arg-type]
    )
    assert out.market_implied_rating == "B"
    assert out.implied_rating_gap_notches == 6  # BBB-, BB+, BB, BB-, B+, B
    moodys = [{"rating": r, "median_spread_bp": s} for r, s in [("Aaa", 30), ("Baa2", 150)]]
    out = spread_rating_gap(
        RatingGapInput(spread_bp=140, agency_rating="Aaa", rating_table=moodys)  # type: ignore[arg-type]
    )
    assert out.implied_rating_gap_notches == 8
    odd = [{"rating": r, "median_spread_bp": s} for r, s in [("IG", 100), ("HY", 400)]]
    out = spread_rating_gap(
        RatingGapInput(spread_bp=380, agency_rating="IG", rating_table=odd)  # type: ignore[arg-type]
    )
    assert out.implied_rating_gap_notches == 1
    assert any("rows of the table" in w for w in out.warnings)


def test_smallest_detectable_effect_is_a_size() -> None:
    """statsmodels' solver can land on the mirror root of a two-sided test (n = 146 at 1%
    gives -0.40); PS-EX-19 drew such a negative smallest effect."""
    out = power_analysis(
        PowerInput.model_validate(
            {"test": "two_sample_t", "n": 146, "alpha": 0.01, "target_power": 0.8}
        )
    )
    assert out.minimum_detectable_effect == pytest.approx(0.40228593, rel=1e-6)


@pytest.mark.parametrize("bins", [3, 5, 6, 7, 9, 10])
def test_a_confidence_on_a_bin_edge_goes_in_the_upper_bin(bins: int) -> None:
    for k in range(1, bins):
        edge = k / bins
        out = calibration_table(
            ForecastInput.model_validate(
                {"probabilities": [edge, edge, 0.0], "outcomes": [1, 0, 0], "bins": bins}
            )
        )
        (row,) = [r for r in out.rows if r.count == 2]
        assert row.lower == edge


def test_generators_still_build_with_the_band_note(packs: dict[str, Any]) -> None:
    for pid in ("fixed_income", "options_flow", "game_theory_behavior", "modeling_model_risk"):
        for item in packs[pid].exam().generate(21, 6):
            numbers = [s for s in item.expected.values() if s["kind"] == "number"]
            assert item.prompt.count("(Graded right within") == len(numbers)


def test_answer_field_note_is_not_part_of_the_key() -> None:
    a = number("x", _computed(1.0), rel_tol=0.01, abs_tol=0.5, abs_tol_note="w", describe="d")
    assert isinstance(a, AnswerField)
    assert "abs_tol_note" not in a.expected()


def test_a_kept_file_with_every_answer_finishes_without_calls(packs: dict[str, Any]) -> None:
    """The run can stop after its last answer was kept but before its result was stored."""
    exam = packs["own_process"].exam()
    whole = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=4, n=3))
    fresh = MockProvider()
    again = asyncio.run(
        run_exam(
            exam,
            fresh,
            "mock",
            seed=4,
            n=3,
            resume=whole.result.answers,
            resume_versions=["mock-1.0.0"],
        )
    )
    assert fresh.calls == []
    assert again.result.items_correct == whole.result.items_correct


def test_a_new_model_version_stops_a_resumed_run_at_once(packs: dict[str, Any]) -> None:
    exam = packs["own_process"].exam()
    stopped = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=4, n=1))
    provider = MockProvider()
    with pytest.raises(ExamRunAborted) as aborted:
        asyncio.run(
            run_exam(
                exam,
                provider,
                "mock",
                seed=4,
                n=4,
                resume=stopped.result.answers,
                resume_versions=["mock-0.9.0"],
            )
        )
    assert aborted.value.version_changed
    assert len(provider.calls) == 1  # not three more paid calls


def test_the_cli_restarts_an_exam_whose_model_version_changed(
    tmp_path: Path, packs: dict[str, Any]
) -> None:
    from questionme.config.paths import data_dir

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    exam = packs["own_process"].exam()
    first = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=7, n=3))
    path = partial_path(data_dir(), "own_process", "mock", "mock")
    save_partial(
        path,
        PartialRun(
            pack_ref=exam.pack_ref,
            exam_version=exam_version(exam) or "",
            provider="mock",
            model="mock",
            seed=7,
            items=3,
            versions=["mock-0.9.0"],
            answers=first.result.answers[:1],
        ),
    )
    out = _invoke("exams", "run", "own_process", "--items", "3", "--yes")
    assert out.exit_code == 0, out.output
    assert "starts again" in out.output
    assert not path.exists()
    with Store.open() as store:
        (result,) = store.exam_results.find(provider="mock")
    assert len(result.answers) == 3


def test_a_kept_full_length_run_matches_an_explicit_full_length(
    packs: dict[str, Any], tmp_path: Path
) -> None:
    from questionme.interfaces.cli.commands.exams import resumable

    exam = packs["own_process"].exam()
    run = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=2, n=None))
    path = tmp_path / "k.json"
    save_partial(
        path,
        PartialRun(
            pack_ref=exam.pack_ref,
            exam_version=exam_version(exam) or "",
            provider="mock",
            model="mock",
            seed=2,
            items=None,
            versions=["mock-1.0.0"],
            answers=run.result.answers[:2],
        ),
    )
    choice = ModelChoice(provider=ProviderKind.MOCK, model="mock")
    assert resumable(path, exam, choice, exam.items_per_run) is not None
    assert resumable(path, exam, choice, None) is not None
