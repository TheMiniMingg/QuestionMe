from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import pytest

from questionme.config.paths import UnsafeLocationError
from questionme.schemas import (
    RECORD_TYPES,
    QuestionStatus,
    ResponseKind,
    Severity,
    Target,
    TargetKind,
    apply_response,
)
from questionme.store import (
    LATEST_VERSION,
    AppendOnlyError,
    DatabaseDamagedError,
    DuplicateRecordError,
    RecordNotFoundError,
    SchemaTooNewError,
    Store,
    VersionConflictError,
)

import factories
from factories import (
    cost_record,
    evidence,
    hypothesis,
    one_of_each,
    question,
    response,
    review,
    review_iteration,
    snapshot,
    target,
)


@pytest.fixture
def store(isolated_data_dir: Path) -> Iterator[Store]:
    s = Store.open()
    yield s
    s.close()


def test_opens_in_wal_mode_in_the_data_folder(store: Store, isolated_data_dir: Path) -> None:
    assert store.path == isolated_data_dir.resolve() / "questionme.db"
    assert store.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert store.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert store.schema_version == LATEST_VERSION


def test_every_record_type_round_trips_through_sqlite(store: Store) -> None:
    records = one_of_each()
    assert {type(r) for r in records} == set(RECORD_TYPES)
    for record in records:
        store.repository(type(record)).add(record)
    for record in records:
        assert store.repository(type(record)).require(record.id) == record


def test_repositories_cover_every_record_type_in_dependency_order(store: Store) -> None:
    assert [r.spec.model for r in store.repositories()] == list(RECORD_TYPES)


def test_reopening_keeps_data_and_does_not_remigrate(isolated_data_dir: Path) -> None:
    t = target()
    with Store.open() as s:
        s.targets.add(t)
    with Store.open() as s:
        assert s.targets.require(t.id) == t
        assert s.schema_version == LATEST_VERSION


def test_refuses_a_database_from_a_newer_questionme(isolated_data_dir: Path) -> None:
    with Store.open() as s:
        s.execute(f"PRAGMA user_version = {LATEST_VERSION + 1}")
    with pytest.raises(SchemaTooNewError):
        Store.open()


def test_a_damaged_database_is_refused_with_a_clear_error_and_left_as_is(
    isolated_data_dir: Path,
) -> None:
    # Sweep 2: a damaged or truncated file raised a bare sqlite3.DatabaseError ("file is not
    # a database") and leaked the connection.
    with Store.open() as s:
        for i in range(300):
            s.targets.add(target(f"/tmp/fake-{i}"))
        s.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db = isolated_data_dir / "questionme.db"
    with db.open("r+b") as fh:
        fh.truncate(db.stat().st_size // 2)
    with pytest.raises(DatabaseDamagedError, match="questionme import"):
        Store.open()
    junk = b"not a database at all" * 100
    db.write_bytes(junk)
    with pytest.raises(DatabaseDamagedError, match="cannot be read"):
        Store.open()
    assert db.read_bytes() == junk  # nothing was overwritten


def test_refuses_a_data_folder_inside_a_git_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(UnsafeLocationError):
        Store.open(repo / "data")
    assert not (repo / "data").exists()


def test_duplicate_ids_are_refused(store: Store) -> None:
    t = store.targets.add(target())
    with pytest.raises(DuplicateRecordError):
        store.targets.add(t)


def test_foreign_keys_are_enforced(store: Store) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        store.snapshots.add(snapshot(target()))


def test_update_bumps_version_and_refuses_stale_copies(store: Store) -> None:
    t = store.targets.add(target())
    renamed = store.targets.update(t.model_copy(update={"name": "renamed"}))
    assert renamed.version == 2
    assert store.targets.require(t.id).name == "renamed"
    with pytest.raises(VersionConflictError, match="version 2"):
        store.targets.update(t)
    with pytest.raises(RecordNotFoundError):
        store.targets.update(target("/tmp/never-stored"))


def test_append_only_tables_refuse_updates_in_code_and_in_sql(store: Store) -> None:
    t = store.targets.add(target())
    e = store.evidence.add(evidence(t))
    h = store.hypotheses.add(hypothesis(t))
    q = store.questions.add(question(t, [e.id], h.id))
    r = store.responses.add(response(q))
    with pytest.raises(AppendOnlyError):
        store.responses.update(r)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        store.execute("UPDATE responses SET kind = 'dismiss' WHERE id = ?", (r.id,))
    c = store.cost_records.add(cost_record())
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        store.execute("UPDATE cost_records SET cost_micros = 0 WHERE id = ?", (c.id,))


def test_find_filters_orders_and_pages(store: Store) -> None:
    t = store.targets.add(target())
    e = store.evidence.add(evidence(t))
    h = store.hypotheses.add(hypothesis(t))
    qs = [store.questions.add(question(t, [e.id], h.id)) for _ in range(5)]
    dismissed = apply_response(qs[0], response(qs[0], ResponseKind.DISMISS))
    store.questions.update(dismissed)

    assert store.questions.count(target_id=t.id) == 5
    assert store.questions.count(status=QuestionStatus.OPEN) == 4
    assert store.questions.count(status=[QuestionStatus.OPEN, QuestionStatus.DISMISSED]) == 5
    assert store.questions.count(status=[]) == 0
    assert store.questions.count(severity=Severity.HIGH, hypothesis_id=h.id) == 5
    assert store.questions.count(review_id=None) == 5
    page = store.questions.find(target_id=t.id, limit=2, offset=1)
    assert [q.id for q in page] == [q.id for q in qs[1:3]]
    newest = store.questions.find(order_by="created_at", descending=True, limit=1)
    assert newest[0].id == qs[-1].id
    assert list(store.questions.iter_all(batch_size=2)) == store.questions.find()


def test_find_rejects_unknown_columns(store: Store) -> None:
    with pytest.raises(ValueError, match="cannot be filtered"):
        store.questions.find(text="anything")
    with pytest.raises(ValueError, match="cannot be ordered"):
        store.questions.find(order_by="body; DROP TABLE questions")


def test_transaction_rolls_back_as_a_unit(store: Store) -> None:
    a = Target.create(TargetKind.REPO, "/tmp/a")
    b = Target.create(TargetKind.REPO, "/tmp/b")

    def add_both_then_fail() -> None:
        with store.transaction():
            store.targets.add(a)
            store.targets.add(b)
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        add_both_then_fail()
    assert store.targets.count() == 0


def test_a_failed_commit_leaves_the_store_usable(store: Store) -> None:
    orphan = snapshot(target())  # its target is never stored

    def commit_fails() -> None:
        with store.transaction() as conn:
            conn.execute("PRAGMA defer_foreign_keys = ON")
            store.snapshots.add(orphan)  # FK checked at COMMIT

    with pytest.raises(sqlite3.IntegrityError):
        commit_fails()
    assert store.snapshots.get(orphan.id) is None
    store.targets.add(target())
    assert store.targets.count() == 1


def test_offset_without_limit(store: Store) -> None:
    for i in range(3):
        store.targets.add(Target.create(TargetKind.OTHER, f"/tmp/t{i}"))
    assert len(store.targets.find(offset=1)) == 2


def test_other_unique_clashes_are_not_reported_as_duplicate_ids(store: Store) -> None:
    t = store.targets.add(target())
    r = store.reviews.add(review(t))
    store.review_iterations.add(review_iteration(r))
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        store.review_iterations.add(review_iteration(r))


def test_cost_records_sort_by_amount(store: Store) -> None:
    for amount in ("10.00", "2.00", "0.000001"):
        store.cost_records.add(cost_record().model_copy(update={"cost_usd": Decimal(amount)}))
    ordered = store.cost_records.find(order_by="cost_micros", descending=True)
    assert [str(c.cost_usd) for c in ordered] == ["10.00", "2.00", "0.000001"]


def test_delete(store: Store) -> None:
    t = store.targets.add(target())
    assert store.targets.delete(t.id)
    assert not store.targets.delete(t.id)
    assert store.targets.get(t.id) is None


def test_two_processes_worth_of_writers_share_the_database(isolated_data_dir: Path) -> None:
    """WAL lets the MCP server, CLI and scheduler write at once; simulate with two stores."""
    stores = [Store.open(), Store.open()]
    errors: list[BaseException] = []

    def writer(s: Store, prefix: str) -> None:
        try:
            for i in range(40):
                s.targets.add(Target.create(TargetKind.OTHER, f"/tmp/{prefix}/{i}"))
        except BaseException as exc:  # pragma: no cover - reported below
            errors.append(exc)

    threads = [threading.Thread(target=writer, args=(s, f"w{n}")) for n, s in enumerate(stores)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert not errors
    assert stores[0].targets.count() == 80
    for s in stores:
        s.close()


def test_a_version_one_database_upgrades_and_keeps_its_records(tmp_path: Path) -> None:
    """Migration 2 (problems, question fingerprints) runs on a database made by v1."""
    from questionme.store.migrations import MIGRATIONS

    data = tmp_path / "data"
    data.mkdir()
    db = data / "questionme.db"
    conn = sqlite3.connect(db)
    v1 = MIGRATIONS[0]
    for statement in v1.statements:
        conn.execute(statement)
    conn.execute("PRAGMA user_version = 1")
    t = factories.target()
    h = factories.hypothesis(t)
    q = factories.question(t, hypothesis_id=h.id)
    conn.execute(
        "INSERT INTO targets (id, version, created_at, kind, locator, gate_state, updated_at, "
        "body) VALUES (?, 1, '2026-01-01', ?, ?, 'unknown', '2026-01-01', ?)",
        (t.id, t.kind.value, t.locator, t.model_dump_json()),
    )
    body = json.loads(q.model_dump_json())
    for key in ("fingerprint", "stale_since", "reopens"):
        body.pop(key)  # a v1 record never had these fields
    conn.execute(
        "INSERT INTO questions (id, version, created_at, target_id, status, severity, "
        "updated_at, body) VALUES (?, 1, '2026-01-01', ?, 'open', 'high', '2026-01-01', ?)",
        (q.id, t.id, json.dumps(body)),
    )
    conn.commit()
    conn.close()
    with Store.open(data) as s:
        assert s.schema_version == LATEST_VERSION
        s.hypotheses.add(h)
        loaded = s.questions.require(q.id)
        assert loaded.fingerprint is None
        assert loaded.reopens == []
        p = factories.problem(t, loaded)
        s.problems.add(p)
        assert s.problems.find(earlier_question_id=q.id) == [p]
        updated = s.questions.update(loaded.model_copy(update={"fingerprint": "chk:X"}))
        assert s.questions.find(target_id=t.id, fingerprint="chk:X") == [updated]


def test_a_job_slot_can_only_be_claimed_once(store: Store) -> None:
    from questionme.store import DuplicateRecordError

    run = factories.job_run("top_picks")
    store.job_runs.add(run)
    with pytest.raises(DuplicateRecordError):
        store.job_runs.add(factories.job_run("top_picks"))
    assert store.job_runs.find(job="top_picks") == [run]
    d = store.deliveries.add(factories.delivery(run))
    assert store.deliveries.find(job_run_id=run.id, status="pending") == [d]
    p = store.proposals.add(factories.proposal())
    assert store.proposals.find(subject="FIN-BT-001", status="proposed") == [p]


def test_a_version_two_database_upgrades_to_three(tmp_path: Path) -> None:
    """Migration 3 (job runs, deliveries, proposals, job state) runs on a v2 database."""
    from questionme.store.migrations import MIGRATIONS

    data = tmp_path / "data"
    data.mkdir()
    conn = sqlite3.connect(data / "questionme.db")
    for migration in MIGRATIONS[:2]:
        for statement in migration.statements:
            conn.execute(statement)
    conn.execute("PRAGMA user_version = 2")
    t = factories.target()
    conn.execute(
        "INSERT INTO targets (id, version, created_at, kind, locator, gate_state, updated_at, "
        "body) VALUES (?, 1, '2026-01-01', ?, ?, 'unknown', '2026-01-01', ?)",
        (t.id, t.kind.value, t.locator, t.model_dump_json()),
    )
    conn.commit()
    conn.close()
    with Store.open(data) as s:
        assert s.schema_version == LATEST_VERSION
        assert s.targets.require(t.id) == t
        s.job_runs.add(factories.job_run())
        s.execute(
            "INSERT INTO job_state (job, key, value, updated_at) VALUES (?, ?, ?, ?)",
            ("sweep", "cursor", '"2026-12-03"', "2026-12-03"),
        )
        row = s.fetchone(
            "SELECT value FROM job_state WHERE job = ? AND key = ?", ("sweep", "cursor")
        )
        assert row is not None
        assert row[0] == '"2026-12-03"'
