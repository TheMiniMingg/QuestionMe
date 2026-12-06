"""Watched targets: change-triggered quick reviews and the weekly deep review."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from questionme.connectors.files import FilesConnector
from questionme.connectors.snapshots import build_snapshot
from questionme.interfaces.cli.app import build_app
from questionme.review import service
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.runner import tick
from questionme.schedule.settings import ScheduleSettings
from questionme.schedule.watch import (
    CHANGE_TRIGGERS,
    WEEKLY_DEEP_REVIEW,
    WatchSettings,
    unwatch,
    watch,
    watch_settings,
    watched,
)
from questionme.schemas import (
    DeliveryKind,
    ReviewDepth,
    ReviewStatus,
    StopReason,
    Target,
    TargetKind,
    utcnow,
)
from questionme.store import Store

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)
SAT = datetime(2026, 12, 5, tzinfo=MARKET_TZ)


@pytest.fixture(autouse=True)
def engine_factory():
    # Queueing needs an engine to exist; nothing here runs the reviews.
    service.set_engine_factory(lambda store, review, cancel=None: None)  # type: ignore[arg-type]
    yield
    service.set_engine_factory(None)


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    d = tmp_path / "strategy"
    d.mkdir()
    (d / "rules.md").write_text("Buy the 20-day high.\n")
    (d / "params.json").write_text('{"lookback": 20}\n')
    return d


def snapshot(store: Store, target: Target, folder: Path) -> None:
    files = FilesConnector([str(folder)])

    async def read() -> list:
        refs = await files.list_items(f"file:{folder}")
        return [await files.fetch(r.locator) for r in refs]

    store.snapshots.add(build_snapshot(target, asyncio.run(read())))


def run(store: Store, folder: Path, now: datetime, job=CHANGE_TRIGGERS):
    files = FilesConnector([str(folder)])
    return tick(
        store,
        now=now,
        settings=ScheduleSettings(),
        jobs=[job],
        fetcher=files.fetch,
        notifier=NullNotifier(),
        launcher=lambda review_id: None,
    )


def reviewed(store: Store, folder: Path) -> Target:
    target = service.resolve_target(store, str(folder), kind=TargetKind.ENGINE)
    snapshot(store, target, folder)
    return target


def finish(store: Store, review_id: str) -> None:
    r = store.reviews.require(review_id)
    done = r.model_dump() | {
        "status": ReviewStatus.DONE,
        "stop_reason": StopReason.NO_MATERIAL_CHANGE,
        "finished_at": utcnow(),
    }
    store.reviews.update(type(r).model_validate(done))


def test_a_settled_change_queues_one_quick_review(folder: Path) -> None:
    with Store.open() as store:
        target = reviewed(store, folder)
        watch(store, target)

        run(store, folder, THU.replace(hour=10, minute=1))
        assert store.reviews.find() == []

        (folder / "params.json").write_text('{"lookback": 60}\n')
        run(store, folder, THU.replace(hour=10, minute=16))
        assert store.reviews.find() == []  # waits one check for the change to settle

        run(store, folder, THU.replace(hour=10, minute=31))
        (review,) = store.reviews.find()
        assert review.depth is ReviewDepth.QUICK
        assert review.status is ReviewStatus.QUEUED
        assert "params.json" in (review.angle or "")
        assert "rules.md" not in (review.angle or "")
        (dlv,) = store.deliveries.find(kind=DeliveryKind.NOTIFICATION.value)
        assert dlv.review_ids == [review.id]

        # While it is queued, and after it is done, the same change is not reviewed again.
        run(store, folder, THU.replace(hour=10, minute=46))
        finish(store, review.id)
        run(store, folder, THU.replace(hour=11, minute=1))
        run(store, folder, THU.replace(hour=11, minute=16))
        assert len(store.reviews.find()) == 1


def test_changes_are_rate_limited_per_target(folder: Path) -> None:
    with Store.open() as store:
        target = reviewed(store, folder)
        watch(store, target, WatchSettings(min_hours=2))
        (folder / "rules.md").write_text("Buy the 50-day high.\n")
        run(store, folder, THU.replace(hour=10, minute=1))
        run(store, folder, THU.replace(hour=10, minute=16))
        (first,) = store.reviews.find()
        finish(store, first.id)

        (folder / "rules.md").write_text("Buy the 100-day high.\n")
        run(store, folder, THU.replace(hour=10, minute=31))
        run(store, folder, THU.replace(hour=10, minute=46))
        assert len(store.reviews.find()) == 1  # within 2 hours of the last one
        run(store, folder, THU.replace(hour=12, minute=31))
        assert len(store.reviews.find()) == 2


def test_unreadable_items_are_not_changes(folder: Path) -> None:
    with Store.open() as store:
        target = reviewed(store, folder)
        watch(store, target)
        (folder / "params.json").unlink()
        for minute in (1, 16, 31, 46):
            run(store, folder, THU.replace(hour=10, minute=minute))
        assert store.reviews.find() == []


def test_unreviewed_and_unwatched_targets_are_left_alone(folder: Path, tmp_path: Path) -> None:
    with Store.open() as store:
        fresh = service.resolve_target(store, str(folder), kind=TargetKind.ENGINE)
        watch(store, fresh)  # never reviewed: nothing to compare with
        other = tmp_path / "other"
        other.mkdir()
        (other / "a.md").write_text("x")
        quiet = reviewed(store, other)  # reviewed but not watched
        (other / "a.md").write_text("y")
        for minute in (1, 16, 31):
            run(store, folder, THU.replace(hour=10, minute=minute))
        assert store.reviews.find() == []
        assert watch_settings(quiet) is None


def test_weekly_deep_review_sends_one_report(folder: Path, tmp_path: Path) -> None:
    with Store.open() as store:
        a = reviewed(store, folder)
        watch(store, a)
        other = tmp_path / "other"
        other.mkdir()
        (other / "a.md").write_text("x")
        b = reviewed(store, other)
        watch(store, b, WatchSettings(weekly=False))

        run(store, folder, SAT.replace(hour=9, minute=5), job=WEEKLY_DEEP_REVIEW)
        (review,) = store.reviews.find()
        assert review.target_id == a.id
        assert review.depth is ReviewDepth.DEEP
        (report,) = store.deliveries.find(kind=DeliveryKind.REPORT.value)
        assert report.review_ids == [review.id]

        # A deep review in the last six days covers next week's slot if it is still recent.
        # (Dated to the run, not the wall clock, so the test holds whatever day it runs.)
        finish(store, review.id)
        started = SAT.replace(hour=9, minute=5)
        r = store.reviews.require(review.id)
        store.reviews.update(type(r).model_validate(r.model_dump() | {"created_at": started}))
        run(store, folder, SAT.replace(day=8, hour=9, minute=5), job=WEEKLY_DEEP_REVIEW)
        assert len(store.reviews.find()) == 1
        run(store, folder, SAT.replace(day=12, hour=9, minute=5), job=WEEKLY_DEEP_REVIEW)
        assert len(store.reviews.find()) == 2


def test_watch_settings_round_trip_and_unwatch(folder: Path) -> None:
    with Store.open() as store:
        target = service.resolve_target(store, str(folder), kind=TargetKind.ENGINE)
        watch(store, target, WatchSettings(changes=False))
        (row,) = watched(store)
        assert row[0].id == target.id
        assert row[1].changes is False
        assert row[1].since is not None
        unwatch(store, store.targets.require(target.id))
        assert watched(store) == []
        assert store.targets.require(target.id).attributes.get("watch") is None


def test_watch_cli(folder: Path) -> None:
    runner = CliRunner()
    app = build_app(plugins=False)
    out = runner.invoke(app, ["watch"])
    assert out.exit_code == 0
    assert "Nothing is watched" in out.output
    out = runner.invoke(app, ["watch", str(folder), "--kind", "engine", "--no-weekly"])
    assert out.exit_code == 0, out.output
    assert "review it once to start" in out.output
    listed = runner.invoke(app, ["watch"])
    assert "on change" in listed.output
    assert "weekly" not in listed.output.split(")")[0].split("(")[-1]
    assert runner.invoke(app, ["watch", str(folder), "--no-changes", "--no-weekly"]).exit_code
    out = runner.invoke(app, ["unwatch", str(folder), "--kind", "engine"])
    assert "Stopped watching" in out.output
    missing = runner.invoke(app, ["unwatch", "/no/such/place"])
    assert missing.exit_code == 2
    with Store.open() as store:
        assert watched(store) == []
        assert all(t.locator != "file:/no/such/place" for t in store.targets.find())
