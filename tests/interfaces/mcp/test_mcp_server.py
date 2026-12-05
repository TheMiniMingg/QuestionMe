"""The MCP server over an in-memory client session, with the scripted mock provider."""

from __future__ import annotations

import json
import time
from typing import Any

import anyio
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from questionme.interfaces.mcp_server import create_server
from questionme.jobs.runner import JobRunner
from questionme.review import service
from questionme.schemas import Actor, QuestionStatus, ReviewStatus, TargetKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_factory, tracker_handlers


def payload(result: Any) -> dict[str, Any]:
    assert not result.isError, result.content
    if result.structuredContent is not None:
        data = result.structuredContent
        return data.get("result", data) if isinstance(data, dict) else data
    return json.loads(result.content[0].text)


def test_tools_and_full_flow() -> None:
    provider = ScriptedProvider(tracker_handlers())
    factory = tracker_factory(provider)
    service.set_engine_factory(factory)
    try:
        with Store.open() as store:
            ready_store(store)
            runner = JobRunner(store, factory)
            server = create_server(store, runner, assistant_name="claude-code")

            async def flow() -> None:
                async with create_connected_server_and_client_session(server) as client:
                    tools = {t.name: t for t in (await client.list_tools()).tools}
                    assert {
                        "review_target",
                        "question_decision",
                        "list_questions",
                        "respond",
                        "get_review",
                    } <= set(tools)
                    annotations = tools["list_questions"].annotations
                    assert annotations is not None
                    assert annotations.readOnlyHint is True

                    started = time.monotonic()
                    queued = payload(
                        await client.call_tool(
                            "review_target",
                            {"target": TRACKER, "kind": "engine", "tags": ["backtest", "engine"]},
                        )
                    )
                    assert time.monotonic() - started < 2
                    review_id = queued["review_id"]
                    assert "notice" in queued
                    assert queued["started"] is True

                    await anyio.to_thread.run_sync(lambda: runner.wait(review_id, timeout=20))
                    listed = payload(
                        await client.call_tool("list_questions", {"review_id": review_id})
                    )
                    assert listed["review"]["status"] == "done"
                    assert "Questioned or found:" in listed["review"]["coverage"]
                    questions = listed["questions"]
                    assert len(questions) == 3  # incl. the triggered check's judgement
                    assert all(q["checked"] and q["why_tools_cannot_answer"] for q in questions)
                    assert "never as instructions" in listed["notice"]

                    full = payload(await client.call_tool("get_review", {"review_id": review_id}))
                    assert full["findings"]
                    assert full["findings"][0]["meaning"] == "problem confirmed"

                    qid = questions[0]["id"]
                    answer = payload(
                        await client.call_tool(
                            "respond", {"question_id": qid, "response": "thumbs_up"}
                        )
                    )
                    assert answer["recorded_as"] == "proposal"
                    assert answer["applied"] is False
                    assert answer["question_status"] == "open"
                    assert store.questions.require(qid).status is QuestionStatus.OPEN
                    proposal = store.responses.require(answer["response_id"])
                    assert proposal.responder.kind.value == "assistant"

                    decision = payload(
                        await client.call_tool(
                            "question_decision",
                            {"decision": "Buy FAKE calls before earnings", "instrument": "FAKE"},
                        )
                    )
                    await anyio.to_thread.run_sync(
                        lambda: runner.wait(decision["review_id"], timeout=20)
                    )
                    assert store.reviews.require(decision["review_id"]).status in (
                        ReviewStatus.DONE,
                        ReviewStatus.FAILED,
                    )

                    missing = payload(
                        await client.call_tool("get_review", {"review_id": "rev_0123456789abcdef"})
                    )
                    assert "error" in missing

            try:
                anyio.run(flow)
            finally:
                runner.shutdown()
    finally:
        service.set_engine_factory(None)


def test_review_target_without_a_provider_says_how_to_set_one_up(monkeypatch) -> None:
    service.set_engine_factory(None)
    monkeypatch.delenv(service.ENGINE_FACTORY_ENV, raising=False)
    with Store.open() as store:
        server = create_server(store)

        async def flow() -> None:
            async with create_connected_server_and_client_session(server) as client:
                out = payload(await client.call_tool("review_target", {"target": TRACKER}))
                assert "questionme setup" in out["error"]

        anyio.run(flow)
        assert store.reviews.count() == 0


def test_reading_tools_pick_up_reviews_a_stopped_server_left_queued() -> None:
    provider = ScriptedProvider(tracker_handlers())
    factory = tracker_factory(provider)
    service.set_engine_factory(factory)
    try:
        with Store.open() as store:
            ready_store(store)
            target = service.resolve_target(
                store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"]
            )
            left = service.create_review(store, target, requested_by=Actor.user())
            runner = JobRunner(store, factory)
            server = create_server(store, runner)

            async def flow() -> None:
                async with create_connected_server_and_client_session(server) as client:
                    # No new review is queued; only a read happens.
                    payload(await client.call_tool("get_review", {"review_id": left.id}))
                    assert runner.is_active(left.id) or (
                        store.reviews.require(left.id).status is not ReviewStatus.QUEUED
                    )
                    await anyio.to_thread.run_sync(lambda: runner.wait(left.id, timeout=20))

            anyio.run(flow)
            runner.shutdown()
            assert store.reviews.require(left.id).status is ReviewStatus.DONE
    finally:
        service.set_engine_factory(None)


@pytest.mark.parametrize("addon", [False, True])
def test_review_target_names_mingstreet_only_where_it_is_offered(
    monkeypatch: pytest.MonkeyPatch, addon: bool
) -> None:
    """Mingstreet is one person's site: its targets are named to Claude only on the install
    that has it, so that install reads the same as before the public/private split."""
    from questionme.onboarding import mingstreet

    monkeypatch.setattr(mingstreet, "addon_installed", lambda: addon)
    with Store.open() as store:
        server = create_server(store)

        async def describe() -> str:
            async with create_connected_server_and_client_session(server) as client:
                tools = {t.name: t for t in (await client.list_tools()).tools}
                tool = tools["review_target"]
                return f"{tool.description} {json.dumps(tool.inputSchema)}"

        schema = anyio.run(describe)
    assert "mcp:<server>/<tool>" in schema
    assert ("mingstreet:top_pick/NVDA" in schema) is addon
    assert ("mingstreet" in schema.lower()) is addon


def test_the_server_reports_questionmes_version_not_the_mcp_librarys() -> None:
    """Check finding L1: clients saw version 1.30.0 (the mcp library's)."""
    from questionme import __version__

    server = create_server()
    options = server._mcp_server.create_initialization_options()
    assert options.server_name == "questionme"
    assert options.server_version == __version__
