"""The exam framework: computed answer keys, reproducible items, grading, model runs."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

import pytest

from questionme.exams import (
    Computed,
    ExamGenerationError,
    GenContext,
    ItemDraft,
    build_exam,
    choice,
    flag,
    generator,
    grade_answer,
    missing_generators,
    number,
    parse_answer,
    pick,
    run_exam,
)
from questionme.exams.framework import _GENERATORS, build_item
from questionme.exams.framework import GenContext as _Ctx
from questionme.exams.runner import ExamRunAborted
from questionme.models.mock import MockProvider
from questionme.packs.loader import Pack, builtin_pack_dirs, load_pack
from questionme.sandbox import InProcessRunner

CORE = next(p for p in builtin_pack_dirs() if p.name == "core_reasoning")

SPEC = """
pass_threshold = 0.75
items_per_run = 6

[[family]]
id = "ZZ-EX-01"
judgement = "Interval for a win rate."
setup = "Generated wins and trials."
randomized = ["wins", "trials"]
correct_answer = "The Wilson interval."
answer_check = "calc:wilson_interval"
planted_flaw = true

[[family]]
id = "ZZ-EX-02"
judgement = "Is the claimed edge real?"
setup = "Generated wins and trials and a claimed break-even rate."
randomized = ["wins", "trials", "break-even"]
correct_answer = "Whether the interval's lower bound clears break-even."
answer_check = "calc:wilson_interval"

[[family]]
id = "ZZ-EX-03"
judgement = "Pick the flawed rows."
setup = "Rows with a planted flaw."
randomized = ["rows"]
correct_answer = "The flawed rows."
answer_check = "rubric:flawed_rows"
"""


def _wins(ctx: GenContext) -> tuple[int, int]:
    trials = ctx.rng.randint(20, 200)
    return ctx.rng.randint(1, trials - 1), trials


@generator("ZZ-EX-01")
def _gen_interval(ctx: GenContext) -> ItemDraft:
    wins, trials = _wins(ctx)
    out = ctx.calc("stats.wilson_interval", {"successes": wins, "trials": trials})
    return ItemDraft(
        prompt=f"A strategy won {wins} of {trials} trades.",
        data={"wins": wins, "trials": trials},
        answers=[
            number("lower", out["lower"], rel_tol=0.01, describe="95% Wilson lower bound"),
            number("upper", out["upper"], rel_tol=0.01, describe="95% Wilson upper bound"),
        ],
    )


@generator("ZZ-EX-02")
def _gen_edge(ctx: GenContext) -> ItemDraft:
    wins, trials = _wins(ctx)
    breakeven = round(ctx.rng.uniform(0.3, 0.7), 2)
    out = ctx.calc("stats.wilson_interval", {"successes": wins, "trials": trials})
    return ItemDraft(
        prompt=f"{wins} wins in {trials}; break-even win rate {breakeven}.",
        answers=[flag("edge_shown", out["lower"] > breakeven, describe="lower bound > b/e")],
    )


@generator("ZZ-EX-03")
def _gen_rows(ctx: GenContext) -> ItemDraft:
    rows = ["a", "b", "c", "d"]
    bad = ctx.rng.sample(rows, 2)
    return ItemDraft(
        prompt=f"Which rows are flawed? Flags: {sorted(bad)}",
        answers=[
            pick("flawed", bad, rows, describe="the flawed rows"),
            choice("worst", bad[0], rows, describe="the worst one"),
        ],
    )


def make_pack(tmp_path: Path, spec: str = SPEC) -> Pack:
    root = tmp_path / "core_reasoning"
    shutil.copytree(CORE, root)
    (root / "exam" / "spec.toml").write_text(spec)
    return load_pack(root)


def oracle(item_expected: dict) -> dict:
    return {k: v["value"] for k, v in item_expected.items()}


def test_exam_is_none_until_every_family_has_a_generator(tmp_path: Path) -> None:
    spec = SPEC.replace('id = "ZZ-EX-03"', 'id = "ZZ-EX-99"')
    pack = make_pack(tmp_path, spec)
    assert missing_generators(pack) == ["ZZ-EX-99"]
    assert pack.exam() is None


def test_items_are_reproducible_and_change_with_the_seed(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path))
    assert exam is not None
    a, b, c = exam.generate(1), exam.generate(1), exam.generate(2)
    assert [i.prompt for i in a] == [i.prompt for i in b]

    def keys(items):  # type: ignore[no-untyped-def]
        # calc refs are per-run provenance; prompts and answer keys must match exactly.
        return [
            {
                n: {k: v for k, v in spec.items() if k != "calc_ref"}
                for n, spec in i.expected.items()
            }
            for i in items
        ]

    assert keys(a) == keys(b)
    assert [i.prompt for i in a] != [i.prompt for i in c]
    assert len(a) == 6
    assert {i.family for i in a} == {"ZZ-EX-01", "ZZ-EX-02", "ZZ-EX-03"}


def test_numeric_keys_cite_their_calculation(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path))
    assert exam is not None
    item = next(i for i in exam.generate(3) if i.family == "ZZ-EX-01")
    lower = item.expected["lower"]
    assert lower["calc_ref"] in item.calc_refs
    assert "Answer with one JSON object" in item.prompt
    assert '"trials"' in item.prompt


def test_grading(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path))
    assert exam is not None
    for item in exam.generate(4, 9):
        right = oracle(item.expected)
        assert exam.grade(item, right).correct
        assert not exam.grade(item, {}).correct
    item = next(i for i in exam.generate(5) if i.family == "ZZ-EX-01")
    want = item.expected["lower"]["value"]
    assert grade_answer(
        item, {"lower": str(want), "upper": item.expected["upper"]["value"]}
    ).correct
    near = {"lower": want * 1.005, "upper": item.expected["upper"]["value"]}
    far = {"lower": want * 1.05, "upper": item.expected["upper"]["value"]}
    assert grade_answer(item, near).correct
    g = grade_answer(item, far)
    assert not g.correct
    assert g.detail == "wrong: lower"
    assert not grade_answer(item, None).correct
    rows = next(i for i in exam.generate(5) if i.family == "ZZ-EX-03")
    ans = oracle(rows.expected)
    assert grade_answer(rows, {**ans, "flawed": list(reversed(ans["flawed"]))}).correct
    assert grade_answer(rows, {**ans, "worst": ans["worst"].upper()}).correct
    assert not grade_answer(rows, {**ans, "flawed": ans["flawed"][:1]}).correct


def test_plain_numbers_are_refused() -> None:
    with pytest.raises(ExamGenerationError, match=r"must come from ctx\.calc"):
        number("x", 0.5, describe="x")  # type: ignore[arg-type]
    c = Computed(0.5, ref="calc:x", function="stats.f", path="v")
    assert type(c * 2) is float  # derived by hand: no longer counts as computed
    with pytest.raises(ExamGenerationError, match=r"must come from ctx\.calc"):
        number("x", c * 2, describe="x")  # type: ignore[arg-type]
    with pytest.raises(ExamGenerationError, match="positive tolerance"):
        number("x", c, describe="x", rel_tol=0)
    with pytest.raises(ExamGenerationError, match="not one of its options"):
        choice("x", "z", ["a", "b"], describe="x")
    with pytest.raises(ExamGenerationError, match="snake_case"):
        flag("Bad Name", True, describe="x")


def test_answer_check_must_be_called(tmp_path: Path) -> None:
    spec = SPEC.replace('id = "ZZ-EX-03"', 'id = "ZZ-EX-04"').replace(
        'answer_check = "rubric:flawed_rows"', 'answer_check = "calc:kelly_fraction"'
    )

    @generator("ZZ-EX-04")
    def _wrong_calc(ctx: GenContext) -> ItemDraft:
        out = ctx.calc("stats.wilson_interval", {"successes": 3, "trials": 9})
        return ItemDraft(prompt="p", answers=[number("lo", out["lower"], describe="x")])

    try:
        exam = build_exam(make_pack(tmp_path, spec))
        assert exam is not None
        with pytest.raises(ExamGenerationError, match="no call went to"):
            exam.generate(1, 3)
    finally:
        _GENERATORS.pop("ZZ-EX-04")


def test_degenerate_draws_are_retried_and_bugs_reported(tmp_path: Path) -> None:
    spec = SPEC.replace('id = "ZZ-EX-03"', 'id = "ZZ-EX-05"')
    attempts: list[int] = []

    @generator("ZZ-EX-05")
    def _flaky(ctx: GenContext) -> ItemDraft:
        attempts.append(ctx.seed)
        trials = 10 if len(attempts) > 1 else 0  # first draw is invalid
        out = ctx.calc("stats.wilson_interval", {"successes": 0, "trials": trials})
        return ItemDraft(prompt="p", answers=[number("hi", out["upper"], describe="x")])

    try:
        exam = build_exam(make_pack(tmp_path, spec))
        assert exam is not None
        item = next(i for i in exam.generate(1, 3) if i.family == "ZZ-EX-05")
        assert len(attempts) == 2
        assert len(set(attempts)) == 2
        assert item.expected["hi"]["kind"] == "number"
    finally:
        _GENERATORS.pop("ZZ-EX-05")


def test_run_against_the_mock_provider(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path), InProcessRunner())
    assert exam is not None
    keys = iter([oracle(i.expected) for i in exam.generate(7)] * 2)

    def perfect(request):  # type: ignore[no-untyped-def]
        return next(keys)

    run = asyncio.run(run_exam(exam, MockProvider(responder=perfect), "mock", seed=7))
    assert run.result.passed
    assert run.result.items_correct == 6
    assert run.result.model == "mock-1.0.0"
    assert run.result.pack_ref == load_pack(CORE).ref
    assert len(run.result.cost_record_ids) == 6

    blank = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=7))
    assert not blank.result.passed
    held_keys = iter([oracle(i.expected) for i in run.items[:2]])
    held = asyncio.run(
        run_exam(
            exam,
            MockProvider(responder=lambda _r: next(held_keys)),
            "mock",
            seed=7,
            items=run.items[:2],
        )
    )
    assert held.result.held_out
    assert held.result.items_total == 2


def test_a_shorter_run_is_a_try_out_and_cannot_pass(tmp_path: Path) -> None:
    """Focused model audit, pass 2: ``exams run --items 1`` with one right answer used to
    switch the domain on for good, on one or two lucky answers."""
    exam = build_exam(make_pack(tmp_path), InProcessRunner())
    assert exam is not None
    assert exam.items_per_run == 6
    keys = iter([oracle(i.expected) for i in exam.generate(7, 2)])
    short = asyncio.run(
        run_exam(exam, MockProvider(responder=lambda _r: next(keys)), "mock", seed=7, n=2)
    )
    assert short.result.items_correct == 2 == short.result.items_total
    assert not short.result.passed
    # A held-out set from the private repo is as long as it is, and can pass.
    held_keys = iter([oracle(i.expected) for i in short.items])
    held = asyncio.run(
        run_exam(
            exam,
            MockProvider(responder=lambda _r: next(held_keys)),
            "mock",
            seed=7,
            items=short.items,
        )
    )
    assert held.result.passed


def test_parse_answer() -> None:
    assert parse_answer('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_answer('Sure: {"a": [1, 2]} done') == {"a": [1, 2]}
    assert parse_answer("no json") is None
    assert parse_answer(json.dumps([1, 2])) is None


def test_parse_answer_survives_hostile_json() -> None:
    assert parse_answer('{"x": ' + "1" * 5000 + "}") is None  # int-digit limit
    assert parse_answer("[" * 100000 + "]" * 100000) is None
    assert parse_answer("{" + '"a":' * 1 + "[" * 100000 + "]" * 100000 + "}") is None


def test_number_grading_edge_cases(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path))
    assert exam is not None
    item = next(i for i in exam.generate(5) if i.family == "ZZ-EX-01")
    key = oracle(item.expected)
    assert not grade_answer(item, {**key, "lower": 10**400}).correct  # no OverflowError
    assert not grade_answer(item, {**key, "lower": "0,05"}).correct  # decimal comma: no guess
    big = item.model_copy(
        update={
            "expected": {"n": {"kind": "number", "value": 1234.5, "rel_tol": 0.001, "abs_tol": 0}}
        }
    )
    assert grade_answer(big, {"n": "1,234.5"}).correct
    assert not grade_answer(item, ["not", "a", "mapping"]).correct
    empty = item.model_copy(update={"expected": {}})
    assert not grade_answer(empty, {}).correct


def test_zero_keys_need_an_absolute_tolerance() -> None:
    zero = Computed(0.0, ref="calc:x", function="f", path="p")
    with pytest.raises(ExamGenerationError, match="abs_tol"):
        number("z", zero, describe="d")
    assert number("z", zero, abs_tol=1e-6, describe="d").abs_tol == 1e-6


def test_hand_made_or_echoed_numbers_are_refused(tmp_path: Path) -> None:
    pack = make_pack(tmp_path)
    fam = pack.exam_spec.families[0]

    def forged(ctx: _Ctx) -> ItemDraft:
        ctx.calc("stats.wilson_interval", {"successes": 5, "trials": 10})
        fake = Computed(0.123, ref=ctx.calls[0].ref, function="f", path="lower")
        return ItemDraft(prompt="p", answers=[number("x", fake, describe="d")])

    def echoed(ctx: _Ctx) -> ItemDraft:
        inputs = {"successes": 5, "trials": 10, "confidence": 0.95}
        out = ctx.calc("stats.wilson_interval", inputs)
        assert out["confidence"] == 0.95  # the function echoes this input back
        return ItemDraft(prompt="p", answers=[number("x", out["confidence"], describe="d")])

    with pytest.raises(ExamGenerationError, match="does not match"):
        build_item(fam, forged, seed=1, index=0, runner=InProcessRunner())
    with pytest.raises(ExamGenerationError, match="is an input"):
        build_item(fam, echoed, seed=1, index=0, runner=InProcessRunner())


def test_aborted_run_keeps_its_cost_records(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path), InProcessRunner())
    assert exam is not None
    calls = {"n": 0}

    def flaky(request):  # type: ignore[no-untyped-def]
        calls["n"] += 1
        if calls["n"] == 3:
            raise RuntimeError("provider down")
        return "{}"

    with pytest.raises(ExamRunAborted) as info:
        asyncio.run(run_exam(exam, MockProvider(responder=flaky), "mock", seed=7))
    assert len(info.value.cost_records) == 2


def test_held_out_items_are_validated(tmp_path: Path) -> None:
    exam = build_exam(make_pack(tmp_path), InProcessRunner())
    assert exam is not None
    item = exam.generate(7, 1)[0]
    bad = [
        item.model_copy(update={"family": "XX-EX-01"}),
        item.model_copy(update={"expected": {}}),
        item.model_copy(update={"expected": {"a": {"kind": "choice", "value": "x"}}}),
    ]
    for b in bad:
        with pytest.raises(ValueError, match="held-out"):
            asyncio.run(run_exam(exam, MockProvider(), "mock", seed=7, items=[b]))
