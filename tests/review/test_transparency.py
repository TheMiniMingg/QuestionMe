"""Roadmap v3 operator controls, Transparency: "every tool call, source and reason for a
question, viewable" (roadmap coverage audit, round 1). Each run wrote its log to the data
folder, but nothing showed it; ``questionme reviews <id> --log``, ``get_review`` with
``include_log`` and the review page now do.
"""

from __future__ import annotations

import asyncio
import json

from typer.testing import CliRunner

from questionme.interfaces.cli.app import build_app
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.transparency import log_lines, review_log
from questionme.schemas import Actor, Review, ReviewStatus, TargetKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

runner = CliRunner()
app = build_app()


def _run(store: Store) -> Review:
    provider = ScriptedProvider(tracker_handlers())
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(store, review, tracker_config(provider))
    return asyncio.run(ReviewLoop(store, engine).run(review.id))


def test_the_log_lists_tool_calls_sources_and_why_each_question_was_kept() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store)
        assert review.status is ReviewStatus.DONE, review.error
        log = review_log(store, review.id)
    assert log["log_found"] is True
    assert log["tool_calls"], "the tracker review reads its target"
    assert all({"kind", "what", "ok"} <= set(c) for c in log["tool_calls"])
    assert log["sources"]
    assert log["gate"]["state"]
    text = "\n".join(log_lines(log))
    assert "Tool calls:" in text
    assert "Understanding gate" in text
    assert "Model calls:" in text


def test_a_review_that_never_ran_says_there_is_no_log() -> None:
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        log = review_log(store, review.id)
    assert log["log_found"] is False
    assert log["model_calls"] == []
    assert "No run log for this review" in "\n".join(log_lines(log))


def test_reviews_log_in_the_cli_text_and_json() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store)
    result = runner.invoke(app, ["reviews", review.id, "--log"])
    assert result.exit_code == 0, result.output
    assert f"What review {review.id} did:" in result.output
    assert "Tool calls:" in result.output
    data = json.loads(runner.invoke(app, ["reviews", review.id, "--log", "--json"]).output)
    assert data["review_id"] == review.id
    assert data["log_found"] is True
    plain = runner.invoke(app, ["reviews", review.id]).output
    assert f"`questionme reviews {review.id} --log`" in plain


def test_get_review_in_claude_includes_the_log_when_asked() -> None:
    import anyio
    from mcp.shared.memory import create_connected_server_and_client_session

    from questionme.interfaces.mcp_server import create_server

    with Store.open() as store:
        ready_store(store)
        review = _run(store)
        server = create_server(store)

        async def go(**args: object) -> dict:
            async with create_connected_server_and_client_session(server) as client:  # type: ignore[arg-type]
                result = await client.call_tool("get_review", {"review_id": review.id, **args})
            return json.loads(result.content[0].text)  # type: ignore[attr-defined]

        plain = anyio.run(go)
        logged = anyio.run(lambda: go(include_log=True))
    assert "log" not in plain
    assert logged["log"]["log_found"] is True
    assert logged["log"]["tool_calls"]


def test_the_review_page_folds_the_log_away() -> None:
    from questionme.interfaces.web import make_server

    with Store.open() as store:
        ready_store(store)
        review = _run(store)
    srv, web, _ = make_server("127.0.0.1", 0)
    try:
        page = web.review(review.id)
    finally:
        srv.server_close()
    assert page is not None
    assert '<details class="log">' in page
    assert "Tool calls:" in page
