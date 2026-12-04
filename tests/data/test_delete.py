"""Roadmap v3 operator controls, Data: "location, retention, export, delete" (roadmap coverage
audit, round 1). Location, export and backup existed and data was "kept until deleted", but
nothing deleted it. ``questionme delete --target`` and ``--everything`` now do, and keep what
QuestionMe needs to go on working.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from typer.testing import CliRunner

from broker_fakes import FIXTURES
from questionme.brokers.importers import import_file
from questionme.brokers.store import TradeStore, trades_dir
from questionme.connectors.snapshots import BLOB_DIRNAME, BlobStore
from questionme.data.delete import apply, find_target, plan_everything, plan_target
from questionme.interfaces.cli.app import build_app
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.transparency import log_dir_for
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import state_get, state_set
from questionme.schemas import Actor, Review, ReviewStatus, TargetKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

import factories as f

runner = CliRunner()
app = build_app()


def _run(store: Store) -> Review:
    provider = ScriptedProvider(tracker_handlers())
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(store, review, tracker_config(provider))
    done = asyncio.run(ReviewLoop(store, engine).run(review.id))
    assert done.status is ReviewStatus.DONE, done.error
    return done


def _blobs(base: Path) -> list[Path]:
    return [p for p in (base / BLOB_DIRNAME).rglob("*") if p.is_file()]


def _other_target(store: Store) -> tuple[str, str]:
    """A second target with one question of its own: (target id, question id)."""
    other = f.target("/tmp/fake-other-engine")
    store.targets.add(other)
    h = f.hypothesis(other)
    store.hypotheses.add(h)
    q = f.question(other, hypothesis_id=h.id)
    store.questions.add(q)
    return other.id, q.id


def _save_copies(store: Store) -> None:
    """Saved copies of what each snapshot read, as ``snapshot_target`` keeps them."""
    blobs = BlobStore(store.path.parent / BLOB_DIRNAME)
    for snap in store.snapshots.find():
        for item in snap.items:
            path = blobs.path_for(item.content_hash, item.locator)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("FAKE copy", encoding="utf-8")


def _delivery(store: Store, base: Path, question_ids: list[str], name: str) -> tuple[str, Path]:
    folder = base / "deliveries"
    folder.mkdir(exist_ok=True)
    path = folder / name
    path.write_text("FAKE digest", encoding="utf-8")
    d = f.delivery().model_copy(update={"question_ids": question_ids, "path": str(path)})
    store.deliveries.add(d)
    return d.id, path


def test_deleting_a_target_removes_everything_about_it_and_nothing_else() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store)
        base = store.path.parent
        target_id = review.target_id
        mine = store.questions.find(target_id=target_id)
        assert mine, "the tracker review asks questions"
        store.responses.add(f.response(mine[0]))
        other_id, other_q = _other_target(store)
        other = store.targets.get(other_id)
        assert other is not None
        problem = f.problem(other, mine[0])
        store.problems.add(problem)
        only_mine, only_mine_path = _delivery(store, base, [q.id for q in mine], "mine.md")
        shared, shared_path = _delivery(store, base, [mine[0].id, other_q], "shared.md")
        exams = len(store.exam_results.find())
        costs_before = len(store.cost_records.find())
        log_file = log_dir_for(store) / f"{review.id}.json"
        assert log_file.is_file()
        _save_copies(store)
        assert _blobs(base)

        plan = plan_target(store, target_id)
        assert plan.counts["targets"] == 1
        assert plan.counts["questions"] == len(mine)
        assert plan.counts["responses"] == 1
        assert plan.ids["deliveries"] == [only_mine]
        assert plan.kept_deliveries == 1
        assert plan.unlink_problems == [problem.id]
        assert log_file in plan.files
        assert only_mine_path in plan.files

        state_set(store, "change_triggers", "targets", {target_id: {"h": 1}, other_id: {"h": 2}})
        removed = apply(store, plan)

        assert removed == sum(plan.counts.values())
        assert state_get(store, "change_triggers", "targets") == {other_id: {"h": 2}}
        assert store.targets.get(target_id) is None
        for table in ("snapshots", "reviews", "claims", "evidence", "hypotheses", "questions"):
            assert not getattr(store, table).find(target_id=target_id), table
        assert not store.reviews.find(target_id=target_id)
        assert store.deliveries.get(only_mine) is None
        assert not only_mine_path.exists()
        assert not log_file.exists()
        assert not _blobs(base)
        # The other target, its question, the shared digest and the records QuestionMe needs
        # to go on working all stay.
        assert store.targets.get(other_id) is not None
        assert store.questions.get(other_q) is not None
        kept = store.deliveries.get(shared)
        assert kept is not None
        assert shared_path.exists()
        unlinked = store.problems.get(problem.id)
        assert unlinked is not None
        assert unlinked.earlier_question_id is None
        assert unlinked.linked_by is None
        assert len(store.exam_results.find()) == exams
        assert len(store.cost_records.find()) == costs_before


def test_a_copy_another_snapshot_still_uses_is_kept() -> None:
    with Store.open() as store:
        ready_store(store)
        first = _run(store)
        base = store.path.parent
        # The same tracker read again under a second target shares its saved copies.
        target = store.targets.get(first.target_id)
        assert target is not None
        twin = f.target("/tmp/fake-twin")
        store.targets.add(twin)
        for snap in store.snapshots.find(target_id=target.id):
            store.snapshots.add(
                snap.model_copy(update={"id": snap.make_id(), "target_id": twin.id})
            )
        _save_copies(store)
        before = _blobs(base)
        assert before
        apply(store, plan_target(store, target.id))
        assert _blobs(base) == before


def test_delete_everything_keeps_settings_exams_costs_exports_and_the_broker_sign_in() -> None:
    with Store.open() as store:
        ready_store(store)
        _run(store)
        base = store.path.parent
        store.exam_results.add(f.exam_result())
        exams = len(store.exam_results.find())
        store.cost_records.add(f.cost_record())
        state_set(store, SCHEDULER_STATE, "paused", {"since": "2026-12-04T09:00:00+00:00"})
        state_set(store, "morning_digest", "_last_seen", "2026-12-04T09:00:00+00:00")
        state_set(store, "top_picks", "seen", ["pick:FAKE"])
        _save_copies(store)
        costs = len(store.cost_records.find())
        (base / "exports").mkdir(exist_ok=True)
        (base / "exports" / "questionme-export.zip").write_bytes(b"FAKE")
        (base / "logs").mkdir(exist_ok=True)
        (base / "logs" / "scheduler.log").write_text("FAKE", encoding="utf-8")
        trades = TradeStore(trades_dir(base))
        trades.add("webull", import_file(FIXTURES / "webull_orders.csv").fills, importer="t")
        token = trades.folder / "webull-token"
        token.mkdir()
        (token / "token.json").write_text("{}", encoding="utf-8")

        plan = plan_everything(store)
        assert plan.counts["questions"]
        assert plan.trade_fills > 0
        assert base / BLOB_DIRNAME in plan.folders
        apply(store, plan)

        for table in ("targets", "reviews", "questions", "evidence", "snapshots"):
            assert not getattr(store, table).find(), table
        assert len(store.exam_results.find()) == exams
        assert len(store.cost_records.find()) == costs
        assert (base / "exports" / "questionme-export.zip").exists()
        assert (base / "logs").is_dir()
        assert not (base / "logs" / "scheduler.log").exists()
        assert not (base / "review-logs").exists()
        assert not (base / BLOB_DIRNAME).exists()
        assert not trades.exists()
        assert (token / "token.json").exists()
        assert plan_everything(store).empty
        # A pause and each job's clock stay; what jobs remembered about your sources goes.
        assert state_get(store, SCHEDULER_STATE, "paused") is not None
        assert state_get(store, "morning_digest", "_last_seen") is not None
        assert state_get(store, "top_picks", "seen") is None


def test_find_target_by_id_or_locator() -> None:
    with Store.open() as store:
        t = f.target("/tmp/fake-find-me")
        store.targets.add(t)
        for text in (t.id, t.locator, f" {t.locator} "):
            found = find_target(store, text)
            assert found is not None
            assert found.id == t.id
        assert find_target(store, "/tmp/no-such-target") is None


def test_the_cli_asks_first_and_deletes_only_on_yes() -> None:
    with Store.open() as store:
        t = f.target("/tmp/fake-cli-target")
        store.targets.add(t)
    refused = runner.invoke(app, ["delete", "--target", t.locator], input="n\n")
    assert refused.exit_code == 1, refused.output
    assert "This deletes" in refused.output
    assert "Nothing deleted." in refused.output
    with Store.open() as store:
        assert store.targets.get(t.id) is not None
    done = runner.invoke(app, ["delete", "--target", t.id, "--yes"])
    assert done.exit_code == 0, done.output
    assert "Deleted 1 record(s)." in done.output
    with Store.open() as store:
        assert store.targets.get(t.id) is None


def test_the_cli_needs_exactly_one_of_target_or_everything() -> None:
    assert runner.invoke(app, ["delete"]).exit_code == 2
    assert runner.invoke(app, ["delete", "--target", "x", "--everything"]).exit_code == 2
    missing = runner.invoke(app, ["delete", "--target", "/tmp/nothing-here"])
    assert missing.exit_code == 2
    assert "No target" in missing.output


def test_the_cli_reads_in_chinese(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("QUESTIONME_LANG", "zh-CN")
    with Store.open() as store:
        t = f.target("/tmp/fake-zh-target")
        store.targets.add(t)
    out = runner.invoke(app, ["delete", "--target", t.id], input="n\n").output
    assert "这会删除" in out
    assert "1 评审对象" in out
    assert "未删除任何内容。" in out


def test_a_target_with_a_review_still_running_is_not_deleted() -> None:
    with Store.open() as store:
        t = f.target("/tmp/fake-busy-target")
        store.targets.add(t)
        running = f.review(t).model_copy(update={"status": ReviewStatus.RUNNING})
        store.reviews.add(running)
        assert plan_target(store, t.id).active_reviews == [running.id]
        assert plan_everything(store).active_reviews == [running.id]
    result = runner.invoke(app, ["delete", "--target", t.id, "--yes"])
    assert result.exit_code == 1
    assert "queued or running" in result.output
    with Store.open() as store:
        assert store.targets.get(t.id) is not None


def test_a_busy_database_still_deletes_and_skips_compacting(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import sqlite3

    from questionme.data import delete as delete_mod

    with Store.open() as store:
        t = f.target("/tmp/fake-busy-db")
        store.targets.add(t)
        real = store.execute

        def busy(sql: str, params: tuple[object, ...] | list[object] = ()) -> sqlite3.Cursor:
            if sql == "VACUUM":
                raise sqlite3.OperationalError("database is locked")
            return real(sql, params)

        monkeypatch.setattr(store, "execute", busy)
        assert delete_mod.apply(store, plan_target(store, t.id)) == 1
        assert store.targets.get(t.id) is None
