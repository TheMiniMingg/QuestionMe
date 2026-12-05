"""Export and import: a complete, portable copy of the data folder as one zip file.

The archive holds every record (one JSON-lines file per table), the settings (which never
contain secrets) and any other files in the data folder such as snapshot blobs. Secrets
are never included: they live in the keychain or environment, not in the data folder. The
one sign-in kept in the data folder, a broker's, is in ``trades/`` with the broker trades
you imported, and that folder is never archived: trade data stays in the data folder
(``questionme trades forget`` must leave no copy behind), and the broker can be read again.
The fill lists and calculation inputs the trade check keeps as evidence for its questions
are cleared in the archive's copy too, as ``forget`` clears them.

Export reads the database through its own read-only connection inside one transaction, so
the copy is consistent even while the MCP server or scheduler is writing. Import adds what
is missing and never overwrites local data: a record that exists locally with different
content is reported as a conflict (or stops the import with ``on_conflict="fail"``).

Backups (:mod:`questionme.data.backup`) use the same format, so restoring a backup is
``questionme import <backup.zip>``.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sqlite3
import tempfile
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from questionme import __version__
from questionme.config.paths import DB_FILENAME, data_dir, ensure_outside_git
from questionme.config.settings import (
    SETTINGS_FILENAME,
    Settings,
    check_no_secrets,
    save_settings,
    settings_path,
)
from questionme.i18n import N_, tr
from questionme.schemas import Record, utcnow
from questionme.store import LATEST_VERSION, Store
from questionme.store.sqlite import SPECS, TableSpec

ARCHIVE_FORMAT = "questionme-archive"
ARCHIVE_FORMAT_VERSION = 1
MANIFEST = "manifest.json"

#: Top-level entries of the data folder that are never copied as plain files.
EXCLUDED_TOP_LEVEL = frozenset(
    {
        DB_FILENAME,
        f"{DB_FILENAME}-wal",
        f"{DB_FILENAME}-shm",
        f"{DB_FILENAME}-journal",
        SETTINGS_FILENAME,
        "exports",
        "backups",
        "bundles",
        "logs",
        "cache",
        "tmp",
    }
)

#: Top-level folders never archived and never restored from an archive (an archive made
#: before they were left out may hold them; they are skipped): imported broker trades and
#: the broker sign-in (``trades``), and model-written code's scratch (``sandbox``).
NOT_ARCHIVED = frozenset({"trades", "sandbox"})

MAX_MEMBER_BYTES = 1 << 30  # 1 GiB
MAX_TOTAL_BYTES = 8 << 30  # 8 GiB

ArchiveKind = Literal["export", "backup"]
OnConflict = Literal["keep-local", "fail"]


class ArchiveError(RuntimeError):
    pass


class ImportConflictError(ArchiveError):
    pass


@dataclass
class ExportResult:
    path: Path
    counts: dict[str, int]
    files: int
    settings: bool


@dataclass
class ImportReport:
    added: dict[str, int] = field(default_factory=dict)
    unchanged: dict[str, int] = field(default_factory=dict)
    conflicts: list[tuple[str, str]] = field(default_factory=list)
    """``(table or "file", id or path)`` kept as they were locally."""
    files_added: int = 0
    files_unchanged: int = 0
    settings: str = N_("not in archive")
    dry_run: bool = False

    @property
    def total_added(self) -> int:
        return sum(self.added.values()) + self.files_added


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_member(name: str) -> PurePosixPath:
    """Refuse absolute paths, ``..`` and other tricks (zip slip)."""
    if "\\" in name or "\x00" in name:
        raise ArchiveError(f"unsafe path in archive: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ArchiveError(f"unsafe path in archive: {name!r}")
    return path


# --------------------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------------------


def _read_tables(db: Path) -> Iterator[tuple[TableSpec[Any], list[str]]]:
    """Every table's JSON bodies, read in one read transaction for a consistent copy."""
    if not db.exists():
        for spec in SPECS:
            yield spec, []
        return
    conn = sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True, timeout=30)
    try:
        version = int(conn.execute("PRAGMA user_version").fetchone()[0])
        if version > LATEST_VERSION:
            raise ArchiveError(
                f"the database was written by a newer QuestionMe (schema v{version}); upgrade first"
            )
        # One consistent copy in memory, with the trade check's fill lists and calculation
        # inputs taken out, as `questionme trades forget` takes them out of the database.
        copy = sqlite3.connect(":memory:", isolation_level=None, check_same_thread=False)
        try:
            conn.backup(copy)
            conn.close()
            _scrub_trade_details(copy)
            for spec in SPECS:
                rows = copy.execute(
                    f"SELECT body FROM {spec.table} ORDER BY created_at, id"  # noqa: S608
                ).fetchall()
                yield spec, [r[0] for r in rows]
        finally:
            copy.close()
    finally:
        conn.close()


def _scrub_trade_details(conn: sqlite3.Connection) -> int:
    """Clear, in an archive's copy of the database, the broker trade details the trade check
    keeps as evidence for its questions (fill lists, the calculations' inputs and outputs,
    the facts drawn from them). The ``trades/`` folder is left out of archives; without
    this, the same fills would still travel in the check's evidence. The questions stay,
    with the figures they quote."""
    from questionme.brokers.check import scrub_trades

    conn.row_factory = sqlite3.Row
    store = Store(conn, Path(":memory:"))
    return scrub_trades(store)


def _data_files(base: Path) -> Iterator[tuple[str, Path]]:
    """Plain files in the data folder that belong in an archive (no symlinks followed)."""
    if not base.exists():
        return
    for root, dirs, files in os.walk(base, followlinks=False):
        here = Path(root)
        rel_root = here.relative_to(base)
        if rel_root == Path("."):
            dirs[:] = [d for d in dirs if d not in EXCLUDED_TOP_LEVEL | NOT_ARCHIVED]
            files = [f for f in files if f not in EXCLUDED_TOP_LEVEL]
        dirs[:] = [d for d in dirs if not (here / d).is_symlink()]
        for name in files:
            path = here / name
            if path.is_symlink() or not path.is_file() or name.startswith(".settings-"):
                continue
            yield (rel_root / name).as_posix(), path


def write_archive(
    dest: Path,
    *,
    base: Path | None = None,
    kind: ArchiveKind = "export",
    include_settings: bool = True,
    known_secrets: list[str] | None = None,
    now: datetime | None = None,
) -> ExportResult:
    """Write the whole data folder to the zip file ``dest`` (created readable only by you)."""
    base = base if base is not None else data_dir()
    dest = ensure_outside_git(dest, N_("backup file") if kind == "backup" else N_("export file"))
    if dest.exists():
        raise ArchiveError(tr("{name} already exists", name=dest))
    if base.exists():
        Store.open(base).close()  # bring an old schema up to date before copying

    manifest: dict[str, Any] = {
        "format": ARCHIVE_FORMAT,
        "format_version": ARCHIVE_FORMAT_VERSION,
        "kind": kind,
        "questionme_version": __version__,
        "schema_version": LATEST_VERSION,
        "created_at": (now or utcnow()).isoformat(),
        "tables": {},
        "files": {},
        "settings": None,
    }
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".qm-archive-", suffix=".tmp", dir=dest.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    counts: dict[str, int] = {}
    files = 0
    try:
        os.chmod(tmp, 0o600)
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for spec, bodies in _read_tables(base / DB_FILENAME):
                data = ("\n".join(bodies) + ("\n" if bodies else "")).encode("utf-8")
                name = f"records/{spec.table}.jsonl"
                zf.writestr(name, data)
                manifest["tables"][spec.table] = {"count": len(bodies), "sha256": _sha256(data)}
                counts[spec.table] = len(bodies)
            spath = settings_path(base)
            if include_settings and spath.exists():
                settings = Settings.model_validate_json(spath.read_text(encoding="utf-8"))
                data = (check_no_secrets(settings, known_secrets) + "\n").encode("utf-8")
                zf.writestr("settings.json", data)
                manifest["settings"] = {"sha256": _sha256(data)}
            for rel, path in _data_files(base):
                data = path.read_bytes()
                zf.writestr(f"files/{rel}", data)
                manifest["files"][rel] = _sha256(data)
                files += 1
            zf.writestr(MANIFEST, json.dumps(manifest, indent=2, sort_keys=True))
        os.replace(tmp, dest)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return ExportResult(dest, counts, files, manifest["settings"] is not None)


# --------------------------------------------------------------------------------------
# Import
# --------------------------------------------------------------------------------------


@dataclass
class _Archive:
    manifest: dict[str, Any]
    records: dict[str, list[Record]]
    settings: Settings | None
    files: dict[str, bytes]
    settings_error: str | None = None


def read_archive(path: Path) -> _Archive:
    """Open and fully verify an archive (format, sizes, paths, hashes, record shapes)."""
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ArchiveError(f"{path} is not a QuestionMe archive: {exc}") from None
    with zf:
        infos = {i.filename: i for i in zf.infolist() if not i.is_dir()}
        total = 0
        for name, info in infos.items():
            _safe_member(name)
            if info.file_size > MAX_MEMBER_BYTES:
                raise ArchiveError(f"{name} is too large")
            total += info.file_size
        if total > MAX_TOTAL_BYTES:
            raise ArchiveError("archive is too large")
        if MANIFEST not in infos:
            raise ArchiveError(f"{path} has no manifest; not a QuestionMe archive")
        try:
            manifest = json.loads(zf.read(MANIFEST))
        except json.JSONDecodeError as exc:
            raise ArchiveError(f"manifest is not JSON: {exc}") from None
        if not isinstance(manifest, dict) or manifest.get("format") != ARCHIVE_FORMAT:
            raise ArchiveError(f"{path} is not a QuestionMe archive")
        if int(manifest.get("format_version", 0)) > ARCHIVE_FORMAT_VERSION:
            raise ArchiveError("archive was written by a newer QuestionMe; upgrade first")
        if int(manifest.get("schema_version", 0)) > LATEST_VERSION:
            raise ArchiveError(
                f"archive uses schema v{manifest['schema_version']}, newer than this "
                f"QuestionMe (v{LATEST_VERSION}); upgrade first"
            )

        def checked(name: str, expected: str) -> bytes:
            if name not in infos:
                raise ArchiveError(f"archive is missing {name}")
            data = zf.read(name)
            if _sha256(data) != expected:
                raise ArchiveError(f"{name} is damaged (checksum mismatch)")
            return data

        records: dict[str, list[Record]] = {}
        by_table = {spec.table: spec for spec in SPECS}
        for table, meta in dict(manifest.get("tables", {})).items():
            if table not in by_table:
                raise ArchiveError(f"archive has unknown table {table!r}")
            data = checked(f"records/{table}.jsonl", str(meta["sha256"]))
            model = by_table[table].model
            rows: list[Record] = []
            for n, line in enumerate(io.StringIO(data.decode("utf-8")), start=1):
                if line.strip():
                    try:
                        rows.append(model.model_validate_json(line))
                    except ValueError as exc:
                        raise ArchiveError(
                            f"{table} line {n} is not a valid record: {exc}"
                        ) from None
            if len(rows) != int(meta["count"]):
                raise ArchiveError(f"{table}: expected {meta['count']} records, found {len(rows)}")
            records[table] = rows

        settings = None
        settings_error = None
        if manifest.get("settings"):
            data = checked("settings.json", str(manifest["settings"]["sha256"]))
            try:
                settings = Settings.model_validate_json(data)
            except Exception as exc:  # for example a backup folder inside a repo here
                # Bad settings must not block restoring the records; they are skipped.
                settings_error = str(exc).splitlines()[0]

        files: dict[str, bytes] = {}
        for rel, digest in dict(manifest.get("files", {})).items():
            top = _safe_member(rel).parts[0]
            if top in NOT_ARCHIVED:
                continue  # an older archive's copy of trades or scratch: never restored
            files[rel] = checked(f"files/{rel}", str(digest))
            if top in EXCLUDED_TOP_LEVEL:
                raise ArchiveError(f"archive file {rel!r} would overwrite QuestionMe's own data")
    return _Archive(manifest, records, settings, files, settings_error)


class _DryRun(Exception):
    pass


def import_archive(
    path: Path,
    *,
    base: Path | None = None,
    on_conflict: OnConflict = "keep-local",
    replace_settings: bool = False,
    include_settings: bool = True,
    dry_run: bool = False,
    known_secrets: list[str] | None = None,
) -> ImportReport:
    """Add an archive's records, settings and files to the data folder.

    Never overwrites: existing records and files with different content are kept and
    reported (``on_conflict="keep-local"``) or stop the whole import (``"fail"``), in which
    case nothing is written. ``dry_run`` reports what would happen and writes nothing.
    """
    archive = read_archive(path)
    base = ensure_outside_git(base if base is not None else data_dir())
    report = ImportReport(dry_run=dry_run)
    if archive.settings is not None:
        check_no_secrets(archive.settings, known_secrets)  # refuse before writing anything

    with Store.open(base) as store:
        try:
            with store.transaction():
                for spec in SPECS:
                    repo = store.repository(spec.model)
                    added = unchanged = 0
                    for record in archive.records.get(spec.table, []):
                        existing = repo.get(record.id)
                        if existing is None:
                            repo.add(record)
                            added += 1
                        elif existing == record:
                            unchanged += 1
                        elif on_conflict == "fail":
                            raise ImportConflictError(
                                f"{spec.table} {record.id} differs from the local copy; "
                                "nothing was imported"
                            )
                        else:
                            report.conflicts.append((spec.table, record.id))
                    report.added[spec.table] = added
                    report.unchanged[spec.table] = unchanged
                file_plan = _plan_files(archive.files, base, on_conflict, report)
                if dry_run:
                    raise _DryRun
        except _DryRun:
            file_plan = {}

    for rel, data in file_plan.items():
        target = base / rel
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)

    if archive.settings_error is not None:
        report.settings = tr("skipped (not valid here: {error})", error=archive.settings_error)
    elif archive.settings is None:
        report.settings = N_("not in archive")
    elif not include_settings:
        report.settings = N_("skipped")
    elif settings_path(base).exists() and not replace_settings:
        report.settings = N_("kept local settings")
    else:
        if not dry_run:
            save_settings(archive.settings, base, known_secrets=known_secrets)
        report.settings = N_("imported")
    return report


def _plan_files(
    files: dict[str, bytes], base: Path, on_conflict: OnConflict, report: ImportReport
) -> dict[str, bytes]:
    plan: dict[str, bytes] = {}
    root = base.resolve()
    for rel, data in files.items():
        target = (base / rel).resolve()
        if root not in target.parents:
            raise ArchiveError(f"archive file {rel!r} points outside the data folder")
        if target.exists():
            if target.is_file() and _sha256(target.read_bytes()) == _sha256(data):
                report.files_unchanged += 1
                continue
            if on_conflict == "fail":
                raise ImportConflictError(
                    f"file {rel} differs from the local copy; nothing was imported"
                )
            report.conflicts.append(("file", rel))
            continue
        plan[rel] = data
        report.files_added += 1
    return plan
