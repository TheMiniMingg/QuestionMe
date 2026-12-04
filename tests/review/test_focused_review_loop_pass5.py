"""Regressions from pass 5 of the focused audit of the review loop and question pipeline.

Every model step was given odd but schema-valid answers. Two kinds still failed a whole
review: a long answer (``clean`` cut text to a field's length and then added its cut mark,
so the record refused it), and empty or "null" inputs text on a call that needs none.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable, Mapping
from typing import Any

import pytest

from questionme.models.base import ModelRequest
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.steps import CallOut
from questionme.review.untrusted import CUT_MARK, clean
from questionme.schemas import Actor, Review, ReviewStatus, TargetKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, prompt_of, ready_store, tracker_config
from review_fakes import tracker_handlers as handlers

ME = Actor.user()
LONG = "FAKE long answer " * 1200  # about 20,000 characters
EVIDENCE_ID = re.compile(r"evd_[0-9a-f]{20,64}")

Change = Callable[[dict[str, Any], ModelRequest], dict[str, Any]]


def review_with(step: str, change: Change) -> tuple[Store, Review, ReviewLoop]:
    base = handlers()

    def handler(r: ModelRequest) -> Mapping[str, Any]:
        return change(dict(base[step](r)), r)

    store = Store.open()
    ready_store(store)
    provider = ScriptedProvider({**base, step: handler})
    t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, t, requested_by=ME)
    loop = ReviewLoop(store, build_engine(store, review, tracker_config(provider)))
    return store, asyncio.run(loop.run(review.id)), loop


# -- a cut text fits the field it was cut for ------------------------------------------------


@pytest.mark.parametrize("limit", [1, 5, 9, 10, 300, 1000, 4000])
def test_clean_never_returns_more_than_its_limit(limit: int) -> None:
    out = clean("x" * (limit + 50), limit)
    assert len(out) <= limit
    if limit > len(CUT_MARK):
        assert out.endswith(CUT_MARK)
    assert clean("short", 1000) == "short"


def test_a_long_framing_summary_does_not_fail_the_review() -> None:
    store, done, _ = review_with("frame", lambda o, r: {**o, "summary": LONG})
    with store:
        assert done.status is ReviewStatus.DONE, done.error
        snapshot = store.snapshots.require(done.snapshot_id or "")
        assert (snapshot.summary or "").endswith(CUT_MARK)


def test_a_long_hypothesis_is_kept_cut_not_fatal() -> None:
    def longer(o: dict[str, Any], r: ModelRequest) -> dict[str, Any]:
        extra = {"kind": "failure_mode", "statement": LONG, "stake": LONG, "severity": "high"}
        return {"hypotheses": [extra, *o["hypotheses"]]}

    store, done, _ = review_with("hypothesize", longer)
    with store:
        assert done.status is ReviewStatus.DONE, done.error
        statements = [h.statement for h in store.hypotheses.find(review_id=done.id)]
        assert any(s.startswith("FAKE long answer") and len(s) <= 2000 for s in statements)


def test_a_long_evaluation_note_and_finding_do_not_fail_the_review() -> None:
    def verdict(o: dict[str, Any], r: ModelRequest) -> dict[str, Any]:
        cited = EVIDENCE_ID.findall(prompt_of(r))
        return {"status": "refuted", "note": LONG, "evidence_ids": cited, "finding_summary": LONG}

    store, done, _ = review_with("evaluate", verdict)
    with store:
        assert done.status is ReviewStatus.DONE, done.error


def test_a_long_question_is_kept_cut_not_lost() -> None:
    def long_ask(o: dict[str, Any], r: ModelRequest) -> dict[str, Any]:
        return {
            "questions": [
                {**q, "text": f"FAKE {'ABCDEFGH'[i]} " + LONG, "why_it_matters": LONG}
                for i, q in enumerate(o["questions"])
            ]
        }

    store, done, loop = review_with("ask", long_ask)
    with store:
        assert done.status is ReviewStatus.DONE, done.error
        assert loop.report is not None
        assert loop.report.unwritten == {}
        written = store.questions.find(review_id=done.id)
        assert written, [e.reason for e in loop.report.screening]
        assert all(len(q.text) <= 1000 for q in written)


# -- a call that needs no inputs may say so with empty text ---------------------------------


@pytest.mark.parametrize("text", ["", "  ", "null"])
def test_empty_inputs_text_is_no_inputs(text: str) -> None:
    call = CallOut.model_validate({"tool": "fetch", "locator": "file:x", "inputs": text})
    assert call.inputs is None


def test_a_plan_with_empty_inputs_on_a_fetch_still_investigates() -> None:
    def plan(o: dict[str, Any], r: ModelRequest) -> dict[str, Any]:
        calls = [
            {**c, "inputs": ""} if c.get("tool") in ("fetch", "list") else c for c in o["calls"]
        ]
        return {**o, "calls": calls}

    store, done, loop = review_with("investigate", plan)
    with store:
        assert done.status is ReviewStatus.DONE, done.error
        assert done.error is None
        assert loop.report is not None
        assert loop.report.step_failures == []
