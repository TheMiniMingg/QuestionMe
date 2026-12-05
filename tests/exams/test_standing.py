"""Exam standing: a run counts only for the exam it was taken on, and runs are pooled."""

from __future__ import annotations

import asyncio
import inspect
import json
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from questionme.exams import standing as st
from questionme.exams.framework import PackExam
from questionme.exams.runner import run_exam
from questionme.exams.standing import ExamInfo, current_exams, exam_version, standing
from questionme.models.mock import MockProvider
from questionme.packs.loader import load_packs
from questionme.schemas import Domain, ExamResult, utcnow
from questionme.store import Store

MODEL = "model-a"


@pytest.fixture(scope="module")
def packs() -> dict[str, Any]:
    return {p.id: p for p in load_packs()}


def _fresh(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(st, "_CACHE", {})


def _run(
    correct: int,
    total: int = 10,
    *,
    domain: Domain = Domain.DERIVATIVES,
    model: str = MODEL,
    version: str | None = "0123456789abcdef",
    required: int | None = 10,
    days_ago: float = 0,
) -> ExamResult:
    full = required is None or total >= required
    return ExamResult(
        id=ExamResult.make_id(),
        created_at=utcnow() - timedelta(days=days_ago),
        domain=domain,
        pack_ref="derivatives@0.2.0",
        provider="mock",
        model=model,
        seed=1,
        items_total=total,
        items_correct=correct,
        pass_threshold=0.8,
        passed=full and correct / total >= 0.8,
        items_required=required,
        exam_version=version,
    )


INFO = ExamInfo(pack_id="derivatives", version="0123456789abcdef", threshold=0.8, items_per_run=10)


# -- the fingerprint ----------------------------------------------------------------------


def test_every_exam_has_its_own_stable_fingerprint(packs: dict[str, Any]) -> None:
    versions = {pid: exam_version(p.exam()) for pid, p in packs.items()}
    assert all(v is not None and len(v) == 16 for v in versions.values())
    assert len(set(versions.values())) == len(versions)
    # Built again from scratch, the same exam gives the same fingerprint.
    st._CACHE.clear()
    assert {pid: exam_version(p.exam()) for pid, p in packs.items()} == versions


def test_a_fake_exam_has_no_fingerprint() -> None:
    assert exam_version(object()) is None


def test_the_fingerprint_follows_the_spec(
    packs: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    exam = packs["derivatives"].exam()
    before = exam_version(exam)
    for change in ({"pass_threshold": 0.9}, {"items_per_run": exam.items_per_run + 1}):
        _fresh(monkeypatch)
        pack = SimpleNamespace(
            ref=exam.pack.ref,
            root="other",
            exam_spec=replace(exam.pack.exam_spec, **change),
        )
        other = PackExam(pack=pack, runner=exam.runner, _gens=dict(exam._gens))  # type: ignore[arg-type]
        assert exam_version(other) != before


def test_the_fingerprint_follows_the_generators_and_their_calculations(
    packs: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """An answer-key fix in a generator, or in a calculation it calls, changes only the
    exams that use it (the math audits fixed both kinds without a pack version bump)."""
    from questionme import calc

    exam = packs["derivatives"].exam()
    unrelated = packs["core_reasoning"].exam()
    before, before_other = exam_version(exam), exam_version(unrelated)
    real = st._text

    gen_module = inspect.getmodule(next(iter(exam._gens.values())))
    assert gen_module is not None
    assert gen_module.__name__.endswith(".derivatives")

    def edited_generator(obj: Any) -> str:
        return real(obj) + ("\n# fixed" if obj is gen_module else "")

    _fresh(monkeypatch)
    monkeypatch.setattr(st, "_text", edited_generator)
    assert exam_version(exam) != before
    assert exam_version(unrelated) == before_other

    # A calculation the derivatives generators call by name.
    source = real(gen_module)
    name = st._CALC_CALL.findall(source)[0]
    fn = type(next(c for c in calc.all_calcs() if c.name == name))._fn

    def edited_calc(obj: Any) -> str:
        return real(obj) + ("\n# fixed" if obj is fn else "")

    _fresh(monkeypatch)
    monkeypatch.setattr(st, "_text", edited_calc)
    assert exam_version(exam) != before
    assert exam_version(unrelated) == before_other


def test_a_run_records_the_exam_it_was_taken_on(packs: dict[str, Any]) -> None:
    exam = packs["core_reasoning"].exam()
    run = asyncio.run(run_exam(exam, MockProvider(), "mock", seed=3, n=2))
    assert run.result.exam_version == exam_version(exam)


# -- pooling ---------------------------------------------------------------------------------


def test_one_full_pass_switches_the_topic_on() -> None:
    s = standing([_run(9)], Domain.DERIVATIVES, MODEL, exam=INFO)
    assert s.passed
    assert (s.correct, s.total, s.runs) == (9, 10, 1)
    assert s.line() == "passed (9/10 over 1 full run, needs 80%)"


def test_runs_are_pooled_so_a_later_poor_run_switches_it_off() -> None:
    assert not standing([_run(10), _run(5)], Domain.DERIVATIVES, MODEL, exam=INFO).passed
    # A failed run does not stop a topic for good either: 7 + 9 of 20 is 80%.
    s = standing([_run(7), _run(9)], Domain.DERIVATIVES, MODEL, exam=INFO)
    assert s.passed
    assert s.line().startswith("passed (16/20 over 2 full runs")


def test_try_outs_and_runs_on_an_earlier_exam_do_not_count() -> None:
    rows = [
        _run(2, 2, required=10),  # a try-out
        _run(10, version="fedcba9876543210"),  # an earlier exam
        _run(10, version=None),  # from before exams had versions
    ]
    s = standing(rows, Domain.DERIVATIVES, MODEL, exam=INFO)
    assert not s.passed
    assert s.runs == 0
    assert (s.tryouts, s.older) == (1, 2)
    assert s.line() == "no full run yet (1 try-out); 2 runs on an earlier exam version not counted"
    assert standing([_run(10, version=None)], Domain.DERIVATIVES, MODEL, exam=INFO).line() == (
        "not taken; 1 run on an earlier exam version not counted"
    )


def test_an_exam_without_a_fingerprint_counts_every_run() -> None:
    unknown = replace(INFO, version=None)
    assert standing([_run(10, version=None)], Domain.DERIVATIVES, MODEL, exam=unknown).passed
    assert standing([_run(10, version=None)], Domain.DERIVATIVES, MODEL).passed


def test_each_model_version_is_pooled_on_its_own() -> None:
    rows = [
        _run(10, model=f"{MODEL}-20261101"),
        _run(5, model=f"{MODEL}-20261201"),
        _run(10, model="model-b"),
        _run(10, domain=Domain.CORE_REASONING),
    ]
    s = standing(rows, Domain.DERIVATIVES, MODEL, exam=INFO)
    assert s.passed
    assert s.model == f"{MODEL}-20261101"
    assert s.others == (f"{MODEL}-20261201",)
    assert not standing(rows, Domain.DERIVATIVES, "model-c", exam=INFO).passed


def test_the_current_pass_mark_applies(packs: dict[str, Any]) -> None:
    strict = replace(INFO, threshold=0.95)
    assert not standing([_run(9)], Domain.DERIVATIVES, MODEL, exam=strict).passed
    exams = current_exams([packs["derivatives"], packs["core_reasoning"]])
    assert set(exams) == {Domain.DERIVATIVES, Domain.CORE_REASONING}
    assert exams[Domain.DERIVATIVES].threshold == packs["derivatives"].exam().pass_threshold


# -- the places that use it ---------------------------------------------------------------


def test_the_review_gate_drops_a_topic_whose_exam_changed(packs: dict[str, Any]) -> None:
    from questionme.review.loop import ExamPolicy

    pack = packs["derivatives"]
    now = exam_version(pack.exam())
    with Store.open() as store:
        store.exam_results.add(_run(10, version="fedcba9876543210"))
        gate = ExamPolicy(store, "mock", MODEL, packs=[pack])
        assert not gate.passed(Domain.DERIVATIVES)
        store.exam_results.add(_run(10, version=now))
        assert ExamPolicy(store, "mock", MODEL, packs=[pack]).passed(Domain.DERIVATIVES)
        store.exam_results.add(_run(4, version=now))
        assert not ExamPolicy(store, "mock", MODEL, packs=[pack]).passed(Domain.DERIVATIVES)


def test_setup_retakes_a_topic_whose_exam_changed(packs: dict[str, Any]) -> None:
    from questionme.config.settings import ModelChoice, ProviderKind, Settings
    from questionme.onboarding.steps import exams_to_take

    settings = Settings(default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model=MODEL))
    pack = packs["derivatives"]
    n = pack.exam().items_per_run

    def add(version: str | None) -> None:
        with Store.open() as store:
            store.exam_results.add(
                _run(n, n, required=n, version=version).model_copy(update={"provider": "anthropic"})
            )

    add("fedcba9876543210")
    assert "derivatives" in exams_to_take(settings)
    add(exam_version(pack.exam()))
    assert "derivatives" not in exams_to_take(settings)


def test_the_pr_check_export_keeps_every_full_run_on_the_current_exams(
    packs: dict[str, Any], tmp_path: Path
) -> None:
    from typer.testing import CliRunner

    from questionme.interfaces.cli.app import build_app

    now = exam_version(packs["derivatives"].exam())
    with Store.open() as store:
        kept = [_run(10, version=now), _run(6, version=now)]
        for r in [*kept, _run(10, version="fedcba9876543210"), _run(2, 2, version=now)]:
            store.exam_results.add(r)
    out = tmp_path / "exam-results.json"
    res = CliRunner().invoke(
        build_app(plugins=False),
        ["pr-check", "export-exams", "--provider", "mock", "--model", MODEL, "--out", str(out)],
    )
    assert res.exit_code == 0, res.output
    assert sorted(d["id"] for d in json.loads(out.read_text())) == sorted(r.id for r in kept)
    # 16 of 20 is exactly the pass mark.
    assert "switch on 1 topic(s): derivatives." in res.output
    assert "Left out 2 try-out(s) or run(s) on an earlier exam version." in res.output


def test_the_pr_check_keeps_failed_runs_for_pooling(tmp_path: Path) -> None:
    from questionme.prcheck.run import load_exam_results

    path = tmp_path / "exams.json"
    rows = [_run(10), _run(3)]
    path.write_text(json.dumps([r.model_dump(mode="json") for r in rows]))
    config = SimpleNamespace(
        review=SimpleNamespace(exam_results="exams.json"), resolve=lambda rel: tmp_path / rel
    )
    assert [r.id for r in load_exam_results(config)] == [r.id for r in rows]  # type: ignore[arg-type]


def test_a_learning_proposal_needs_a_pooled_pass_however_old(packs: dict[str, Any]) -> None:
    """Exams are a one-time cost: applying a proposal never asks for an exam again just
    because the pass is old, only when the exam itself changed."""
    from questionme.schedule.learning import exam_gate

    exams = current_exams([packs["derivatives"]])
    now = exams[Domain.DERIVATIVES].version
    proposal = SimpleNamespace(domains=[Domain.DERIVATIVES])
    with Store.open() as store:
        store.exam_results.add(_run(10, version="0" * 16))  # an earlier exam: does not count
        ids, missing = exam_gate(store, proposal, provider="mock", model=MODEL, exams=exams)  # type: ignore[arg-type]
        assert missing == [Domain.DERIVATIVES]
        old = _run(10, version=now, days_ago=400)
        store.exam_results.add(old)
        ids, missing = exam_gate(store, proposal, provider="mock", model=MODEL, exams=exams)  # type: ignore[arg-type]
        assert missing == []
        assert ids == [old.id]
        fresh = _run(9, version=now)
        store.exam_results.add(fresh)
        ids, missing = exam_gate(store, proposal, provider="mock", model=MODEL, exams=exams)  # type: ignore[arg-type]
        assert missing == []
        assert fresh.id in ids
        assert len(ids) == 2
