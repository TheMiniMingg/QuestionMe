"""Where imported trades are kept: ``trades/trades.db`` in the data folder.

A separate SQLite file from the question store, so turning trade reading off and running
``questionme trades forget`` removes every trade QuestionMe read in one step. (The trade
check keeps a fill list and its calculation as evidence for each question it asks; ``forget``
clears those too, see :func:`questionme.brokers.check.scrub_trades`.) The folder must be
outside every git working tree (:func:`~questionme.config.paths.ensure_outside_git`) and is
readable only by this user.
"""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Iterable, Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from questionme.brokers.schema import Fill
from questionme.config.paths import data_dir, ensure_outside_git
from questionme.schemas import utcnow

TRADES_DIRNAME = "trades"
DB_NAME = "trades.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    broker TEXT NOT NULL,
    account TEXT,
    symbol TEXT NOT NULL,
    executed_at TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS fills_time ON fills(executed_at);
CREATE INDEX IF NOT EXISTS fills_source ON fills(source);
CREATE TABLE IF NOT EXISTS imports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    importer TEXT NOT NULL,
    file_name TEXT,
    sha256 TEXT,
    at TEXT NOT NULL,
    added INTEGER NOT NULL,
    already INTEGER NOT NULL,
    skipped INTEGER NOT NULL,
    ignored INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS state (
    source TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (source, key)
);
"""


def trades_dir(base: Path | None = None) -> Path:
    return (base if base is not None else data_dir()) / TRADES_DIRNAME


@dataclass(frozen=True)
class StoredCounts:
    fills: int
    sources: dict[str, int]
    first: datetime | None
    last: datetime | None


class TradeStore:
    """Fills by id. Adding a fill that is already there changes nothing."""

    def __init__(self, folder: Path) -> None:
        self.folder = ensure_outside_git(folder, "trades folder")
        self.path = self.folder / DB_NAME

    @classmethod
    def open(cls, base: Path | None = None) -> TradeStore:
        return cls(trades_dir(base))

    def exists(self) -> bool:
        return self.path.exists()

    def _connect(self) -> sqlite3.Connection:
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        new = not self.path.exists()
        conn = sqlite3.connect(self.path, timeout=30)
        if new:
            os.chmod(self.path, 0o600)
        conn.executescript(_SCHEMA)
        return conn

    # -- writes -----------------------------------------------------------------------

    def add(
        self,
        source: str,
        fills: Iterable[Fill],
        *,
        importer: str,
        file_name: str | None = None,
        sha256: str | None = None,
        skipped: int = 0,
        ignored: int = 0,
    ) -> tuple[int, int]:
        """Store fills for ``source``. Returns (added or changed, already stored).

        A fill keyed by its order (a broker that reports one row per order) that comes back
        with a different quantity, price or time (it filled more since the last read)
        replaces the stored one."""
        added = already = 0
        now = utcnow().isoformat()
        with closing(self._connect()) as conn, conn:
            for fill in fills:
                if fill.broker_ref and fill.broker_ref.startswith(("order:", "placed:")):
                    row = conn.execute("SELECT body FROM fills WHERE id = ?", (fill.id,)).fetchone()
                    if row is not None:
                        old = Fill.model_validate_json(row[0])
                        if (old.quantity, old.price, old.executed_at) == (
                            fill.quantity,
                            fill.price,
                            fill.executed_at,
                        ):
                            already += 1
                        else:
                            conn.execute(
                                "UPDATE fills SET executed_at = ?, imported_at = ?, body = ? "
                                "WHERE id = ?",
                                (
                                    fill.executed_at.isoformat(),
                                    now,
                                    fill.model_dump_json(),
                                    fill.id,
                                ),
                            )
                            added += 1
                        continue
                cur = conn.execute(
                    "INSERT OR IGNORE INTO fills (id, source, broker, account, symbol, "
                    "executed_at, imported_at, body) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        fill.id,
                        source,
                        fill.broker,
                        fill.account,
                        fill.instrument.symbol,
                        fill.executed_at.isoformat(),
                        now,
                        fill.model_dump_json(),
                    ),
                )
                if cur.rowcount:
                    added += 1
                else:
                    already += 1
            conn.execute(
                "INSERT INTO imports (source, importer, file_name, sha256, at, added, already, "
                "skipped, ignored) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (source, importer, file_name, sha256, now, added, already, skipped, ignored),
            )
        return added, already

    def forget(self, source: str | None = None) -> int:
        """Delete the fills (and import history) of one source, or of every source.

        Forgetting everything removes the database file itself.
        """
        if not self.path.exists():
            return 0
        with closing(self._connect()) as conn, conn:
            if source is None:
                (count,) = conn.execute("SELECT COUNT(*) FROM fills").fetchone()
            else:
                count = conn.execute("DELETE FROM fills WHERE source = ?", (source,)).rowcount
                conn.execute("DELETE FROM imports WHERE source = ?", (source,))
                conn.execute("DELETE FROM state WHERE source = ?", (source,))
        if source is None:
            for suffix in ("", "-wal", "-shm", "-journal"):
                Path(str(self.path) + suffix).unlink(missing_ok=True)
        else:
            with closing(sqlite3.connect(self.path)) as conn:
                conn.execute("VACUUM")  # deleted rows do not linger in free pages
        return int(count)

    def state_get(self, source: str, key: str) -> object | None:
        if not self.path.exists():
            return None
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT value FROM state WHERE source = ? AND key = ?", (source, key)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def state_set(self, source: str, key: str, value: object) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT INTO state (source, key, value) VALUES (?, ?, ?) "
                "ON CONFLICT(source, key) DO UPDATE SET value = excluded.value",
                (source, key, json.dumps(value)),
            )

    # -- reads ------------------------------------------------------------------------

    def fills(
        self,
        *,
        since: datetime | None = None,
        sources: Sequence[str] | None = None,
    ) -> list[Fill]:
        """Stored fills, oldest first."""
        if not self.path.exists():
            return []
        sql = "SELECT body FROM fills"
        where: list[str] = []
        params: list[object] = []
        if sources is not None:
            if not sources:
                return []
            where.append(f"source IN ({', '.join('?' for _ in sources)})")
            params.extend(sources)
        with closing(self._connect()) as conn:
            rows = conn.execute(
                sql + (" WHERE " + " AND ".join(where) if where else ""), params
            ).fetchall()
        out = [Fill.model_validate_json(r[0]) for r in rows]
        if since is not None:
            out = [f for f in out if f.executed_at >= since]
        return sorted(out, key=lambda f: (f.executed_at, f.id))

    def seen_file(self, source: str, sha256: str) -> bool:
        if not self.path.exists():
            return False
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT 1 FROM imports WHERE source = ? AND sha256 = ? LIMIT 1", (source, sha256)
            ).fetchone()
        return row is not None

    def counts(self) -> StoredCounts:
        if not self.path.exists():
            return StoredCounts(0, {}, None, None)
        with closing(self._connect()) as conn:
            per = dict(conn.execute("SELECT source, COUNT(*) FROM fills GROUP BY source"))
            times = [
                datetime.fromisoformat(r[0]) for r in conn.execute("SELECT executed_at FROM fills")
            ]
        return StoredCounts(
            fills=sum(per.values()),
            sources={str(k): int(v) for k, v in per.items()},
            first=min(times, default=None),
            last=max(times, default=None),
        )
