"""Ad hoc math in reviews: when no tested calculation fits, a review's own code computes the
number, and everything shown from it says "computed ad hoc" (figures, charts and tables,
findings, the "Already checked" line and the run log, in English and Chinese). Tested
calculations come first: code that a tested calculation could replace is planned again once
with that calculation in view."""

from __future__ import annotations

import asyncio
import base64
import json
import re
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

import pytest

from questionme.calc import registry
from questionme.i18n import ZH_CN, use_language
from questionme.models.base import ModelError
from questionme.models.mock import MockProvider
from questionme.packs.loader import builtin_pack_dirs, load_pack
from questionme.present import DataSources, PresentationOut, build_presentation, render
from questionme.present.html import visual_fragment
from questionme.review import adhoc
from questionme.review.base import ReviewContext
from questionme.review.budget import BudgetExhaustedError, BudgetMeter
from questionme.review.llm import ModelClient
from questionme.review.packs import PackEvaluator, PackIndex
from questionme.review.steps import (
    ModelEvaluator,
    ToolInvestigator,
    checked_line,
)
from questionme.review.tools import ToolBox, ToolKind
from questionme.review.transparency import log_lines
from questionme.sandbox import model_code
from questionme.sandbox.base import CalcRequest, CalcResult, CodeOrigin
from questionme.schemas import (
    Domain,
    Evidence,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    QuestionProvenance,
    ReviewBudget,
    Severity,
    SourceKind,
    SourceRef,
    Verification,
    VerificationMethod,
)

import factories

DRAWDOWN_CODE = """
def compute(inputs):
    equity = inputs["equity"]
    peak, worst = equity[0], 0.0
    for value in equity:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1)
    return {"max_drawdown": worst}
"""
GAPS_CODE = """
def compute(inputs):
    days = inputs["gaps"]
    return {"max_gap_days": max(days), "mean_gap_days": sum(days) / len(days)}
"""


class Sandbox:
    """Runs tested functions in-process and model code through its own executor, as the
    OS-isolated runner would (it accepts model code)."""

    accepts_model_code = True

    def __init__(self) -> None:
        self.requests: list[CalcRequest] = []
        self.calcs = registry()

    def run(self, request: CalcRequest) -> CalcResult:
        self.requests.append(request)
        if request.origin is CodeOrigin.MODEL_WRITTEN:
            outputs = model_code.execute(request.code or "", dict(request.inputs))
        else:
            fn = self.calcs.get(request.function)
            outputs = json.loads(
                fn(fn.input_model.model_validate(request.inputs)).model_dump_json()
            )
        return CalcResult(
            function=request.function,
            origin=request.origin,
            inputs=request.inputs,
            outputs=outputs,
            ok=True,
            sandboxed=True,
        )


class Recorder:
    def __init__(self, plans: list[Any] | None = None, verdict: dict[str, Any] | None = None):
        self.prompts: dict[str, list[str]] = {}
        self.plans = list(plans or [])
        self.verdict = verdict

    def __call__(self, request: Any) -> dict[str, Any]:
        self.prompts.setdefault(request.purpose, []).append(request.messages[-1].content)
        if request.purpose == "investigate":
            plan = self.plans.pop(0) if self.plans else {"calls": []}
            if isinstance(plan, Exception):
                raise plan
            return plan
        if request.purpose == "evaluate" and self.verdict is not None:
            return self.verdict
        return {}


def setup(
    plans: list[Any] | None = None,
    *,
    model_code: bool = True,
    verdict: dict[str, Any] | None = None,
    budget: ReviewBudget | None = None,
) -> tuple[Recorder, ToolBox, ModelClient, Sandbox]:
    rec = Recorder(plans, verdict)
    meter = BudgetMeter(budget or ReviewBudget())
    sandbox = Sandbox()
    toolbox = ToolBox([], calc=registry(), sandbox=sandbox, meter=meter, model_code=model_code)
    client = ModelClient(MockProvider(responder=rec), "mock-1", meter=meter)
    return rec, toolbox, client, sandbox


def context() -> ReviewContext:
    t = factories.target()
    return ReviewContext(review=factories.review(t), target=t)


def hypothesis(statement: str = "The strategy's worst loss may be understated") -> Hypothesis:
    return Hypothesis(
        id=Hypothesis.make_id(),
        target_id=factories.target().id,
        kind=HypothesisKind.FAILURE_MODE,
        statement=statement,
        stake="Position sizes would be too large",
        stake_severity=Severity.HIGH,
        domains=[Domain.QUANT_BACKTESTING],
    )


def code_plan(code: str, why: str, inputs: dict[str, Any]) -> dict[str, Any]:
    return {"calls": [{"tool": "code", "code": code, "inputs": json.dumps(inputs), "why": why}]}


EQUITY = {"equity": [100.0, 120.0, 90.0, 110.0]}


# -- tested first ------------------------------------------------------------------------


def test_names_match_what_code_computes() -> None:
    names = registry().names()

    def match(text: str) -> list[str]:
        return adhoc.matching_tested_calcs(names, adhoc.words_of(text))

    assert match("max drawdown of the equity curve " + DRAWDOWN_CODE) == ["risk.drawdown"]
    assert match("price the call with Black-Scholes; d1 = ...") == ["options.black_scholes"]
    assert match("callPrice = blackScholes(spot, strike)") == ["options.black_scholes"]
    assert match("wilsonInterval for the win rate") == ["stats.wilson_interval"]
    assert match("kelly fraction for this edge") == ["optimize.kelly_fraction"]
    # Common words alone match nothing: a variable called strike, rate, gap or test.
    assert match("how far the strike is from spot: strike / spot - 1") == []
    assert match("measure the feed gaps " + GAPS_CODE) == []
    assert match("t test of the rate gap") == []
    assert len(match("implied volatility, black scholes, kelly fraction, max drawdown")) == (
        adhoc.MAX_OFFERED
    )
    # A calculation the plan was already shown with its inputs is not offered again.
    assert adhoc.matching_tested_calcs(names, adhoc.words_of("drawdown"), {"risk.drawdown"}) == []


def test_code_a_tested_calculation_covers_is_planned_again_with_it_in_view() -> None:
    first = code_plan(DRAWDOWN_CODE, "max drawdown of the equity curve", EQUITY)
    second = {
        "calls": [
            {
                "tool": "calc",
                "function": "risk.drawdown",
                "inputs": json.dumps({"values": EQUITY["equity"], "kind": "equity"}),
                "why": "max drawdown with the tested function",
            }
        ]
    }
    rec, toolbox, client, sandbox = setup([first, second])
    inv = ToolInvestigator(client, toolbox)
    h = hypothesis()
    evidence = asyncio.run(inv.investigate(context(), h))
    first_prompt, again = rec.prompts["investigate"]
    assert "Your first plan" not in first_prompt
    assert "- call 1: risk.drawdown" in again
    assert "Your first plan:" in again
    assert "max drawdown of the equity curve" in again
    assert '"name": "risk.drawdown"' in again
    assert '"input_schema"' in again
    # The tested function ran; the code did not.
    assert [c.kind for c in toolbox.calls] == [ToolKind.CALC]
    assert [r.origin for r in sandbox.requests] == [CodeOrigin.TESTED]
    assert inv.tested_first[h.id] == "offered risk.drawdown; used risk.drawdown"
    assert evidence
    assert not adhoc.is_ad_hoc(evidence[0])
    # Its schema is shown whenever this concern is planned again, and it is not offered twice.
    asyncio.run(inv.investigate(context(), h))
    assert len(rec.prompts["investigate"]) == 3
    assert "risk.drawdown" in inv.schema_shortlist(h, [])


def test_the_model_may_keep_its_code_when_no_tested_calculation_fits() -> None:
    plan = code_plan(DRAWDOWN_CODE, "max drawdown of the equity curve", EQUITY)
    kept = code_plan(
        DRAWDOWN_CODE,
        "drawdown measured from the first close only; risk.drawdown measures it from every peak",
        EQUITY,
    )
    _rec, toolbox, client, _sandbox = setup([plan, kept])
    inv = ToolInvestigator(client, toolbox)
    h = hypothesis()
    (ev,) = asyncio.run(inv.investigate(context(), h))
    assert [c.kind for c in toolbox.calls] == [ToolKind.CODE]
    assert inv.tested_first[h.id] == "offered risk.drawdown; used none of them, kept 1 code call(s)"
    assert adhoc.is_ad_hoc(ev)
    assert ev.summary.startswith("Computed ad hoc: code this review wrote, model.code_")
    assert "not a tested function" in ev.summary


def test_code_with_no_tested_match_runs_without_a_second_plan() -> None:
    rec, toolbox, client, _ = setup([code_plan(GAPS_CODE, "feed gaps", {"gaps": [1, 4]})])
    inv = ToolInvestigator(client, toolbox)
    h = hypothesis()
    asyncio.run(inv.investigate(context(), h))
    assert len(rec.prompts["investigate"]) == 1
    assert [c.kind for c in toolbox.calls] == [ToolKind.CODE]
    assert h.id not in inv.tested_first


def test_a_failed_or_empty_second_plan_keeps_the_first() -> None:
    plan = code_plan(DRAWDOWN_CODE, "max drawdown of the equity curve", EQUITY)
    for second, said in (
        (ModelError("provider down"), "the second plan failed"),
        ({"calls": []}, "the second plan had no calls"),
    ):
        _rec, toolbox, client, _ = setup([plan, second])
        inv = ToolInvestigator(client, toolbox)
        h = hypothesis()
        asyncio.run(inv.investigate(context(), h))
        assert [c.kind for c in toolbox.calls] == [ToolKind.CODE]
        assert said in inv.tested_first[h.id]


def test_no_second_plan_once_the_investigation_budget_is_spent() -> None:
    plan = code_plan(DRAWDOWN_CODE, "max drawdown of the equity curve", EQUITY)
    rec, toolbox, client, _ = setup([plan], budget=ReviewBudget(max_cost_usd=Decimal("1")))
    assert toolbox.meter is not None
    toolbox.meter.charge_cost(Decimal("0.9"))  # only the share kept for asking is left
    inv = ToolInvestigator(client, toolbox)
    # No plan at all: an investigating call is refused before it can spend the share kept
    # for asking (it used to be checked only between concerns).
    with pytest.raises(BudgetExhaustedError):
        asyncio.run(inv.investigate(context(), hypothesis()))
    assert not rec.prompts.get("investigate")


def test_no_second_plan_when_code_is_off() -> None:
    plan = code_plan(DRAWDOWN_CODE, "max drawdown of the equity curve", EQUITY)
    rec, toolbox, client, _ = setup([plan], model_code=False)
    inv = ToolInvestigator(client, toolbox)
    asyncio.run(inv.investigate(context(), hypothesis()))
    assert len(rec.prompts["investigate"]) == 1
    assert not toolbox.calls  # a code call is not run when code is off


# -- the label ---------------------------------------------------------------------------


def _ad_hoc_evidence(toolbox: ToolBox) -> tuple[Evidence, CalcResult]:
    outcome = asyncio.run(toolbox.calc_code(GAPS_CODE, {"gaps": [0, 2, 3]}))
    assert outcome.ok
    assert outcome.calc is not None
    ev = toolbox.evidence_for(
        outcome, target_id=factories.target().id, purpose="feed gaps", snapshot_id=None
    )
    return ev, outcome.calc


def test_already_checked_lines_say_computed_ad_hoc() -> None:
    _, toolbox, _, _ = setup()
    ev, calc = _ad_hoc_evidence(toolbox)
    line = checked_line(ev)
    assert line.startswith("Computed ad hoc: code this review wrote, model.code_")
    assert "outputs" not in line  # the figures show the numbers
    zh = checked_line(ev, ZH_CN)
    assert zh == f"临时计算：运行了本次评审自己编写的代码 {calc.function}（不是经过测试的函数）。"
    # Evidence stored by reviews before the label changed still reads the same way.
    old = ev.model_copy(
        update={
            "summary": ev.summary.replace(
                f"Computed ad hoc: code this review wrote, {calc.function}",
                f"Model-written calculation {calc.function}",
            ),
            "sources": [
                ev.sources[0].model_copy(update={"title": f"{calc.function} (model-written)"})
            ],
        }
    )
    assert adhoc.is_ad_hoc(old)
    assert checked_line(old, ZH_CN) == zh


def test_a_finding_resting_on_code_says_it_was_computed_ad_hoc() -> None:
    for language, note in (
        ("en", " (computed ad hoc: {name})"),
        (ZH_CN, "（临时计算：{name}）"),
    ):
        _, toolbox, client, _ = setup()
        ev, calc = _ad_hoc_evidence(toolbox)
        rec = Recorder(
            verdict={
                "status": "supported",
                "note": "The gaps are long.",
                "evidence_ids": [ev.id],
                "finding_summary": "The feed went quiet for three days.",
            }
        )
        client = ModelClient(MockProvider(responder=rec), "mock-1")
        verdict = asyncio.run(
            ModelEvaluator(client, language=language).evaluate(context(), hypothesis(), [ev])
        )
        assert verdict.finding is not None
        assert verdict.finding.summary == "The feed went quiet for three days." + note.format(
            name=calc.function
        )


def test_a_finding_from_tested_calculations_has_no_note() -> None:
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=factories.target().id,
        summary="Calculation stats.wilson_interval (sandboxed) for: win rate.",
        verification=Verification(
            method=VerificationMethod.SANDBOX, check_ref="calc:abc", scope="tested"
        ),
        sources=[
            SourceRef(
                kind=SourceKind.SANDBOX,
                locator="calc:abc",
                title="stats.wilson_interval",
                untrusted=False,
            )
        ],
    )
    rec = Recorder(
        verdict={
            "status": "supported",
            "note": "n",
            "evidence_ids": [ev.id],
            "finding_summary": "s",
        }
    )
    client = ModelClient(MockProvider(responder=rec), "mock-1")
    verdict = asyncio.run(ModelEvaluator(client).evaluate(context(), hypothesis(), [ev]))
    assert verdict.finding is not None
    assert verdict.finding.summary == "s"
    assert verdict.status is HypothesisStatus.SUPPORTED


def _comparison(toolbox: ToolBox, evidence: Sequence[Evidence] = ()) -> Any:
    """Two results of this review side by side (the first two it computed)."""
    left, right = list(toolbox.calc_results)[:2]
    out = PresentationOut(
        format="comparison",
        title="Before and after",
        request={
            "left": {"label": "before", "ref": left, "path": "outputs"},
            "right": {"label": "after", "ref": right, "path": "outputs"},
        },
    )
    return build_presentation(
        out, DataSources(calcs=toolbox.calc_results, fetched={}, evidence=list(evidence))
    )


def test_charts_and_tables_of_ad_hoc_numbers_say_so() -> None:
    _, toolbox, _, _ = setup()
    ev, calc = _ad_hoc_evidence(toolbox)
    asyncio.run(toolbox.calc_code(GAPS_CODE, {"gaps": [1, 5]}))
    p = _comparison(toolbox, [ev])
    assert p.ad_hoc
    assert all(s.ad_hoc for s in p.sources)
    text = render.describe(p)
    assert render.ad_hoc_caption() in text
    assert f"{calc.function} ({calc.ref}, computed ad hoc)" in text
    q = factories.question(factories.target()).model_copy(update={"presentation": p})
    page = visual_fragment(q)
    assert "Computed ad hoc: these numbers come from code this review wrote" in page
    assert " (computed ad hoc)" in page
    picture = render.svg(p)
    if picture is not None:  # matplotlib draws the caption into the picture itself
        assert "Computed ad hoc" in picture
    with use_language(ZH_CN):
        assert "临时计算：这些数字来自本次评审自己编写的代码" in render.describe(p)
        assert "（临时计算）" in visual_fragment(q)


def test_charts_of_tested_numbers_carry_no_label() -> None:
    _, toolbox, _, _ = setup()
    asyncio.run(toolbox.calc("stats.wilson_interval", {"successes": 7, "trials": 12}))
    asyncio.run(toolbox.calc("stats.wilson_interval", {"successes": 9, "trials": 12}))
    p = _comparison(toolbox)
    assert not p.ad_hoc
    assert "computed ad hoc" not in render.describe(p).lower()
    q = factories.question(factories.target()).model_copy(update={"presentation": p})
    assert "computed ad hoc" not in visual_fragment(q).lower()


def test_figures_from_code_are_labelled_in_the_question_language() -> None:
    assert adhoc.figure_suffix() == " (computed ad hoc)"
    assert adhoc.figure_suffix(ZH_CN) == "（临时计算）"


def test_the_run_log_names_code_and_tested_first_offers() -> None:
    log = {
        "log_found": True,
        "model_calls": [],
        "model_cost_usd": "0",
        "tool_calls": [
            {
                "kind": "code",
                "connector": None,
                "what": "model.code_abc",
                "ok": True,
                "ms": 900,
            }
        ],
        "sources": ["code computed ad hoc"],
        "tested_first": {"hyp_1": "offered risk.drawdown; used risk.drawdown"},
    }
    text = "\n".join(log_lines(log))
    assert "sources: code computed ad hoc" in text
    assert "✓ computed ad hoc model.code_abc (900 ms)" in text
    assert "Tested calculations offered in place of code a plan wrote" in text
    assert "hyp_1: offered risk.drawdown; used risk.drawdown" in text
    with use_language(ZH_CN):
        zh = "\n".join(log_lines(log))
    assert "临时计算的代码" in zh
    assert "✓ 临时计算 model.code_abc" in zh
    assert "代码片段" not in zh  # the code-excerpt format's name, not a tool call's
    # A log saved before this change named the source "model-written code".
    old = "\n".join(log_lines({**log, "sources": ["model-written code"]}))
    assert "sources: code computed ad hoc" in old


@pytest.mark.parametrize("language", ["en", ZH_CN])
def test_the_code_tool_and_prompts_say_tested_first(language: str) -> None:
    from questionme.review import prompts

    _, toolbox, _, _ = setup()
    (spec,) = [s for s in toolbox.catalog() if s.kind is ToolKind.CODE]
    assert spec.description.startswith("Only when no tested calculation fits")
    assert "labelled computed ad hoc" in spec.description
    assert "Tested functions come\nfirst" in prompts.INVESTIGATE
    assert "computed ad hoc" in prompts.in_language(prompts.EVALUATE, language)


def test_pr_comments_keep_ad_hoc_figures_apart_from_tested_ones() -> None:
    from questionme.prcheck.comment import _question_block
    from questionme.schemas import Figure

    q = factories.question(factories.target())
    q = q.model_copy(
        update={
            "figures": [
                Figure(label="fill gap", value="-18%", calc_ref="calc:0123abcd"),
                Figure(
                    label="largest feed gap (days)" + adhoc.figure_suffix(),
                    value="3",
                    calc_ref="calc:4567abcd",
                ),
            ]
        }
    )
    # Markdown brackets in a label are escaped in a PR comment.
    text = "\n".join(_question_block(1, q)).replace("\\(", "(").replace("\\)", ")")
    assert "Computed by tested code: fill gap = -18%" in text
    assert (
        "Computed ad hoc (code the review wrote, not a tested function): "
        "largest feed gap (days) = 3"
    ) in text
    assert "largest feed gap (days) (computed ad hoc)" not in text


def test_every_figure_suffix_is_recognised() -> None:
    for language in ("en", ZH_CN):
        label = "gap" + adhoc.figure_suffix(language)
        assert adhoc.is_ad_hoc_figure(label)
        assert adhoc.without_figure_suffix(label) == "gap"
    assert adhoc.is_ad_hoc_figure("gap (model-written calculation)")
    assert not adhoc.is_ad_hoc_figure("gap (days)")


def test_a_number_computed_ad_hoc_is_never_shown_unlabelled_in_the_text() -> None:
    """Audit round 1: a figure's value may be named in the question's text, and that held
    for figures computed ad hoc too, so their numbers reached the text with no label."""
    from questionme.review.quality import QualityGate
    from questionme.schemas import Figure
    from review.test_quality import make_ctx, q, screen

    ctx, h = make_ctx()
    text = "The feed went quiet for 4 days: was that a vendor outage?"
    ad_hoc = q(
        ctx,
        h,
        text,
        figures=[Figure(label="longest gap" + adhoc.figure_suffix(), value="4", calc_ref="calc:1")],
    )
    result = screen(ctx, [ad_hoc], calc_refs=lambda: {"calc:1"})
    assert not result.accepted
    assert result.log[0].gate is QualityGate.NUMBERS
    # The same question without the number in its text keeps the figure, labelled.
    plain = ad_hoc.model_copy(update={"text": "The feed went quiet: was that a vendor outage?"})
    (kept,) = screen(ctx, [plain], calc_refs=lambda: {"calc:1"}).accepted
    assert kept.figures[0].label == "longest gap (computed ad hoc)"
    # A tested figure's value may still be named.
    tested = ad_hoc.model_copy(
        update={"figures": [Figure(label="longest gap", value="4", calc_ref="calc:1")]}
    )
    assert screen(ctx, [tested], calc_refs=lambda: {"calc:1"}).accepted


def test_the_ask_prompt_keeps_ad_hoc_numbers_in_figures() -> None:
    from questionme.review import prompts

    assert "A number from code computed ad hoc goes only in a figure" in prompts.ASK


def test_a_worked_example_from_code_is_not_called_tested() -> None:
    """Audit round 1: a worked example drawn from ad hoc code said it came from "the tested
    calculation model.code_..."."""
    _, toolbox, _, _ = setup()
    ev, calc = _ad_hoc_evidence(toolbox)
    out = PresentationOut(
        format="worked_example",
        title="Feed gaps",
        request={"ref": calc.ref, "mark": ["max_gap_days"]},
    )
    p = build_presentation(out, DataSources(calcs=toolbox.calc_results, fetched={}, evidence=[ev]))
    text = render.describe(p)
    assert "tested calculation model.code_" not in text
    assert f"Worked example computed ad hoc by code this review wrote ({calc.function})" in text
    with use_language(ZH_CN):
        assert "计算示例为临时计算，由本次评审自己编写的代码算出" in render.describe(
            build_presentation(
                out, DataSources(calcs=toolbox.calc_results, fetched={}, evidence=[ev])
            )
        )
    # A tested one still says so.
    asyncio.run(toolbox.calc("stats.wilson_interval", {"successes": 7, "trials": 12}))
    tested_ref = next(r for r, c in toolbox.calc_results.items() if c.origin is CodeOrigin.TESTED)
    tested = build_presentation(
        PresentationOut(
            format="worked_example",
            title="Win rate",
            request={"ref": tested_ref, "mark": ["lower"]},
        ),
        DataSources(calcs=toolbox.calc_results, fetched={}),
    )
    assert "Worked example from the tested calculation stats.wilson_interval." in render.describe(
        tested
    )


DENSITY_CODE = """
def compute(inputs):
    xs, ps = inputs["x"], inputs["p"]
    area = sum((xs[i + 1] - xs[i]) * (ps[i] + ps[i + 1]) / 2 for i in range(len(xs) - 1))
    return {"area": area, "lowest_over_peak": min(ps) / max(ps)}
"""


def _density_finding(code_written: bool) -> str:
    """FIN-MN-013 settled on facts the model read from one piece of evidence: what the
    review's own code computed, or a tested calculation."""
    _, toolbox, _, _ = setup()
    if code_written:
        outcome = asyncio.run(
            toolbox.calc_code(DENSITY_CODE, {"x": [0, 1, 2], "p": [0.1, 0.6, 0.23]})
        )
    else:
        outcome = asyncio.run(toolbox.calc("stats.wilson_interval", {"successes": 7, "trials": 12}))
    assert outcome.ok
    assert outcome.calc is not None
    ev = toolbox.evidence_for(
        outcome, target_id=factories.target().id, purpose="the density", snapshot_id=None
    )
    if code_written:  # the code's own names, which are not the check's fact names
        outputs = outcome.calc.outputs or {}
        integral = str(outputs["area"])
        lowest = str(outputs["lowest_over_peak"])
    else:  # the tested result read as text, with the numbers the check needs
        integral, lowest = "0.765", "0.16"
        ev = ev.model_copy(
            update={"summary": f'{ev.summary} {{"area": {integral}, "lowest": {lowest}}}'}
        )

    def extract(request: Any) -> dict[str, Any]:
        found = re.findall(r"evd_[0-9a-f]+", request.messages[-1].content)[0]
        return {
            "facts": [
                {
                    "name": name,
                    "value": float(quote),
                    "evidence_id": found,
                    "quote": quote,
                }
                for name, quote in (("density_integral", integral), ("min_density_ratio", lowest))
            ]
        }

    client = ModelClient(
        MockProvider(responder=lambda r: extract(r) if r.purpose == "extract_facts" else {}),
        "mock-1",
    )
    (path,) = [p for p in builtin_pack_dirs() if p.name == "math_numerical"]
    evaluator = PackEvaluator(PackIndex([load_pack(path)]), toolbox=toolbox, client=client)
    ctx = context()
    h = hypothesis("FIN-MN-013: fake").model_copy(
        update={
            "provenance": QuestionProvenance(
                provider="questionme", model="pack-check", check_id="FIN-MN-013"
            )
        }
    )
    verdict = asyncio.run(evaluator.evaluate(ctx, h, [ev]))
    assert verdict.status is HypothesisStatus.SUPPORTED, verdict
    assert verdict.finding is not None
    return verdict.finding.summary


def test_facts_read_from_code_output_carry_the_ad_hoc_note() -> None:
    """Audit round 1: a pack check whose facts the model read from code output (named
    differently from the check's facts) gave a finding with no "computed ad hoc" note."""
    assert _density_finding(code_written=True).endswith(
        " (computed ad hoc: density_integral, min_density_ratio)"
    )
    assert "computed ad hoc" not in _density_finding(code_written=False)


def test_tested_sources_are_written_as_before() -> None:
    """Audit round 1: the new flag is left out when false, so a question with only tested
    numbers is written exactly as before and an older QuestionMe still reads it (a PR check
    payload from a newer Action, for instance; records are strict about unknown fields)."""
    from questionme.schemas.presentation import PresentationSource

    tested = PresentationSource(ref="calc:abc", title="stats.wilson_interval")
    assert "ad_hoc" not in tested.model_dump()
    assert "ad_hoc" not in tested.model_dump_json()
    ad_hoc = PresentationSource(ref="calc:def", title="model.code_x", ad_hoc=True)
    assert PresentationSource.model_validate_json(ad_hoc.model_dump_json()).ad_hoc


CODE_REF = re.compile(r'"calc_ref": "(calc:[0-9a-f]+)", "function": "model\.code_[0-9a-f]+"')


@pytest.mark.parametrize("language", ["en", ZH_CN])
def test_a_whole_review_labels_what_its_own_code_computed(language: str) -> None:
    """Audit round 2, end to end: a review whose plan writes code (with a tested calculation
    of a similar name offered first and ruled out) asks a question whose figure, worked
    example and "Already checked" line say computed ad hoc, as does its run log; a label
    the model ended with "(computed ad hoc)" itself does not get it twice."""
    from questionme.review.engine import build_engine
    from questionme.review.loop import ReviewLoop
    from questionme.review.service import create_review, resolve_target
    from questionme.review.transparency import review_log
    from questionme.schedule.delivery import question_block
    from questionme.schemas import Actor, TargetKind
    from questionme.store import Store
    from review_fakes import (
        TRACKER,
        ScriptedProvider,
        prompt_of,
        ready_store,
        tracker_config,
    )
    from review_fakes import tracker_handlers as handlers

    zh = language == ZH_CN
    plan = code_plan(
        DRAWDOWN_CODE, "max drawdown of the equity curve", {"equity": [100, 120, 90, 110]}
    )
    name = "从峰值回落最多" if zh else "worst fall from a peak"
    suffix = adhoc.figure_suffix(language)
    asked_again: list[str] = []
    planned: list[str] = []

    def investigate(r: Any) -> dict[str, Any]:
        p = prompt_of(r)
        if "Plan again." in p:
            asked_again.append(p)
            kept = json.loads(json.dumps(plan))
            kept["calls"][0]["why"] = (
                "max drawdown of the equity curve; risk.drawdown needs a return series, "
                "and this record keeps only equity"
            )
            return kept
        first = not planned
        planned.append(p)
        return plan if first else {"calls": []}

    def ask(r: Any) -> dict[str, Any]:
        p = prompt_of(r)
        found = set(CODE_REF.findall(p))
        assert len(found) == 1, p[:2000]
        (ref,) = found
        hid = re.findall(r"hyp_[0-9a-f]+", p)[0]
        return {
            "questions": [
                {
                    "hypothesis_id": hid,
                    "text": "这个策略按哪个亏损上限来定仓位，用的是哪条曲线？"
                    if zh
                    else "Which loss limit was the strategy sized against, and on which curve?",
                    "why_it_matters": "A deeper loss than reported could breach the limit.",
                    "what_would_resolve": "The limit and the curve it was checked on.",
                    "severity": "high",
                    "figures": [
                        {
                            "label": name + suffix,  # the model's own ending is dropped
                            "calc_ref": ref,
                            "output_key": "max_drawdown",
                        }
                    ],
                    "presentation": {
                        "format": "worked_example",
                        "title": "Worst fall from a peak",
                        "request": {"ref": ref, "mark": ["max_drawdown"]},
                    },
                }
            ]
        }

    provider = ScriptedProvider(
        {
            **handlers(),
            "hypothesize": lambda r: (
                {
                    "hypotheses": [
                        {
                            "kind": "hidden_assumption",
                            "statement": "The strategy's worst loss may be understated",
                            "stake": "A deeper loss than reported could breach its limit",
                            "severity": "high",
                            "domains": ["quant_backtesting"],
                        }
                    ]
                }
                if "Iteration 1." in prompt_of(r)
                else {"hypotheses": []}
            ),
            "investigate": investigate,
            "evaluate": lambda r: {
                "status": "unresolved",
                "note": "The curve falls a quarter from its peak; the limit is not recorded.",
                "evidence_ids": re.findall(r"evd_[0-9a-f]+", prompt_of(r))[:1],
                "why_only_the_user_can_answer": "only the user knows the limit",
            },
            "ask": ask,
        }
    )
    store = Store.open()
    ready_store(store)
    config = tracker_config(
        provider, calc=registry(), sandbox=Sandbox(), packs=[], question_language=language
    )
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["engine"])
    review = create_review(store, target, requested_by=Actor.user())
    done = asyncio.run(ReviewLoop(store, build_engine(store, review, config)).run(review.id))
    with store:
        assert done.error is None, done.error
        (question,) = store.questions.find(review_id=done.id)
        (figure,) = question.figures
        assert figure.label == name + suffix
        assert figure.value == "-0.25"
        assert question.presentation is not None
        assert question.presentation.ad_hoc
        assert ("临时计算" if zh else "computed ad hoc") in question.presentation.description
        assert any(
            c.what.startswith("临时计算：" if zh else "Computed ad hoc:") for c in question.checked
        )
        with use_language(language):
            assert f"{name}{suffix} -0.25" in question_block(store, question, 1)
        log = review_log(store, done.id)
    assert asked_again, "the tested calculation of a similar name was not offered"
    assert "risk.drawdown" in asked_again[0]
    with use_language(language):
        text = "\n".join(log_lines(log))
    assert ("临时计算的代码" if zh else "code computed ad hoc") in text
    assert "offered risk.drawdown; used none of them, kept 1 code call(s)" in text


def test_the_digest_keeps_the_label_when_it_shortens_one() -> None:
    """Audit round 2: the digest cut figure labels at 80 characters, which could drop the
    "computed ad hoc" ending of a long label."""
    from questionme.schedule.delivery import _figure_label

    long = "largest gap between two consecutive fills of the same order across all venues"
    for suffix in (adhoc.figure_suffix(), adhoc.figure_suffix(ZH_CN)):
        shown = _figure_label(long + suffix, 80)
        assert shown.endswith(suffix)
        assert len(shown) <= 80
        assert "…" in shown
    assert _figure_label("short", 80) == "short"


def test_a_narrow_picture_wraps_its_ad_hoc_caption() -> None:
    """Audit round 3: a one-column table is under 3 inches wide, and its "computed ad hoc"
    caption ran off the edge. The caption now breaks into lines that fit, at spaces or
    between Chinese characters, and the picture grows to hold them."""
    from questionme.i18n import width
    from questionme.present import style

    for language in ("en", ZH_CN):
        with use_language(language):
            text = render.ad_hoc_caption()
        lines = style.caption_lines(text, 2.7)
        assert len(lines) > 1
        columns = int(2.7 * 72 / (style.CAPTION_SIZE * 0.55))
        assert all(width(line) <= columns for line in lines), lines
        joiner = "" if language == ZH_CN else " "
        assert joiner.join(lines) == text
    assert style.caption_lines("short", 8.0) == ["short"]

    _, toolbox, _, _ = setup()
    code = "def compute(inputs):\n    return {'rows': [{'day': 1}, {'day': 2}]}\n"
    outcome = asyncio.run(toolbox.calc_code(code, {}))
    assert outcome.calc is not None
    out = PresentationOut(
        format="table",
        title="Days",
        request={
            "ref": outcome.calc.ref,
            "path": "outputs.rows",
            "columns": ["day"],
            "highlight": [{"row": 1}],
        },
    )
    p = build_presentation(out, DataSources(calcs=toolbox.calc_results, fetched={}))
    assert p.ad_hoc
    plain = p.model_copy(
        update={"sources": [s.model_copy(update={"ad_hoc": False}) for s in p.sources]}
    )
    drawn, tested = render.svg(p), render.svg(plain)
    assert drawn is not None
    assert tested is not None
    assert "these numbers come" in drawn  # svg keeps text as text
    assert "these numbers come" not in tested
    heights = [re.search(r'<svg[^>]* height="([0-9.]+)pt"', svg) for svg in (drawn, tested)]
    assert heights[0] is not None
    assert heights[1] is not None
    assert float(heights[0].group(1)) > float(heights[1].group(1))


def test_the_page_shows_the_caption_once() -> None:
    """Audit round 3: the question page showed the caption as text and again inside the
    picture under it. A picture on a page leaves its title and caption to the page; a
    picture on its own (a notification, a file) still carries both."""
    _, toolbox, _, _ = setup()
    code = "def compute(inputs):\n    return {'equity': inputs['equity']}\n"
    outcome = asyncio.run(toolbox.calc_code(code, {"equity": [100, 120, 90, 110]}))
    assert outcome.calc is not None
    p = build_presentation(
        PresentationOut(
            format="chart",
            title="Equity",
            request={
                "chart": "line",
                "x_label": "day",
                "y_label": "equity",
                "series": [{"name": "equity", "ref": outcome.calc.ref, "y": "outputs.equity"}],
                "marks": [{"kind": "point", "label": "lowest", "at": "min"}],
            },
        ),
        DataSources(calcs=toolbox.calc_results, fetched={}),
    )
    q = factories.question(factories.target()).model_copy(update={"presentation": p})
    page = visual_fragment(q)
    pictures = re.findall(r'src="data:image/svg\+xml;base64,([^"]+)"', page)
    assert len(pictures) == 1
    drawn = base64.b64decode(pictures[0]).decode("utf-8")
    assert "these numbers come" not in drawn
    assert page.count("these numbers come from code this review wrote") == 1
    alone = render.svg(p)
    assert alone is not None
    assert "these numbers come" in alone
