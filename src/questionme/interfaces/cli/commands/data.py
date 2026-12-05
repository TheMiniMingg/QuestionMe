"""Data commands: ``export``, ``import``, ``backup``, ``bundle``, ``costs`` and ``delete``."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from questionme.i18n import N_, item_sep, labelled, list_sep, tr


def register(app: typer.Typer) -> None:
    app.command("export")(export)
    app.command("import")(import_)
    app.command("bundle")(bundle)
    app.command("costs")(costs)
    app.command("delete")(delete)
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
        typer.echo(tr("Refused: {error}", error=exc), err=True)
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
        typer.echo(tr("Export failed: {error}", error=exc), err=True)
        raise typer.Exit(1) from exc
    total = sum(result.counts.values())
    typer.echo(
        tr(
            "Exported {records} records and {files} files to {path}",
            records=total,
            files=result.files,
            path=result.path,
        )
    )
    if not result.settings:
        typer.echo("  " + tr("settings not included"))
    typer.echo("  " + tr("keys are not in the export; they stay in your keychain or environment"))


#: Table names as shown by ``questionme delete`` (stored names stay English for scripts).
TABLE_NAMES = {
    "targets": N_("targets"),
    "snapshots": N_("snapshots"),
    "decisions": N_("decisions"),
    "reviews": N_("reviews"),
    "review_iterations": N_("review rounds"),
    "claims": N_("claims"),
    "evidence": N_("evidence"),
    "hypotheses": N_("hypotheses"),
    "findings": N_("findings"),
    "questions": N_("questions"),
    "responses": N_("your answers"),
    "problems": N_("problems you logged"),
    "deliveries": N_("deliveries"),
    "job_runs": N_("scheduled runs"),
    "proposals": N_("learning proposals"),
}


def delete(
    target: Annotated[
        str | None,
        typer.Option(
            "--target",
            help="A target's id or locator: delete it and everything recorded about it.",
        ),
    ] = None,
    everything: Annotated[
        bool,
        typer.Option(
            "--everything",
            help="Delete every record and file made from your sources (settings, keys, exam "
            "results and cost records stay).",
        ),
    ] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask before deleting.")] = False,
) -> None:
    """Delete what QuestionMe stored: one target and everything about it, or everything.

    Nothing is deleted until you confirm. Backups, exports and bundles you made are kept."""
    from questionme.data.delete import (
        EMPTIED_FOLDERS,
        KEPT_FOLDERS,
        apply,
        find_target,
        plan_everything,
        plan_target,
    )
    from questionme.store import Store

    if (target is None) == (not everything):
        typer.echo(tr("Give --target <id or locator>, or --everything."), err=True)
        raise typer.Exit(2)
    base = _base()
    with Store.open(base) as store:
        if everything:
            plan = plan_everything(store)
            what = tr("everything QuestionMe recorded from your sources")
        else:
            assert target is not None
            found = find_target(store, target)
            if found is None:
                typer.echo(
                    tr(
                        "No target {target} (`questionme reviews` shows reviews and their "
                        "targets; give the id or the exact locator).",
                        target=target,
                    ),
                    err=True,
                )
                raise typer.Exit(2)
            plan = plan_target(store, found.id)
            what = tr(
                "{name} ({locator}) and everything recorded about it",
                name=found.short_name,
                locator=found.locator,
            )
        rows = [f"{n} {tr(TABLE_NAMES.get(t, t))}" for t, n in plan.counts.items() if n]
        typer.echo(tr("This deletes {what}:", what=what))
        typer.echo("  " + (list_sep().join(rows) or tr("no records")))
        if plan.files:
            typer.echo(
                "  "
                + tr(
                    "{count} file(s): delivered digests, review logs and copies of what was read",
                    count=len(plan.files),
                )
            )
        for folder in plan.folders:
            if folder.name in EMPTIED_FOLDERS:
                typer.echo("  " + tr("what is in the folder {folder}", folder=folder))
            else:
                typer.echo("  " + tr("the folder {folder}", folder=folder))
        if plan.watched:
            typer.echo(
                "  "
                + tr(
                    "{count} of these target(s) are watched; deleting them stops the watch.",
                    count=plan.watched,
                )
            )
        if plan.trade_fills:
            typer.echo(
                "  "
                + tr(
                    "{count} broker trade(s) you imported (your broker sign-in stays; "
                    "`questionme trades forget` removes it)",
                    count=plan.trade_fills,
                )
            )
        if plan.kept_deliveries:
            typer.echo(
                "  "
                + tr(
                    "{count} delivered digest(s) also quote other targets and are kept "
                    "(`questionme delete --everything` removes them).",
                    count=plan.kept_deliveries,
                )
            )
        kept = [str(base / name) for name in KEPT_FOLDERS if (base / name).exists()]
        typer.echo(
            tr(
                "Kept: your settings and keys, exam results, cost records{folders}, and any "
                "backup you made.",
                folders=(", " + list_sep().join(kept)) if kept else "",
            )
        )
        if plan.empty:
            typer.echo(tr("Nothing to delete."))
            return
        if plan.active_reviews:
            typer.echo(
                tr(
                    "Not deleted: {count} review(s) of it are queued or running ({ids}). Wait "
                    "for them, or cancel each with `questionme reviews <id> --cancel`.",
                    count=len(plan.active_reviews),
                    ids=list_sep().join(plan.active_reviews[:5]),
                ),
                err=True,
            )
            raise typer.Exit(1)
        if not yes and not typer.confirm(tr("Delete it? This cannot be undone."), default=False):
            typer.echo(tr("Nothing deleted."))
            raise typer.Exit(1)
        removed = apply(store, plan)
    typer.echo(tr("Deleted {count} record(s).", count=removed))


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
        raise typer.BadParameter(tr("--on-conflict must be keep-local or fail"))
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
        typer.echo(tr("Import failed: {error}", error=exc), err=True)
        raise typer.Exit(1) from exc
    template = (
        N_("Would add {records} records and {files} files.")
        if dry_run
        else N_("Added {records} records and {files} files.")
    )
    typer.echo(tr(template, records=sum(report.added.values()), files=report.files_added))
    for table, n in report.added.items():
        if n:
            typer.echo(f"  {table}: +{n}")
    unchanged = sum(report.unchanged.values()) + report.files_unchanged
    if unchanged:
        typer.echo("  " + tr("{count} already here and identical", count=unchanged))
    if report.conflicts:
        typer.echo(
            "  "
            + tr(
                "{count} differ from your copy and were left as they are:",
                count=len(report.conflicts),
            )
        )
        for table, ident in report.conflicts[:20]:
            typer.echo(f"    {table} {ident}")
        if len(report.conflicts) > 20:
            typer.echo("    " + tr("... and {count} more", count=len(report.conflicts) - 20))
    typer.echo("  " + labelled(tr("settings"), tr(report.settings)))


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
        typer.echo(tr("Backup failed: {error}", error=exc), err=True)
        raise typer.Exit(1) from exc
    except OSError as exc:  # a file in the way, no permission, a full disk
        typer.echo(
            tr(
                "Backup failed: cannot write to {path} ({error}).",
                path=exc.filename or "-",
                error=exc.strerror or exc,
            ),
            err=True,
        )
        raise typer.Exit(1) from exc
    if result.export is None:
        typer.echo(tr("No backup needed: {why}", why=tr(result.skipped_reason or "")))
        return
    typer.echo(
        tr(
            "Backed up {records} records to {path}",
            records=sum(result.export.counts.values()),
            path=result.export.path,
        )
    )
    for old in result.pruned:
        typer.echo("  " + tr("removed old backup {name}", name=old.name))


def backup_status() -> None:
    """Show the backup folder, the last backup and whether the schedule is installed."""
    from questionme.data import schedule
    from questionme.data.backup import backup_folder, is_due, list_backups

    base = _base()
    settings = _settings(base)
    try:
        folder = backup_folder(settings, base=base)
    except Exception as exc:  # unsafe or missing folder: report it, do not crash
        typer.echo(str(exc))  # it names the folder, or says none is set
        folder = None
    if folder is not None:
        backups = list_backups(folder)
        typer.echo(tr("Backup folder: {path}", path=folder))
        typer.echo(
            "  "
            + tr("backups kept: {count} of {keep}", count=len(backups), keep=settings.backup.keep)
        )
        if backups:
            typer.echo(
                "  "
                + tr(
                    "last backup: {time} ({name})",
                    time=backups[-1][0].astimezone().strftime("%Y-%m-%d %H:%M"),
                    name=backups[-1][1].name,
                )
            )
        typer.echo(
            "  " + labelled(tr("due now"), tr("yes") if is_due(settings, folder) else tr("no"))
        )
    typer.echo("  " + tr("every {hours} hours when scheduled", hours=settings.backup.every_hours))
    job = schedule.installed()
    typer.echo(
        tr("Schedule: installed at {path}", path=job) if job else tr("Schedule: not installed")
    )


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
        typer.echo(tr("Set a backup folder first: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc
    result = schedule.install(dry_run=dry_run)
    for warning in result.warnings:
        typer.echo(tr("Note: {text}", text=warning))
    for path in result.files:
        typer.echo(
            tr("Would write {path}", path=path) if dry_run else tr("Wrote {path}", path=path)
        )
    for cmd in result.commands:
        shown = " ".join(cmd)
        typer.echo(
            tr("Would run: {command}", command=shown)
            if dry_run
            else tr("Ran: {command}", command=shown)
        )
    if result.failed:
        typer.echo(
            tr(
                "Some commands failed: {commands}",
                commands=item_sep().join(" ".join(c) for c in result.failed),
            ),
            err=True,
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
            typer.echo(tr("Removed {paths}", paths=path))
    else:
        typer.echo(tr("No scheduled backup was installed."))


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
        typer.echo(tr("Bundle not written: {error}", error=exc), err=True)
        raise typer.Exit(1) from exc
    typer.echo(tr("Wrote {path}", path=result.path))
    typer.echo(tr("Read bundle.json inside it before you share it."))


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
    from questionme.models.costs import spend_by_model, spend_by_purpose, total
    from questionme.schemas import utcnow
    from questionme.store import Store

    base = _base()
    settings = _settings(base)
    since: datetime | None
    until: datetime | None = None
    if all_time or review:
        since = None
        label = tr("all time") if not review else tr("review {id}", id=review)
    elif month:
        try:
            since = datetime.strptime(month, "%Y-%m").replace(tzinfo=UTC)
        except ValueError:
            raise typer.BadParameter(tr("--month must look like 2026-12")) from None
        until = (since.replace(day=28) + timedelta(days=4)).replace(day=1)
        label = month
    else:
        since = month_start(utcnow())
        label = tr("{month} so far", month=f"{since:%Y-%m}")

    with Store.open(base) as store:
        lines = spend_by_model(store, since=since, until=until, review_id=review)
        typer.echo(tr("Model spend, {period}: {usd}", period=label, usd=f"${total(lines):.4f}"))
        cap = settings.spend.monthly_usd
        if cap is not None and not (all_time or review or month):
            typer.echo("  " + tr("monthly cap: {usd}", usd=f"${cap}"))
        for line in lines:
            est = (
                tr(" ({count} estimated)", count=line.estimated_calls)
                if line.estimated_calls
                else ""
            )
            typer.echo(
                f"  {line.provider}/{line.model}: "
                + tr(
                    "{calls} calls, {input} in, {output} out, {usd}",
                    calls=line.calls,
                    input=line.input_tokens,
                    output=line.output_tokens,
                    usd=f"${line.cost_usd:.4f}",
                )
                + est
            )
        steps = spend_by_purpose(store, since=since, until=until, review_id=review)
        if len(steps) > 1:
            typer.echo(
                "  "
                + tr(
                    "by step: {steps} (`questionme models` gives a step a cheaper model)",
                    steps=list_sep().join(f"{p.purpose} ${p.cost_usd:.4f}" for p in steps.values()),
                )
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
                typer.echo(tr("Recent calls:"))
            for c in calls:
                est = tr(" (estimated price)") if c.cost_is_estimate else ""
                typer.echo(
                    f"  {c.created_at:%Y-%m-%d %H:%M} {c.provider}/{c.model} {c.purpose}: "
                    + tr(
                        "{input} in, {output} out, {usd}",
                        input=c.input_tokens,
                        output=c.output_tokens,
                        usd=f"${c.cost_usd:.6f}",
                    )
                    + est
                )
