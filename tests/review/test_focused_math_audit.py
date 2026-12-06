"""Regressions found by the focused audit of the finance math (calculations, sandbox, exams)."""

from __future__ import annotations

import asyncio

from questionme.packs.loader import builtin_pack_dirs, load_pack
from questionme.review.base import ReviewContext
from questionme.review.packs import PackEvaluator, PackIndex
from questionme.review.tools import ToolBox
from questionme.sandbox.base import CalcResult, CodeOrigin
from questionme.schemas import (
    Actor,
    Domain,
    Evidence,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    QuestionProvenance,
    Review,
    Severity,
    Target,
    TargetKind,
    Verification,
    VerificationMethod,
)


def _ctx() -> ReviewContext:
    target = Target.create(TargetKind.ENGINE, "fake/model", "Fake model")
    review = Review(id=Review.make_id(), target_id=target.id, requested_by=Actor.user())
    return ReviewContext(review=review, target=target, domains=[Domain.CORE_REASONING])


def _hypothesis(ctx: ReviewContext, check_id: str) -> Hypothesis:
    return Hypothesis(
        id=Hypothesis.make_id(),
        target_id=ctx.target.id,
        review_id=ctx.review.id,
        kind=HypothesisKind.FAILURE_MODE,
        statement=f"{check_id}: fake",
        stake="fake",
        stake_severity=Severity.MEDIUM,
        domains=[Domain.CORE_REASONING],
        provenance=QuestionProvenance(provider="questionme", model="pack-check", check_id=check_id),
    )


def _settle(origin: CodeOrigin):
    (path,) = [p for p in builtin_pack_dirs() if p.name == "math_numerical"]
    toolbox = ToolBox([])
    result = CalcResult(
        function="compute" if origin is CodeOrigin.MODEL_WRITTEN else "numerics.density_integral",
        function_version="0",
        origin=origin,
        inputs={},
        outputs={"density_integral": 0.93, "min_density_ratio": 0.0},
        ok=True,
        sandboxed=True,
    )
    toolbox.calc_results[result.ref] = result
    ctx = _ctx()
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=ctx.target.id,
        summary="a calculation",
        verification=Verification(
            method=VerificationMethod.SANDBOX, check_ref=result.ref, scope="fake"
        ),
    )
    evaluator = PackEvaluator(PackIndex([load_pack(path)]), toolbox=toolbox)
    return asyncio.run(evaluator.evaluate(ctx, _hypothesis(ctx, "FIN-MN-013"), [ev]))


def test_a_finding_that_rests_on_model_written_code_says_so() -> None:
    """Sweep 2 noted that findings settled by model-written code carried no label; numbers
    from model-written code are labelled everywhere else they appear."""
    verdict = _settle(CodeOrigin.MODEL_WRITTEN)
    assert verdict.status is HypothesisStatus.SUPPORTED
    assert verdict.finding is not None
    assert verdict.finding.summary.endswith(
        " (computed ad hoc: density_integral, min_density_ratio)"
    )


def test_a_finding_from_a_tested_calculation_is_not_labelled() -> None:
    verdict = _settle(CodeOrigin.TESTED)
    assert verdict.status is HypothesisStatus.SUPPORTED
    assert verdict.finding is not None
    assert "computed ad hoc" not in verdict.finding.summary
    assert "model-written" not in verdict.finding.summary
