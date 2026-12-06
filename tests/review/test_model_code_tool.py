"""Model-written calculations in a review (roadmap step 6): offered only with an
OS-isolated sandbox, labelled "computed ad hoc" on evidence, figures and the tool log."""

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
    assert ev.summary.startswith("Computed ad hoc: code this review wrote, model.code_")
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


class WorkerSandbox(FakeSandbox):
    """Reports a failure the way the sandbox worker does (``KeyError (line 3): 'moves'``)."""

    def run(self, request: CalcRequest) -> CalcResult:
        self.requests.append(request)
        try:
            outputs = model_code.execute(request.code or "", dict(request.inputs))
        except Exception as exc:
            msg = str(exc) if isinstance(exc, RuntimeError) else f"{type(exc).__name__}: {exc}"
            return CalcResult(
                function=request.function,
                origin=self.origin,
                inputs=request.inputs,
                ok=False,
                error=msg,
                sandboxed=True,
            )
        return CalcResult(
            function=request.function,
            origin=self.origin,
            inputs=request.inputs,
            outputs=outputs,
            ok=True,
            sandboxed=True,
        )


EXPOSURE = {
    "symbol": "AMD",
    "move_pct": [1.2, -0.4],
    "positions": [{"strike": 150, "delta": 0.31}, {"strike": 160, "delta": 0.22}],
}
GUESSES_A_KEY = """
def compute(inputs):
    moves = inputs["exposure"]["moves"]
    return {"biggest_move": max(moves)}
"""


def test_code_that_guesses_a_key_is_told_the_real_ones() -> None:
    # A review of an AMD position failed on KeyError 'moves': the code guessed a field
    # name. The error now says the key is not there, the names closest to it, and the
    # outline of what compute was given, so the next plan uses the real names.
    box = ToolBox(sandbox=WorkerSandbox(), model_code=True)
    out = run(box.calc_code(GUESSES_A_KEY, {"exposure": EXPOSURE}))
    assert not out.ok
    error = out.call.error or ""
    assert error.startswith("KeyError (line 3): 'moves'"), error
    assert "No key 'moves' is anywhere in the inputs; the closest: 'move_pct'." in error
    assert "The inputs compute was given: inputs{exposure{symbol,move_pct[2],positions[2]" in error
    assert "{strike,delta}" in error
    assert "AMD" not in error
    assert "0.31" not in error
    # The evidence the next plan sees for this hypothesis carries it.
    ev = box.evidence_for(
        out, target_id="tgt_" + "0" * 16, purpose="largest move", snapshot_id=None
    )
    assert "'move_pct'" in ev.summary
    assert "inputs{exposure{" in ev.summary


def test_data_passed_by_reference_is_outlined_as_the_code_got_it() -> None:
    from datetime import UTC, datetime

    from questionme.connectors.base import FetchedItem
    from questionme.schemas import SourceKind, SourceRef

    box = ToolBox(sandbox=WorkerSandbox(), model_code=True)
    box.fetched["tool:0001"] = FetchedItem(
        source=SourceRef(
            kind=SourceKind.MCP_TOOL,
            locator="mingstreet/get_book_exposure?symbol=AMD",
            as_of=datetime.now(UTC),
        ),
        data={"exposure": EXPOSURE},
    )
    ref = {"from": "tool:0001", "path": "data.exposure"}
    out = run(box.calc_code(GUESSES_A_KEY, {"exposure": ref}))
    error = out.call.error or ""
    # What compute received (the values at the path), not the reference itself.
    assert "inputs{exposure{symbol,move_pct[2],positions[2]" in error, error
    assert "from" not in error.split("given:")[1]


def test_a_missing_list_item_shows_the_lengths() -> None:
    code = "def compute(inputs):\n    return {'x': inputs['closes'][5]}\n"
    box = ToolBox(sandbox=WorkerSandbox(), model_code=True)
    out = run(box.calc_code(code, {"closes": [1.0, 2.0]}))
    error = out.call.error or ""
    assert error.startswith("IndexError (line 2): list index out of range"), error
    assert "No key" not in error
    assert error.endswith("The inputs compute was given: inputs{closes[2]}")


def test_other_failures_are_left_as_they_are() -> None:
    code = "def compute(inputs):\n    return {'x': inputs['a'] / 0}\n"
    box = ToolBox(sandbox=WorkerSandbox(), model_code=True)
    out = run(box.calc_code(code, {"a": 1}))
    assert out.call.error == "ZeroDivisionError (line 2): division by zero"


def test_the_code_tool_says_references_keep_the_outline_names() -> None:
    box = ToolBox(sandbox=FakeSandbox(), model_code=True)
    (spec,) = [s for s in box.catalog() if s.kind is ToolKind.CODE]
    assert "with the key names the read's outline shows" in spec.description
    assert "the error lists the inputs' real keys" in spec.description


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
        mw = [f for f in figures if f.label.endswith(" (computed ad hoc)")]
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
