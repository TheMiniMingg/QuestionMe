"""Model-written calculations in a review (roadmap step 6): offered only with an
OS-isolated sandbox, labelled model-written on evidence, figures and the tool log."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Mapping
from typing import Any

import pytest

from questionme.models.base import ModelRequest
from questionme.review.tools import ToolBox, ToolKind
from questionme.sandbox import model_code
from questionme.sandbox.base import CalcRequest, CalcResult, CodeOrigin
from questionme.sandbox.isolation import Isolation, available
from questionme.store import Store
from review_fakes import (
    ScriptedProvider,
    prompt_of,
    ready_store,
    tracker_handlers,
)

CODE = """
def compute(inputs):
    days = inputs["gaps"]
    return {"max_gap_days": max(days), "mean_gap_days": sum(days) / len(days)}
"""


class FakeSandbox:
    """Stands in for the OS-isolated runner; records what it was asked to run."""

    def __init__(self, *, accepts: bool = True, origin: CodeOrigin = CodeOrigin.MODEL_WRITTEN):
        self.accepts_model_code = accepts
        self.origin = origin
        self.requests: list[CalcRequest] = []

    def run(self, request: CalcRequest) -> CalcResult:
        self.requests.append(request)
        outputs = model_code.execute(request.code or "", dict(request.inputs))
        return CalcResult(
            function=request.function,
            origin=self.origin,
            inputs=request.inputs,
            outputs=outputs,
            ok=True,
            sandboxed=True,
        )


def run(coro: Any) -> Any:
    return asyncio.run(coro)


def test_code_tool_is_offered_only_with_an_isolated_sandbox() -> None:
    assert not ToolBox(model_code=True).model_code_enabled  # no sandbox
    assert not ToolBox(sandbox=FakeSandbox(), model_code=False).model_code_enabled
    assert not ToolBox(sandbox=FakeSandbox(accepts=False), model_code=True).model_code_enabled
    box = ToolBox(sandbox=FakeSandbox(), model_code=True)
    assert box.model_code_enabled
    assert [s.name for s in box.catalog() if s.kind is ToolKind.CODE] == ["code"]
    assert not [s for s in ToolBox().catalog() if s.kind is ToolKind.CODE]


def test_code_tool_runs_and_labels_its_evidence() -> None:
    sandbox = FakeSandbox()
    box = ToolBox(sandbox=sandbox, model_code=True)
    outcome = run(box.calc_code(CODE, {"gaps": [1, 3, 2]}))
    assert outcome.ok, outcome.call.error
    (req,) = sandbox.requests
    assert req.origin is CodeOrigin.MODEL_WRITTEN
    assert req.function == model_code.function_name(CODE)
    assert outcome.call.kind is ToolKind.CODE
    assert outcome.call.code == CODE
    assert outcome.call.calc_ref in box.calc_results
    ev = box.evidence_for(
        outcome, target_id="tgt_" + "0" * 16, purpose="gap size", snapshot_id=None
    )
    assert ev.summary.startswith("Model-written calculation model.code_")
    assert "not a tested function" in ev.summary
    assert "max_gap_days" in ev.summary
    assert ev.verification is not None
    assert "untested" in ev.verification.scope
    assert ev.sources[0].untrusted


def test_code_tool_refusals_are_recorded_not_raised() -> None:
    off = ToolBox(sandbox=FakeSandbox(), model_code=False)
    out = run(off.calc_code(CODE, {"gaps": [1]}))
    assert not out.ok
    assert "off" in (out.call.error or "")

    box = ToolBox(sandbox=FakeSandbox(), model_code=True)
    bad = run(box.calc_code("import os\ndef compute(i):\n    return {}", {}))
    assert not bad.ok
    assert "import of 'os'" in (bad.call.error or "")
    assert box.sandbox.requests == []  # type: ignore[union-attr]

    lying = ToolBox(sandbox=FakeSandbox(origin=CodeOrigin.TESTED), model_code=True)
    out = run(lying.calc_code(CODE, {"gaps": [1]}))
    assert not out.ok
    assert not lying.calc_results
    assert len(box.calls) == 1
    assert len(off.calls) == 1


# -- end to end ------------------------------------------------------------------------

MW_REF = re.compile(r'"calc_ref": "(calc:[0-9a-f]+)", "function": "model\.code_[0-9a-f]+"')


def _investigate(r: ModelRequest) -> Mapping[str, Any]:
    if "DATA-INT-002" in prompt_of(r) and '"name": "code"' in prompt_of(r):
        return {
            "calls": [
                {
                    "tool": "code",
                    "code": CODE,
                    "inputs": {"gaps": [0, 2, 3]},
                    "why": "measure the feed gaps",
                }
            ]
        }
    return tracker_handlers()["investigate"](r)


def _ask(r: ModelRequest) -> Mapping[str, Any]:
    out = dict(tracker_handlers()["ask"](r))
    ref = MW_REF.search(prompt_of(r))
    if ref:
        for q in out["questions"]:
            q["figures"] = [
                {
                    "label": "largest feed gap (days)",
                    "calc_ref": ref.group(1),
                    "output_key": "max_gap_days",
                }
            ]
            break
    return out


def review_with(sandbox: Any) -> tuple[Any, Any, Store]:
    from questionme.review.engine import build_engine
    from questionme.review.loop import ReviewLoop
    from questionme.review.service import create_review, resolve_target
    from questionme.schemas import Actor, TargetKind
    from review_fakes import TRACKER, tracker_config

    handlers = {**tracker_handlers(), "investigate": _investigate, "ask": _ask}
    provider = ScriptedProvider(handlers)
    store = Store.open()
    ready_store(store)
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(store, review, tracker_config(provider, sandbox=sandbox))
    done = asyncio.run(ReviewLoop(store, engine).run(review.id))
    return done, engine, store


def _check_review(sandbox: Any) -> None:
    done, engine, store = review_with(sandbox)
    with store:
        assert done.status.value == "done", done.error
        code_calls = [c for c in engine.toolbox.calls if c.kind is ToolKind.CODE]
        assert code_calls
        assert all(c.ok for c in code_calls), [c.error for c in code_calls]
        questions = [store.questions.require(i) for i in done.question_ids]
        figures = [f for q in questions for f in q.figures]
        mw = [f for f in figures if f.label.endswith("(model-written calculation)")]
        assert mw, figures
        assert mw[0].value == "3"
        assert engine.toolbox.calc_results[mw[0].calc_ref].origin is CodeOrigin.MODEL_WRITTEN


def test_review_uses_model_written_code_with_a_fake_sandbox() -> None:
    _check_review(FakeSandbox())


@pytest.mark.skipif(
    not any(available(i) for i in (Isolation.SANDBOX_EXEC, Isolation.LINUX_NAMESPACES)),
    reason="no OS sandbox on this machine",
)
def test_review_uses_model_written_code_in_the_real_sandbox() -> None:
    from questionme.sandbox.runner import SubprocessSandbox

    _check_review(SubprocessSandbox(plugins=False))
