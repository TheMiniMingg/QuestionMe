"""Backups: a dated copy of the data folder in a folder you choose, on a schedule.

A backup is an archive in the export format (:mod:`questionme.data.archive`), so a backup
is restored with ``questionme import``. The folder must be outside every git working tree
and outside the data folder itself (a backup that dies with the data folder is no backup).
Only the newest ``keep`` backups are kept; only files QuestionMe named are ever deleted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from questionme.config.paths import data_dir, ensure_outside_git
from questionme.config.settings import Settings
from questionme.data.archive import ExportResult, write_archive
from questionme.i18n import N_, tr
from questionme.schemas import utcnow

BACKUP_PREFIX = "questionme-backup-"
_BACKUP_NAME = re.compile(r"^questionme-backup-(\d{8}T\d{6}Z)\.zip$")
_STAMP = "%Y%m%dT%H%M%SZ"


class BackupError(RuntimeError):
    pass


@dataclass
class BackupResult:
    export: ExportResult | None
    pruned: list[Path]
    skipped_reason: str | None = None


def backup_folder(
    settings: Settings, override: Path | None = None, *, base: Path | None = None
) -> Path:
    folder = override if override is not None else settings.backup.folder
    if folder is None:
        raise BackupError(
            tr("No backup folder is set. Run `questionme setup` or pass --to <folder>.")
        )
    folder = ensure_outside_git(folder, N_("backup folder"))
    data = (base if base is not None else data_dir(create=False)).expanduser().resolve()
    if folder == data or data in folder.parents:
        raise BackupError(
            tr(
                "{folder} is inside the data folder; a backup there is lost with the data. "
                "Choose a folder elsewhere, ideally on another disk or a synced drive.",
                folder=folder,
            )
        )
    return folder


def list_backups(folder: Path) -> list[tuple[datetime, Path]]:
    """Backups QuestionMe made in ``folder``, oldest first."""
    if not folder.is_dir():
        return []
    found: list[tuple[datetime, Path]] = []
    for path in folder.iterdir():
        match = _BACKUP_NAME.match(path.name)
        if match and path.is_file() and not path.is_symlink():
            stamp = datetime.strptime(match.group(1), _STAMP).replace(tzinfo=UTC)
            found.append((stamp, path))
    return sorted(found)


def last_backup(folder: Path) -> datetime | None:
    backups = list_backups(folder)
    return backups[-1][0] if backups else None


def is_due(settings: Settings, folder: Path, now: datetime | None = None) -> bool:
    last = last_backup(folder)
    now = now or utcnow()
    # A little slack so an hourly check does not skip a day because of seconds of drift.
    return last is None or now - last >= timedelta(hours=settings.backup.every_hours) - timedelta(
        minutes=5
    )


def run_backup(
    settings: Settings,
    *,
    to: Path | None = None,
    if_due: bool = False,
    base: Path | None = None,
    known_secrets: list[str] | None = None,
    now: datetime | None = None,
) -> BackupResult:
    """Write one backup (unless ``if_due`` and the last one is recent) and prune old ones."""
    folder = backup_folder(settings, to, base=base)
    now = (now or utcnow()).astimezone(UTC)
    if if_due and not is_due(settings, folder, now):
        last = last_backup(folder)
        when = last.astimezone().strftime("%Y-%m-%d %H:%M") if last else "-"
        return BackupResult(None, [], tr("last backup at {time} is recent enough", time=when))
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    dest = folder / f"{BACKUP_PREFIX}{now.strftime(_STAMP)}.zip"
    if dest.exists():
        return BackupResult(None, [], tr("{name} already exists", name=dest.name))
    export = write_archive(dest, base=base, kind="backup", known_secrets=known_secrets, now=now)
    pruned: list[Path] = []
    backups = list_backups(folder)
    for _, old in backups[: max(0, len(backups) - settings.backup.keep)]:
        old.unlink(missing_ok=True)
        pruned.append(old)
    return BackupResult(export, pruned)
