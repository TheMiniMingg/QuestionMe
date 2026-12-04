"""Data commands: ``export``, ``import``, ``backup``, ``bundle`` and ``costs``."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer


def register(app: typer.Typer) -> None:
    app.command("export")(export)
    app.command("import")(import_)
    app.command("bundle")(bundle)
    app.command("costs")(costs)
    backup_app = typer.Typer(
        help="Back up the data folder to a folder you choose, now or on a schedule.",
        no_args_is_help=True,
    )
    backup_app.command("run")(backup_run)
    backup_app.command("status")(backup_status)
    backup_app.command("schedule")(backup_schedule)
    backup_app.command("unschedule")(backup_unschedule)
    app.add_typer(backup_app, name="backup")


def _secret_store():  # indirection so tests can supply an in-memory keychain
    from questionme.config.secrets import SecretStore

    return SecretStore()


def _base() -> Path:
    from questionme.config.paths import UnsafeLocationError, data_dir

    try:
        return data_dir()
    except UnsafeLocationError as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(2) from exc


def _settings(base: Path):
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings(base)
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc


def _stamp() -> str:
    from questionme.schemas import utcnow

    return utcnow().strftime("%Y%m%dT%H%M%SZ")


# --------------------------------------------------------------------------------------
# export / import
# --------------------------------------------------------------------------------------


def export(
    path: Annotated[
        Path | None, typer.Argument(help="Zip file to write. Default: exports/ in the data folder.")
    ] = None,
    settings: Annotated[
        bool, typer.Option("--settings/--no-settings", help="Include settings.")
    ] = True,
) -> None:
    """Write every record, the settings (no secrets) and data files to one zip file."""
    from questionme.config.paths import UnsafeLocationError
    from questionme.data.archive import ArchiveError, write_archive

    base = _base()
    dest = path or base / "exports" / f"questionme-export-{_stamp()}.zip"
    try:
        result = write_archive(
            dest.expanduser(),
            base=base,
            include_settings=settings,
            known_secrets=_secret_store().known_values(),
        )
    except (ArchiveError, UnsafeLocationError) as exc:
        typer.echo(f"Export failed: {exc}", err=True)
        raise typer.Exit(1) from exc
    total = sum(result.counts.values())
    typer.echo(f"Exported {total} records and {result.files} files to {result.path}")
    if not result.settings:
        typer.echo("  settings not included")
    typer.echo("  keys are not in the export; they stay in your keychain or environment")


def import_(
    path: Annotated[Path, typer.Argument(help="An export or backup zip file.")],
    on_conflict: Annotated[
        str,
        typer.Option(
            "--on-conflict",
            help="keep-local: keep your copy and report it. fail: import nothing if any differ.",
        ),
    ] = "keep-local",
    replace_settings: Annotated[
        bool, typer.Option("--replace-settings", help="Replace your settings with the archive's.")
    ] = False,
    settings: Annotated[
        bool, typer.Option("--settings/--no-settings", help="Consider settings.")
    ] = True,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would change; write nothing.")
    ] = False,
) -> None:
    """Add an export or backup to this data folder. Never overwrites what is here."""
    from questionme.config.paths import UnsafeLocationError
    from questionme.config.settings import SettingsError
    from questionme.data.archive import ArchiveError, import_archive

    if on_conflict not in ("keep-local", "fail"):
        raise typer.BadParameter("--on-conflict must be keep-local or fail")
    base = _base()
    try:
        report = import_archive(
            path.expanduser(),
            base=base,
            on_conflict=on_conflict,  # type: ignore[arg-type]
            replace_settings=replace_settings,
            include_settings=settings,
            dry_run=dry_run,
            known_secrets=_secret_store().known_values(),
        )
    except (ArchiveError, UnsafeLocationError, SettingsError) as exc:
        typer.echo(f"Import failed: {exc}", err=True)
        raise typer.Exit(1) from exc
    verb = "Would add" if dry_run else "Added"
    typer.echo(f"{verb} {sum(report.added.values())} records and {report.files_added} files.")
    for table, n in report.added.items():
        if n:
            typer.echo(f"  {table}: +{n}")
    unchanged = sum(report.unchanged.values()) + report.files_unchanged
    if unchanged:
        typer.echo(f"  {unchanged} already here and identical")
    if report.conflicts:
        typer.echo(f"  {len(report.conflicts)} differ from your copy and were left as they are:")
        for table, ident in report.conflicts[:20]:
            typer.echo(f"    {table} {ident}")
        if len(report.conflicts) > 20:
            typer.echo(f"    ... and {len(report.conflicts) - 20} more")
    typer.echo(f"  settings: {report.settings}")


# --------------------------------------------------------------------------------------
# backup
# --------------------------------------------------------------------------------------


def backup_run(
    to: Annotated[
        Path | None, typer.Option("--to", help="Backup folder (default: from settings).")
    ] = None,
    if_due: Annotated[
        bool, typer.Option("--if-due", help="Only back up if the last one is old enough.")
    ] = False,
) -> None:
    """Write a backup now and remove the oldest beyond the number to keep."""
    from questionme.config.paths import UnsafeLocationError
    from questionme.data.archive import ArchiveError
    from questionme.data.backup import BackupError, run_backup

    base = _base()
    settings = _settings(base)
    try:
        result = run_backup(
            settings,
            to=to.expanduser() if to else None,
            if_due=if_due,
            base=base,
            known_secrets=_secret_store().known_values(),
        )
    except (BackupError, ArchiveError, UnsafeLocationError) as exc:
        typer.echo(f"Backup failed: {exc}", err=True)
        raise typer.Exit(1) from exc
    except OSError as exc:  # a file in the way, no permission, a full disk
        where = f" {exc.filename}" if exc.filename else ""
        typer.echo(f"Backup failed: cannot write to{where} ({exc.strerror or exc}).", err=True)
        raise typer.Exit(1) from exc
    if result.export is None:
        typer.echo(f"No backup needed: {result.skipped_reason}")
        return
    typer.echo(f"Backed up {sum(result.export.counts.values())} records to {result.export.path}")
    for old in result.pruned:
        typer.echo(f"  removed old backup {old.name}")


def backup_status() -> None:
    """Show the backup folder, the last backup and whether the schedule is installed."""
    from questionme.data import schedule
    from questionme.data.backup import backup_folder, is_due, list_backups

    base = _base()
    settings = _settings(base)
    try:
        folder = backup_folder(settings, base=base)
    except Exception as exc:  # unsafe or missing folder: report it, do not crash
        typer.echo(f"Backup folder: {exc}")
        folder = None
    if folder is not None:
        backups = list_backups(folder)
        typer.echo(f"Backup folder: {folder}")
        typer.echo(f"  backups kept: {len(backups)} of {settings.backup.keep}")
        if backups:
            typer.echo(f"  last backup: {backups[-1][0].isoformat()} ({backups[-1][1].name})")
        typer.echo(f"  due now: {'yes' if is_due(settings, folder) else 'no'}")
    typer.echo(f"  every {settings.backup.every_hours} hours when scheduled")
    job = schedule.installed()
    typer.echo(f"Schedule: {'installed at ' + str(job) if job else 'not installed'}")


def backup_schedule(
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show what would be installed.")
    ] = False,
) -> None:
    """Install an hourly check that backs up when a backup is due (launchd on macOS)."""
    from questionme.data import schedule
    from questionme.data.backup import backup_folder

    base = _base()
    settings = _settings(base)
    try:
        backup_folder(settings, base=base)
    except Exception as exc:
        typer.echo(f"Set a backup folder first: {exc}", err=True)
        raise typer.Exit(2) from exc
    result = schedule.install(dry_run=dry_run)
    for warning in result.warnings:
        typer.echo(f"Note: {warning}")
    for path in result.files:
        typer.echo(f"{'Would write' if dry_run else 'Wrote'} {path}")
    for cmd in result.commands:
        typer.echo(f"{'Would run' if dry_run else 'Ran'}: {' '.join(cmd)}")
    if result.failed:
        typer.echo(
            "Some commands failed: " + "; ".join(" ".join(c) for c in result.failed), err=True
        )
        raise typer.Exit(1)
    if not result.files and not dry_run:
        raise typer.Exit(1)


def backup_unschedule() -> None:
    """Remove the scheduled backup job."""
    from questionme.data import schedule

    result = schedule.uninstall()
    if result.files:
        for path in result.files:
            typer.echo(f"Removed {path}")
    else:
        typer.echo("No scheduled backup was installed.")


# --------------------------------------------------------------------------------------
# bundle / costs
# --------------------------------------------------------------------------------------


def bundle(
    review: Annotated[
        str | None, typer.Option("--review", help="Include the structure of this review.")
    ] = None,
    out: Annotated[Path | None, typer.Option("--out", help="Zip file to write.")] = None,
) -> None:
    """Package a redacted reproduction for a bug report (no keys, text or private values)."""
    from questionme.config.paths import UnsafeLocationError
    from questionme.data.bundle import BundleLeakError, write_bundle

    base = _base()
    settings = _settings(base)
    try:
        result = write_bundle(
            settings,
            out=out.expanduser() if out else None,
            review_id=review,
            base=base,
            secrets=_secret_store(),
        )
    except (BundleLeakError, UnsafeLocationError, ValueError) as exc:
        typer.echo(f"Bundle not written: {exc}", err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"Wrote {result.path}")
    typer.echo("Read bundle.json inside it before you share it.")


def costs(
    month: Annotated[
        str | None, typer.Option("--month", help="YYYY-MM (default: this month).")
    ] = None,
    all_time: Annotated[bool, typer.Option("--all", help="Every call ever recorded.")] = False,
    review: Annotated[
        str | None, typer.Option("--review", help="Only this review's calls.")
    ] = None,
    recent: Annotated[
        int, typer.Option("--recent", min=0, max=500, help="How many recent calls to list.")
    ] = 10,
) -> None:
    """Show model spend by model, and the most recent calls with their cost."""
    from datetime import UTC, datetime, timedelta

    from questionme.models.client import month_start
    from questionme.models.costs import spend_by_model, total
    from questionme.schemas import utcnow
    from questionme.store import Store

    base = _base()
    settings = _settings(base)
    since: datetime | None
    until: datetime | None = None
    if all_time or review:
        since = None
        label = "all time" if not review else f"review {review}"
    elif month:
        try:
            since = datetime.strptime(month, "%Y-%m").replace(tzinfo=UTC)
        except ValueError:
            raise typer.BadParameter("--month must look like 2026-12") from None
        until = (since.replace(day=28) + timedelta(days=4)).replace(day=1)
        label = month
    else:
        since = month_start(utcnow())
        label = f"{since:%Y-%m} so far"

    with Store.open(base) as store:
        lines = spend_by_model(store, since=since, until=until, review_id=review)
        typer.echo(f"Model spend, {label}: ${total(lines):.4f}")
        cap = settings.spend.monthly_usd
        if cap is not None and not (all_time or review or month):
            typer.echo(f"  monthly cap: ${cap}")
        for line in lines:
            est = f" ({line.estimated_calls} estimated)" if line.estimated_calls else ""
            typer.echo(
                f"  {line.provider}/{line.model}: {line.calls} calls, {line.input_tokens} in, "
                f"{line.output_tokens} out, ${line.cost_usd:.4f}{est}"
            )
        if recent:
            calls = (
                store.cost_records.find(
                    order_by="created_at", descending=True, limit=recent, review_id=review
                )
                if review
                else store.cost_records.find(order_by="created_at", descending=True, limit=recent)
            )
            if calls:
                typer.echo("Recent calls:")
            for c in calls:
                est = " (estimated price)" if c.cost_is_estimate else ""
                typer.echo(
                    f"  {c.created_at:%Y-%m-%d %H:%M} {c.provider}/{c.model} {c.purpose}: "
                    f"{c.input_tokens} in, {c.output_tokens} out, ${c.cost_usd:.6f}{est}"
                )
