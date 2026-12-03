"""Mingstreet targets (``mingstreet:<kind>/<key>``) are expanded into MCP reads by the framer."""

from __future__ import annotations

import asyncio

from questionme.connectors.mingstreet import read_plan
from questionme.review.llm import ModelClient
from questionme.review.service import create_review, resolve_target
from questionme.review.steps import ModelFramer
from questionme.review.tools import ToolBox
from questionme.schemas import Actor
from questionme.store import Store
from review_fakes import FakeConnector, ScriptedProvider

TARGET = "mingstreet:top_pick/FAKE"


def frame(store: Store, connectors: list[FakeConnector]):
    target = resolve_target(store, TARGET)
    review = create_review(store, target, requested_by=Actor.user())
    framer = ModelFramer(
        ModelClient(ScriptedProvider(), "mock-1"), ToolBox(connectors), store=store
    )
    return asyncio.run(framer.frame(review, target))


def test_mingstreet_target_is_read_through_its_mcp_plan() -> None:
    plan = read_plan(TARGET)
    fake = FakeConnector(
        prefix="mcp:mingstreet/",
        items={loc: {"results": {"symbol": "FAKE", "n": i}} for i, loc in enumerate(plan)},
        connector_name="mingstreet",
    )
    with Store.open() as store:
        ctx = frame(store, [fake])
        assert ctx.snapshot is not None
        assert [i.locator for i in ctx.snapshot.items] == plan
        assert fake.fetched == plan


def test_mingstreet_target_without_a_connector_frames_with_nothing_read() -> None:
    with Store.open() as store:
        ctx = frame(store, [])
        assert ctx.snapshot is None or ctx.snapshot.items == []
