"""Roadmap v3: "From step 2 on, QuestionMe's own snapshots make replays exact" (roadmap
coverage audit, G9). Snapshots used to keep only fingerprints of what was read, so a past
review could not be run again on what it saw. Every review now keeps a copy of each read,
and ``questionme replay`` serves those copies, and only those, to a new run.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from questionme.connectors.snapshots import BLOB_DIRNAME, BlobStore
from questionme.data.delete import apply, plan_target
from questionme.interfaces.cli.app import build_app
from questionme.replay.saved import (
    ReplayUnavailableError,
    check_replayable,
    replay_review,
    saved_reads,
)
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.transparency import log_dir_for
from questionme.schemas import Actor, Review, ReviewStatus, SnapshotItem, TargetKind
from questionme.store import Store
from review_fakes import (
    TRACKER,
    FakeConnector,
    ScriptedProvider,
    ready_store,
    tracker_config,
    tracker_handlers,
    tracker_items,
)

runner = CliRunner()
app = build_app()

EXTRA = "mcp:fakestreet/notes/extra.json"
"""Read only by the investigation (outside the target, so the framing never lists it)."""


def _connector(readme: str | None = None) -> FakeConnector:
    items: dict[str, Any] = tracker_items()
    if readme is not None:
        items[f"{TRACKER}/README.md"] = readme
    items[EXTRA] = {"note": "FAKE fills are marked at the model close"}
    return FakeConnector(prefix="mcp:fakestreet", items=items, connector_name="mcp:fakestreet")


def _investigate_extra(r: Any) -> dict[str, Any]:
    return {"calls": [{"tool": "fetch", "locator": EXTRA, "why": "read the fill notes"}]}


def _run(store: Store, connector: FakeConnector, **handlers: Any) -> Review:
    provider = ScriptedProvider({**tracker_handlers(), **handlers})
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(store, review, tracker_config(provider, connectors=[connector]))
    return asyncio.run(ReviewLoop(store, engine).run(review.id))


def _log(store: Store, review_id: str) -> dict[str, Any]:
    return json.loads((log_dir_for(store) / f"{review_id}.json").read_text("utf-8"))


def test_a_review_keeps_a_copy_of_each_read_and_logs_its_hash() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector(), investigate=_investigate_extra)
        assert review.status is ReviewStatus.DONE, review.error
        calls = _log(store, review.id)["tool_calls"]
        blobs = BlobStore(store.path.parent / BLOB_DIRNAME)
    fetches = [c for c in calls if c["kind"] == "fetch" and c["ok"]]
    assert {c["locator"] for c in fetches} >= {f"{TRACKER}/README.md", EXTRA}
    for call in fetches:
        assert call["content_hash"].startswith("sha256:")
        copy = blobs.get(SnapshotItem(locator=call["locator"], content_hash=call["content_hash"]))
        assert copy is not None, call["locator"]
    listings = [c for c in calls if c["kind"] == "list" and c["ok"]]
    assert listings
    assert listings[0]["listed"], "a listing is kept so a replay lists the same"


def test_secrets_are_removed_before_a_copy_is_kept() -> None:
    secret = "sk-ant-api03-" + "A" * 80
    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector(readme=f"FAKE tracker. key={secret}"))
        assert review.status is ReviewStatus.DONE, review.error
        folder = store.path.parent / BLOB_DIRNAME
    kept = "".join(p.read_text("utf-8") for p in folder.rglob("*") if p.is_file())
    assert kept, "copies were kept"
    assert secret not in kept


def test_a_replay_serves_exactly_what_the_review_read() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector(readme="FAKE tracker, version one."))
        assert review.status is ReviewStatus.DONE, review.error
        # The source changes afterwards; the replay must still see version one.
        provider = ScriptedProvider(tracker_handlers())
        config = tracker_config(provider, connectors=[_connector(readme="FAKE, version two.")])
        result = asyncio.run(replay_review(store, review.id, config))
        stored_reviews = {r.id for r in store.reviews.find()}
        questions_before = set(review.question_ids)
        all_questions = {q.id for q in store.questions.find()}
        replays = store.path.parent / "replays"
    assert result.status == "done", result.error
    assert result.served >= 1
    assert result.refused == []
    assert result.questions, "the replay asked questions"
    assert {q.id for q in result.original_questions} == questions_before
    frames = provider.prompts("frame")
    assert frames
    assert "version one" in frames[0]
    assert "version two" not in frames[0]
    # Its records stay in its own store, which is removed afterwards.
    assert result.replay_review_id not in stored_reviews
    assert all_questions == questions_before
    assert not any(replays.iterdir())


def test_a_replay_refuses_what_the_original_did_not_read() -> None:
    other = "mcp:fakestreet/notes/newer.json"

    def investigate_newer(r: Any) -> dict[str, Any]:
        return {"calls": [{"tool": "fetch", "locator": other, "why": "read something new"}]}

    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector())
        provider = ScriptedProvider({**tracker_handlers(), "investigate": investigate_newer})
        connector = _connector()
        connector.items[other] = {"note": "written after the review"}
        result = asyncio.run(
            replay_review(store, review.id, tracker_config(provider, connectors=[connector]))
        )
    assert other in result.refused
    assert connector.fetched == [], "a replay never reads a live source"


def test_reviews_that_cannot_be_replayed_say_why() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector())
        path = log_dir_for(store) / f"{review.id}.json"
        data = json.loads(path.read_text("utf-8"))
        for call in data["tool_calls"]:
            call.pop("content_hash", None)
        path.write_text(json.dumps(data), "utf-8")
        with pytest.raises(ReplayUnavailableError, match="before QuestionMe kept copies"):
            saved_reads(store, review.id)
        path.unlink()
        with pytest.raises(ReplayUnavailableError, match="no log"):
            check_replayable(store, review.id)
        target = store.targets.require(review.target_id)
        queued = create_review(store, target, requested_by=Actor.user())
        with pytest.raises(ReplayUnavailableError, match="not finished"):
            check_replayable(store, queued.id)
        with pytest.raises(ReplayUnavailableError, match="No review"):
            check_replayable(store, "rev_missing")


def test_a_replay_says_when_the_copies_are_gone() -> None:
    import shutil

    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector())
        shutil.rmtree(store.path.parent / BLOB_DIRNAME)
        with pytest.raises(ReplayUnavailableError, match="are gone"):
            check_replayable(store, review.id)


def test_deleting_a_target_removes_the_copies_its_reviews_read() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector(), investigate=_investigate_extra)
        extra = next(
            c
            for c in _log(store, review.id)["tool_calls"]
            if c["kind"] == "fetch" and c["locator"] == EXTRA
        )
        blobs = BlobStore(store.path.parent / BLOB_DIRNAME)
        path = blobs.path_for(extra["content_hash"], EXTRA)
        assert path.is_file()
        plan = plan_target(store, review.target_id)
        assert path in plan.files, "a copy only the investigation read goes too"
        apply(store, plan)
    assert not path.exists()


def test_replay_in_the_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    from questionme.interfaces.cli.commands import replay as replay_cmd

    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector())
    provider = ScriptedProvider(tracker_handlers())
    monkeypatch.setattr(
        replay_cmd, "_engine_config", lambda store: tracker_config(provider, connectors=[])
    )
    result = runner.invoke(app, ["replay", review.id, "--yes"])
    assert result.exit_code == 0, result.output
    assert f"Replay of review {review.id}: done" in result.output
    assert "Questions now (" in result.output
    assert "Questions then (" in result.output
    data = json.loads(runner.invoke(app, ["replay", review.id, "--json"]).output)
    assert data["review_id"] == review.id
    assert data["status"] == "done"
    missing = runner.invoke(app, ["replay", "rev_missing", "--yes"])
    assert missing.exit_code == 1
    assert "No review rev_missing" in missing.output


def test_the_keep_option_leaves_the_replay_store_to_look_at(tmp_path: Path) -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store, _connector())
        provider = ScriptedProvider(tracker_handlers())
        result = asyncio.run(
            replay_review(
                store,
                review.id,
                tracker_config(provider, connectors=[]),
                work_dir=tmp_path / "replays",
                keep_store=True,
            )
        )
    assert result.store_dir is not None
    with Store.open(Path(result.store_dir)) as kept:
        assert kept.reviews.get(result.replay_review_id) is not None
