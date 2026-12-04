"""Export, import, backup and schedule: round trips and refusals."""

from __future__ import annotations

import hashlib
import json
import plistlib
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from questionme.config.paths import UnsafeLocationError
from questionme.config.settings import (
    BackupSettings,
    ModelChoice,
    ProviderKind,
    Settings,
    load_settings,
    save_settings,
)
from questionme.data import schedule
from questionme.data.archive import (
    ArchiveError,
    ImportConflictError,
    import_archive,
    read_archive,
    write_archive,
)
from questionme.data.backup import BackupError, is_due, list_backups, run_backup
from questionme.store import Store

from factories import one_of_each, target


def _fill(base: Path) -> None:
    with Store.open(base) as store:
        for record in one_of_each():
            store.repository(type(record)).add(record)
    save_settings(
        Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")), base
    )
    (base / "snapshots").mkdir()
    (base / "snapshots" / "blob.json").write_text('{"fake": true}')


def _all(base: Path) -> dict[str, list[str]]:
    with Store.open(base) as store:
        return {
            repo.spec.table: sorted(r.model_dump_json() for r in repo.iter_all())
            for repo in store.repositories()
        }


def test_export_import_round_trip(tmp_path: Path) -> None:
    src, dst = tmp_path / "a", tmp_path / "b"
    _fill(src)
    result = write_archive(tmp_path / "out" / "x.zip", base=src)
    assert sum(result.counts.values()) == len(one_of_each())
    assert result.files == 1
    assert result.settings

    report = import_archive(result.path, base=dst)
    assert report.total_added == len(one_of_each()) + 1
    assert report.settings == "imported"
    assert _all(dst) == _all(src)
    assert load_settings(dst) == load_settings(src)
    assert (dst / "snapshots" / "blob.json").read_text() == '{"fake": true}'

    # Importing again changes nothing.
    again = import_archive(result.path, base=dst)
    assert again.total_added == 0
    assert sum(again.unchanged.values()) == len(one_of_each())
    assert again.files_unchanged == 1
    assert again.settings == "kept local settings"


def test_archive_never_contains_the_database_file_or_secrets(tmp_path: Path) -> None:
    src = tmp_path / "a"
    _fill(src)
    result = write_archive(tmp_path / "x.zip", base=src, known_secrets=["fake-secret-value-123"])
    with zipfile.ZipFile(result.path) as zf:
        names = zf.namelist()
        blob = b"".join(zf.read(n) for n in names)
    assert not any(n.endswith(".db") or "-wal" in n for n in names)
    assert b"fake-secret-value-123" not in blob


def test_broker_trades_and_sign_in_stay_in_the_data_folder(tmp_path: Path) -> None:
    """Roadmap coverage audit, round 2: exports and backups copied ``trades/`` whole,
    the broker sign-in token included, so a backup folder synced to the cloud held it and
    ``questionme trades forget`` left copies behind."""
    src, dst = tmp_path / "a", tmp_path / "b"
    _fill(src)
    token = src / "trades" / "webull-token" / "webull"
    token.mkdir(parents=True)
    (token / "token.json").write_text('{"access_token": "FAKE-SIGN-IN-TOKEN"}')
    (src / "trades" / "trades.db").write_bytes(b"FAKE trades")
    (src / "sandbox" / "run-1").mkdir(parents=True)
    (src / "sandbox" / "run-1" / "main.py").write_text("print('FAKE')")
    result = write_archive(tmp_path / "x.zip", base=src)
    with zipfile.ZipFile(result.path) as zf:
        names = zf.namelist()
        blob = b"".join(zf.read(n) for n in names)
    assert not [n for n in names if "trades" in n or "sandbox" in n]
    assert b"FAKE-SIGN-IN-TOKEN" not in blob
    assert b"FAKE trades" not in blob

    # An archive made before they were left out is still restored, without them.
    old = tmp_path / "old.zip"
    with zipfile.ZipFile(result.path) as zf, zipfile.ZipFile(old, "w") as out:
        manifest = json.loads(zf.read("manifest.json"))
        for name in zf.namelist():
            if name != "manifest.json":
                out.writestr(name, zf.read(name))
        member = b'{"access_token": "FAKE-SIGN-IN-TOKEN"}'
        rel = "trades/webull-token/webull/token.json"
        out.writestr(f"files/{rel}", member)
        manifest["files"][rel] = hashlib.sha256(member).hexdigest()
        out.writestr("manifest.json", json.dumps(manifest))
    report = import_archive(old, base=dst)
    assert report.total_added
    assert not (dst / "trades").exists()


def test_conflicts_keep_the_local_copy_or_stop_everything(tmp_path: Path) -> None:
    src, dst = tmp_path / "a", tmp_path / "b"
    t = target()
    with Store.open(src) as store:
        store.targets.add(t)
    archive = write_archive(tmp_path / "x.zip", base=src).path
    with Store.open(dst) as store:
        store.targets.add(t.model_copy(update={"name": "changed locally"}))

    report = import_archive(archive, base=dst)
    assert report.conflicts == [("targets", t.id)]
    with Store.open(dst) as store:
        assert store.targets.require(t.id).name == "changed locally"

    with pytest.raises(ImportConflictError):
        import_archive(archive, base=dst, on_conflict="fail")


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    src, dst = tmp_path / "a", tmp_path / "b"
    _fill(src)
    archive = write_archive(tmp_path / "x.zip", base=src).path
    report = import_archive(archive, base=dst, dry_run=True)
    assert report.total_added == len(one_of_each()) + 1
    assert all(v == [] for v in _all(dst).values())
    assert not (dst / "snapshots").exists()
    assert not (dst / "settings.json").exists()


def test_damaged_or_hostile_archives_are_refused(tmp_path: Path) -> None:
    src = tmp_path / "a"
    _fill(src)
    good = write_archive(tmp_path / "x.zip", base=src).path

    damaged = tmp_path / "damaged.zip"
    with zipfile.ZipFile(good) as zin, zipfile.ZipFile(damaged, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info)
            if info.filename == "records/targets.jsonl":
                data = data.replace(b"fake", b"FAKE")
            zout.writestr(info, data)
    with pytest.raises(ArchiveError, match="damaged"):
        read_archive(damaged)

    slip = tmp_path / "slip.zip"
    with zipfile.ZipFile(slip, "w") as zf:
        zf.writestr("../evil.txt", "x")
        zf.writestr("manifest.json", "{}")
    with pytest.raises(ArchiveError, match="unsafe"):
        read_archive(slip)

    sneaky = tmp_path / "sneaky.zip"
    manifest = {
        "format": "questionme-archive",
        "format_version": 1,
        "schema_version": 1,
        "tables": {},
        "files": {"questionme.db": "0" * 64},
    }
    with zipfile.ZipFile(sneaky, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("files/questionme.db", "x")
    with pytest.raises(ArchiveError):
        read_archive(sneaky)

    with pytest.raises(ArchiveError, match="not a QuestionMe archive"):
        read_archive(tmp_path / "out-missing.zip")


def test_export_refuses_a_destination_inside_git(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(UnsafeLocationError):
        write_archive(repo / "export.zip", base=tmp_path / "data")


def test_invalid_archive_settings_do_not_block_the_records(tmp_path: Path) -> None:
    src, dst = tmp_path / "a", tmp_path / "b"
    _fill(src)
    archive = write_archive(tmp_path / "x.zip", base=src).path
    # Rewrite the settings inside the archive to point backups into a git repo here.
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    bad = json.loads(Settings().model_dump_json())
    bad["backup"]["folder"] = str(repo / "backups")
    rewritten = tmp_path / "rewritten.zip"
    import hashlib

    data = json.dumps(bad).encode()
    with zipfile.ZipFile(archive) as zin, zipfile.ZipFile(rewritten, "w") as zout:
        manifest = json.loads(zin.read("manifest.json"))
        manifest["settings"]["sha256"] = hashlib.sha256(data).hexdigest()
        for info in zin.infolist():
            if info.filename == "settings.json":
                zout.writestr("settings.json", data)
            elif info.filename == "manifest.json":
                zout.writestr("manifest.json", json.dumps(manifest))
            else:
                zout.writestr(info, zin.read(info))
    report = import_archive(rewritten, base=dst)
    assert report.settings.startswith("skipped")
    assert sum(report.added.values()) == len(one_of_each())


# -- backup -------------------------------------------------------------------------------


def test_backup_runs_prunes_and_restores(tmp_path: Path) -> None:
    base = tmp_path / "data"
    _fill(base)
    folder = tmp_path / "backups"
    settings = Settings(backup=BackupSettings(folder=folder, keep=2, every_hours=24))
    start = datetime(2026, 12, 1, tzinfo=UTC)
    for day in range(3):
        run_backup(settings, base=base, now=start + timedelta(days=day))
    backups = list_backups(folder)
    assert [b[0].day for b in backups] == [2, 3]  # the oldest was pruned

    (folder / "unrelated.zip").write_text("keep me")
    run_backup(settings, base=base, now=start + timedelta(days=4))
    assert (folder / "unrelated.zip").exists()

    restored = tmp_path / "restored"
    import_archive(list_backups(folder)[-1][1], base=restored)
    assert _all(restored) == _all(base)


def test_backup_if_due(tmp_path: Path) -> None:
    base = tmp_path / "data"
    _fill(base)
    folder = tmp_path / "backups"
    settings = Settings(backup=BackupSettings(folder=folder, every_hours=24))
    now = datetime(2026, 12, 3, 12, tzinfo=UTC)
    assert is_due(settings, folder, now)
    run_backup(settings, base=base, now=now)
    skipped = run_backup(settings, base=base, now=now + timedelta(hours=2), if_due=True)
    assert skipped.export is None
    done = run_backup(settings, base=base, now=now + timedelta(hours=24), if_due=True)
    assert done.export is not None


def test_backup_refuses_bad_folders(tmp_path: Path) -> None:
    base = tmp_path / "data"
    base.mkdir()
    with pytest.raises(BackupError, match="No backup folder"):
        run_backup(Settings(), base=base)
    with pytest.raises(BackupError, match="inside the data folder"):
        run_backup(Settings(), base=base, to=base / "backups")
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(UnsafeLocationError):
        run_backup(Settings(), base=base, to=repo / "b")


# -- schedule -----------------------------------------------------------------------------


def test_macos_schedule_writes_a_launch_agent(tmp_path: Path, isolated_data_dir: Path) -> None:
    ran: list[list[str]] = []
    result = schedule.install(
        home=tmp_path, platform="darwin", runner=lambda a: ran.append(list(a)) or 0
    )
    plist_path = tmp_path / "Library" / "LaunchAgents" / f"{schedule.LABEL}.plist"
    assert result.files == [plist_path]
    plist = plistlib.loads(plist_path.read_bytes())
    assert plist["ProgramArguments"][-3:] == ["backup", "run", "--if-due"]
    assert plist["EnvironmentVariables"]["QUESTIONME_DATA_DIR"] == str(isolated_data_dir.resolve())
    assert plist["StartInterval"] == 3600
    assert ran[-1][:2] == ["launchctl", "bootstrap"]
    assert schedule.installed(home=tmp_path, platform="darwin") == plist_path

    schedule.uninstall(home=tmp_path, platform="darwin", runner=lambda a: 0)
    assert not plist_path.exists()


def test_linux_schedule_writes_a_persistent_timer(tmp_path: Path) -> None:
    result = schedule.install(home=tmp_path, platform="linux", runner=lambda a: 0)
    timer = tmp_path / ".config" / "systemd" / "user" / "questionme-backup.timer"
    assert timer in result.files
    assert "Persistent=true" in timer.read_text()
    service = (timer.parent / "questionme-backup.service").read_text()
    assert "backup run --if-due" in service


def test_dry_run_schedule_writes_nothing(tmp_path: Path) -> None:
    result = schedule.install(home=tmp_path, platform="darwin", runner=lambda a: 1, dry_run=True)
    assert result.files
    assert not result.files[0].exists()
    assert result.failed == []


def test_linux_schedule_escapes_systemd_specifiers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    odd = tmp_path / '100%data "x"'
    monkeypatch.setenv("QUESTIONME_DATA_DIR", str(odd))
    schedule.install(home=tmp_path, platform="linux", runner=lambda a: 0)
    service = (tmp_path / ".config" / "systemd" / "user" / "questionme-backup.service").read_text()
    env_line = next(line for line in service.splitlines() if line.startswith("Environment="))
    assert "100%%data" in env_line
    assert '\\"x\\"' in env_line
