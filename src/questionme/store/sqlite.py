"""SQLite store in WAL mode, with one repository per record type.

WAL mode lets the MCP server, the CLI and the scheduler read and write the same database at
the same time. Writers are serialised by SQLite; :meth:`Repository.update` adds optimistic
concurrency on top, so an update made from a stale copy of a record is refused rather than
silently overwriting someone else's change.

Typical use::

    from questionme.store import Store

    with Store.open() as store:          # data folder from config.paths, refuses git trees
        store.targets.add(target)
        open_qs = store.questions.find(target_id=target.id, status="open")
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from questionme.config.paths import db_path, ensure_outside_git
from questionme.i18n import tr
from questionme.schemas import (
    ChangeProposal,
    Claim,
    CostRecord,
    Decision,
    Delivery,
    Evidence,
    ExamResult,
    Finding,
    Hypothesis,
    JobRun,
    Problem,
    Question,
    Record,
    Response,
    Review,
    ReviewIteration,
    Snapshot,
    Target,
)
from questionme.store.migrations import LATEST_VERSION, MIGRATIONS

BUSY_TIMEOUT_MS = 30_000


class StoreError(RuntimeError):
    """Base class for store errors."""


class DuplicateRecordError(StoreError):
    pass


class RecordNotFoundError(StoreError):
    pass


class VersionConflictError(StoreError):
    """The record changed in the store since this copy was read."""


class AppendOnlyError(StoreError):
    """Responses, exam results and cost records are never updated in place."""


class DatabaseDamagedError(StoreError):
    """The database file is damaged, truncated or not a SQLite database."""


class SchemaTooNewError(StoreError):
    """The database was written by a newer QuestionMe than this one."""


def _ts(value: datetime) -> str:
    """Sortable UTC text form for index columns."""
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def _col(value: Any) -> Any:
    if isinstance(value, datetime):
        return _ts(value)
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, bool):
        return int(value)
    return value


# --------------------------------------------------------------------------------------
# Table specs
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TableSpec[T: Record]:
    model: type[T]
    table: str
    columns: Mapping[str, Callable[[T], Any]] = field(default_factory=dict)
    """Index columns beyond id/version/created_at, each read from the record."""
    append_only: bool = False


SPECS: tuple[TableSpec[Any], ...] = (
    TableSpec[Target](
        Target,
        "targets",
        {
            "kind": lambda r: r.kind,
            "locator": lambda r: r.locator,
            "gate_state": lambda r: r.gate_state,
            "updated_at": lambda r: r.updated_at,
        },
    ),
    TableSpec[Snapshot](
        Snapshot,
        "snapshots",
        {
            "target_id": lambda r: r.target_id,
            "taken_at": lambda r: r.taken_at,
            "parent_id": lambda r: r.parent_id,
        },
    ),
    TableSpec[Decision](
        Decision,
        "decisions",
        {
            "target_id": lambda r: r.target_id,
            "kind": lambda r: r.kind,
            "decided_at": lambda r: r.decided_at,
            "instrument": lambda r: r.instrument,
        },
    ),
    TableSpec[Review](
        Review, "reviews", {"target_id": lambda r: r.target_id, "status": lambda r: r.status}
    ),
    TableSpec[ReviewIteration](
        ReviewIteration,
        "review_iterations",
        {
            "review_id": lambda r: r.review_id,
            "number": lambda r: r.number,
            "material_change": lambda r: r.material_change,
        },
    ),
    TableSpec[Claim](
        Claim,
        "claims",
        {
            "target_id": lambda r: r.target_id,
            "snapshot_id": lambda r: r.snapshot_id,
            "kind": lambda r: r.kind,
            "status": lambda r: r.status,
        },
    ),
    TableSpec[Evidence](
        Evidence,
        "evidence",
        {
            "target_id": lambda r: r.target_id,
            "question_id": lambda r: r.question_id,
            "status": lambda r: r.status,
        },
    ),
    TableSpec[Hypothesis](
        Hypothesis,
        "hypotheses",
        {
            "target_id": lambda r: r.target_id,
            "review_id": lambda r: r.review_id,
            "iteration": lambda r: r.iteration,
            "kind": lambda r: r.kind,
            "status": lambda r: r.status,
            "stake_severity": lambda r: r.stake_severity,
            "updated_at": lambda r: r.updated_at,
        },
    ),
    TableSpec[Finding](
        Finding,
        "findings",
        {
            "target_id": lambda r: r.target_id,
            "review_id": lambda r: r.review_id,
            "hypothesis_id": lambda r: r.hypothesis_id,
            "outcome": lambda r: r.outcome,
            "severity": lambda r: r.severity,
        },
    ),
    TableSpec[Question](
        Question,
        "questions",
        {
            "target_id": lambda r: r.target_id,
            "review_id": lambda r: r.review_id,
            "hypothesis_id": lambda r: r.hypothesis_id,
            "status": lambda r: r.status,
            "severity": lambda r: r.severity,
            "follow_up_of": lambda r: r.follow_up_of,
            "updated_at": lambda r: r.updated_at,
            "fingerprint": lambda r: r.fingerprint,
        },
    ),
    TableSpec[Response](
        Response,
        "responses",
        {
            "question_id": lambda r: r.question_id,
            "kind": lambda r: r.kind,
            "responder_kind": lambda r: r.responder.kind,
            "revision_of": lambda r: r.revision_of,
        },
        append_only=True,
    ),
    TableSpec[Problem](
        Problem,
        "problems",
        {
            "target_id": lambda r: r.target_id,
            "earlier_question_id": lambda r: r.earlier_question_id,
            "occurred_at": lambda r: r.occurred_at,
            "severity": lambda r: r.severity,
            "updated_at": lambda r: r.updated_at,
        },
    ),
    TableSpec[ExamResult](
        ExamResult,
        "exam_results",
        {
            "domain": lambda r: r.domain,
            "provider": lambda r: r.provider,
            "model": lambda r: r.model,
            "pack_ref": lambda r: r.pack_ref,
            "passed": lambda r: r.passed,
            "held_out": lambda r: r.held_out,
        },
        append_only=True,
    ),
    TableSpec[CostRecord](
        CostRecord,
        "cost_records",
        {
            "provider": lambda r: r.provider,
            "model": lambda r: r.model,
            "purpose": lambda r: r.purpose,
            "review_id": lambda r: r.review_id,
            "cost_micros": lambda r: int((r.cost_usd * 1_000_000).to_integral_value()),
        },
        append_only=True,
    ),
    TableSpec[JobRun](
        JobRun,
        "job_runs",
        {
            "job": lambda r: r.job,
            "slot": lambda r: r.slot,
            "status": lambda r: r.status,
            "updated_at": lambda r: r.updated_at,
        },
    ),
    TableSpec[Delivery](
        Delivery,
        "deliveries",
        {
            "kind": lambda r: r.kind,
            "status": lambda r: r.status,
            "job_run_id": lambda r: r.job_run_id,
            "sent_at": lambda r: r.sent_at,
            "updated_at": lambda r: r.updated_at,
        },
    ),
    TableSpec[ChangeProposal](
        ChangeProposal,
        "proposals",
        {
            "report_month": lambda r: r.report_month,
            "kind": lambda r: r.kind,
            "subject": lambda r: r.subject,
            "status": lambda r: r.status,
            "updated_at": lambda r: r.updated_at,
        },
    ),
)

SPEC_BY_MODEL: dict[type[Record], TableSpec[Any]] = {spec.model: spec for spec in SPECS}


# --------------------------------------------------------------------------------------
# Connection
# --------------------------------------------------------------------------------------


def connect(path: Path) -> sqlite3.Connection:
    """Open ``path`` with QuestionMe's pragmas: WAL, foreign keys, busy timeout."""
    conn = sqlite3.connect(
        str(path),
        timeout=BUSY_TIMEOUT_MS / 1000,
        isolation_level=None,  # we manage transactions explicitly
        check_same_thread=False,
    )
    try:
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
        mode = conn.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        if str(mode).lower() != "wal":
            raise StoreError(f"could not switch {path} to WAL mode (got {mode!r})")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA foreign_keys = ON")
    except BaseException as exc:
        conn.close()
        raise _damaged(path, exc) from exc
    return conn


def _damaged(path: Path, exc: BaseException) -> BaseException:
    """A clear error for a database file SQLite cannot read (damaged, truncated, not SQLite).

    Busy and locked errors (``OperationalError``) and our own errors pass through unchanged.
    """
    if type(exc) is sqlite3.DatabaseError:
        return DatabaseDamagedError(
            f"{path} cannot be read as a QuestionMe database ({exc}). Nothing was changed. "
            "Move the file aside (keep it: it may be recoverable with `sqlite3 .recover`), "
            "then restore an export or backup with `questionme import`, or start with an empty "
            "data folder."
        )
    return exc


def schema_version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def migrate(conn: sqlite3.Connection) -> int:
    """Apply pending migrations; safe when several processes open the store at once."""
    if schema_version(conn) == LATEST_VERSION:
        return LATEST_VERSION
    conn.execute("BEGIN IMMEDIATE")
    try:
        current = schema_version(conn)  # re-read under the write lock
        if current > LATEST_VERSION:
            raise SchemaTooNewError(
                tr(
                    "database schema v{current} is newer than this QuestionMe (v{latest}); "
                    "upgrade QuestionMe",
                    current=current,
                    latest=LATEST_VERSION,
                )
            )
        for migration in MIGRATIONS:
            if migration.version <= current:
                continue
            for statement in migration.statements:
                conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {migration.version}")
        if current == 0:
            conn.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES ('created_at', ?)",
                (_ts(datetime.now(UTC)),),
            )
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    return schema_version(conn)


# --------------------------------------------------------------------------------------
# Store and repositories
# --------------------------------------------------------------------------------------


class Store:
    """The QuestionMe database. Thread-safe; one instance per process is enough."""

    def __init__(self, conn: sqlite3.Connection, path: Path) -> None:
        self._conn = conn
        self.path = path
        self._lock = threading.RLock()
        self._tx_depth = 0
        self.targets = Repository[Target](self, SPEC_BY_MODEL[Target])
        self.snapshots = Repository[Snapshot](self, SPEC_BY_MODEL[Snapshot])
        self.decisions = Repository[Decision](self, SPEC_BY_MODEL[Decision])
        self.reviews = Repository[Review](self, SPEC_BY_MODEL[Review])
        self.review_iterations = Repository[ReviewIteration](self, SPEC_BY_MODEL[ReviewIteration])
        self.claims = Repository[Claim](self, SPEC_BY_MODEL[Claim])
        self.evidence = Repository[Evidence](self, SPEC_BY_MODEL[Evidence])
        self.hypotheses = Repository[Hypothesis](self, SPEC_BY_MODEL[Hypothesis])
        self.findings = Repository[Finding](self, SPEC_BY_MODEL[Finding])
        self.questions = Repository[Question](self, SPEC_BY_MODEL[Question])
        self.responses = Repository[Response](self, SPEC_BY_MODEL[Response])
        self.problems = Repository[Problem](self, SPEC_BY_MODEL[Problem])
        self.exam_results = Repository[ExamResult](self, SPEC_BY_MODEL[ExamResult])
        self.cost_records = Repository[CostRecord](self, SPEC_BY_MODEL[CostRecord])
        self.job_runs = Repository[JobRun](self, SPEC_BY_MODEL[JobRun])
        self.deliveries = Repository[Delivery](self, SPEC_BY_MODEL[Delivery])
        self.proposals = Repository[ChangeProposal](self, SPEC_BY_MODEL[ChangeProposal])

    # -- lifecycle -----------------------------------------------------------------------

    @classmethod
    def open(cls, data_dir: Path | None = None) -> Store:
        """Open (creating and migrating if needed) the database in the data folder.

        With no argument the data folder comes from :func:`questionme.config.paths.data_dir`.
        An explicit folder is checked too: a folder inside a git working tree is refused.
        """
        if data_dir is not None:
            base = ensure_outside_git(data_dir)
            base.mkdir(mode=0o700, parents=True, exist_ok=True)
            path = db_path(base)
        else:
            path = db_path()
        conn = connect(path)
        try:
            migrate(conn)
        except BaseException as exc:
            conn.close()
            damaged = _damaged(path, exc)
            if damaged is exc:
                raise
            raise damaged from exc
        return cls(conn, path)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # -- plumbing -----------------------------------------------------------------------

    @property
    def schema_version(self) -> int:
        with self._lock:
            return schema_version(self._conn)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Group writes atomically. Nested calls join the outer transaction."""
        with self._lock:
            if self._tx_depth:
                self._tx_depth += 1
                try:
                    yield self._conn
                finally:
                    self._tx_depth -= 1
                return
            self._conn.execute("BEGIN IMMEDIATE")
            self._tx_depth = 1
            try:
                yield self._conn
                self._conn.execute("COMMIT")
            except BaseException:
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise
            finally:
                self._tx_depth = 0

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> sqlite3.Cursor:
        """Run one statement. Use :meth:`fetchall`/:meth:`fetchone` to read rows safely."""
        with self._lock:
            return self._conn.execute(sql, params)

    def fetchall(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> list[sqlite3.Row]:
        """Run a query and read every row while holding the connection lock."""
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def fetchone(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> sqlite3.Row | None:
        """Run a query and read the first row while holding the connection lock."""
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def repository[T: Record](self, model: type[T]) -> Repository[T]:
        """The repository for a record type, such as ``store.repository(Question)``."""
        for repo in self.repositories():
            if repo.spec.model is model:
                return repo
        raise KeyError(model)

    def repositories(self) -> tuple[Repository[Any], ...]:
        """All repositories in dependency order (parents first), for export and import."""
        return (
            self.targets,
            self.snapshots,
            self.decisions,
            self.reviews,
            self.review_iterations,
            self.claims,
            self.evidence,
            self.hypotheses,
            self.findings,
            self.questions,
            self.responses,
            self.problems,
            self.exam_results,
            self.cost_records,
            self.job_runs,
            self.deliveries,
            self.proposals,
        )


class Repository[T: Record]:
    """Typed access to one table. Filters work on the table's index columns only."""

    def __init__(self, store: Store, spec: TableSpec[T]) -> None:
        self._store = store
        self.spec = spec
        self._allowed = {"id", "version", "created_at", *spec.columns}

    # -- helpers ------------------------------------------------------------------------

    def _row_values(self, record: T) -> dict[str, Any]:
        values: dict[str, Any] = {
            "id": record.id,
            "version": record.version,
            "created_at": _ts(record.created_at),
        }
        for name, getter in self.spec.columns.items():
            values[name] = _col(getter(record))
        values["body"] = record.model_dump_json()
        return values

    def _load(self, row: sqlite3.Row) -> T:
        return self.spec.model.model_validate_json(row["body"])

    def _where(self, filters: Mapping[str, Any]) -> tuple[str, list[Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        for name, value in filters.items():
            if name not in self._allowed:
                raise ValueError(f"{self.spec.table} cannot be filtered by {name!r}")
            if value is None:
                clauses.append(f"{name} IS NULL")
            elif isinstance(value, list | tuple | set | frozenset):
                values = [_col(v) for v in value]
                if not values:
                    clauses.append("0")
                    continue
                clauses.append(f"{name} IN ({', '.join('?' for _ in values)})")
                params.extend(values)
            else:
                clauses.append(f"{name} = ?")
                params.append(_col(value))
        return (" WHERE " + " AND ".join(clauses)) if clauses else "", params

    # -- reads --------------------------------------------------------------------------

    def get(self, record_id: str) -> T | None:
        row = self._store.fetchone(f"SELECT body FROM {self.spec.table} WHERE id = ?", (record_id,))
        return self._load(row) if row else None

    def require(self, record_id: str) -> T:
        record = self.get(record_id)
        if record is None:
            raise RecordNotFoundError(f"{self.spec.table}: no record {record_id}")
        return record

    def find(
        self,
        *,
        order_by: str = "created_at",
        descending: bool = False,
        limit: int | None = None,
        offset: int = 0,
        **filters: Any,
    ) -> list[T]:
        """Records matching equality filters on index columns (a list/tuple means IN)."""
        if order_by not in self._allowed:
            raise ValueError(f"{self.spec.table} cannot be ordered by {order_by!r}")
        where, params = self._where(filters)
        sql = (
            f"SELECT body FROM {self.spec.table}{where} "
            f"ORDER BY {order_by} {'DESC' if descending else 'ASC'}, id"
        )
        if limit is not None or offset:
            sql += " LIMIT ? OFFSET ?"
            params += [-1 if limit is None else int(limit), int(offset)]
        return [self._load(row) for row in self._store.fetchall(sql, params)]

    def count(self, **filters: Any) -> int:
        where, params = self._where(filters)
        row = self._store.fetchone(f"SELECT COUNT(*) FROM {self.spec.table}{where}", params)
        return int(row[0]) if row else 0

    def iter_all(self, batch_size: int = 500) -> Iterator[T]:
        """Every record in creation order, in batches (used by export)."""
        offset = 0
        while True:
            batch = self.find(limit=batch_size, offset=offset)
            if not batch:
                return
            yield from batch
            offset += len(batch)

    # -- writes -------------------------------------------------------------------------

    def add(self, record: T) -> T:
        """Insert a new record. Raises :class:`DuplicateRecordError` if the ID exists."""
        if not isinstance(record, self.spec.model):
            raise TypeError(f"{self.spec.table} stores {self.spec.model.__name__} records")
        values = self._row_values(record)
        names = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        try:
            with self._store.transaction() as conn:
                conn.execute(
                    f"INSERT INTO {self.spec.table} ({names}) VALUES ({marks})",
                    list(values.values()),
                )
        except sqlite3.IntegrityError as exc:
            if f"{self.spec.table}.id" in str(exc):
                raise DuplicateRecordError(f"{self.spec.table}: {record.id} exists") from exc
            raise
        return record

    def update(self, record: T) -> T:
        """Store a changed copy of a record and return it with ``version`` bumped by one.

        ``record.version`` must equal the stored version, i.e. it must be a copy of the
        latest stored state; otherwise :class:`VersionConflictError` is raised.
        """
        if self.spec.append_only:
            raise AppendOnlyError(f"{self.spec.table} are append-only; add a new record instead")
        if not isinstance(record, self.spec.model):
            raise TypeError(f"{self.spec.table} stores {self.spec.model.__name__} records")
        bumped = record.model_copy(update={"version": record.version + 1})
        values = self._row_values(bumped)
        values.pop("id")
        values.pop("created_at")
        sets = ", ".join(f"{name} = ?" for name in values)
        with self._store.transaction() as conn:
            cur = conn.execute(
                f"UPDATE {self.spec.table} SET {sets} WHERE id = ? AND version = ?",
                [*values.values(), record.id, record.version],
            )
            if cur.rowcount == 0:
                exists = conn.execute(
                    f"SELECT version FROM {self.spec.table} WHERE id = ?", (record.id,)
                ).fetchone()
                if exists is None:
                    raise RecordNotFoundError(f"{self.spec.table}: no record {record.id}")
                raise VersionConflictError(
                    f"{self.spec.table}: {record.id} is at version {exists[0]}, "
                    f"this copy is version {record.version}"
                )
        return bumped

    def delete(self, record_id: str) -> bool:
        """Delete a record (for retention and the user's delete command). True if found."""
        with self._store.transaction() as conn:
            cur = conn.execute(f"DELETE FROM {self.spec.table} WHERE id = ?", (record_id,))
        return cur.rowcount > 0
