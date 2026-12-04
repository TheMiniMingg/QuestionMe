"""``questionme trades``: compare your real trades with your plans (off until you turn it on).

``enable`` shows what a source would let QuestionMe read and asks before turning it on;
``disable`` turns it off; ``forget`` deletes what was read. ``import`` reads a broker export,
``sync`` pulls from the sources you turned on, and ``check`` compares the trades with your
plans, signals and journal and asks about the differences.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Annotated, Any

import typer

trades_app = typer.Typer(
    help="Compare your real trades with your plans. Off until you turn it on; read-only.",
    no_args_is_help=True,
)
plans_app = typer.Typer(
    help="Where plans, signals and journal notes come from.", no_args_is_help=True
)


def register(app: typer.Typer) -> None:
    trades_app.add_typer(plans_app, name="plans")
    app.add_typer(trades_app, name="trades")


def _fail(message: str, code: int = 1) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(code)


def _user() -> Any:
    from questionme.review.service import os_user
    from questionme.schemas import Actor

    return Actor.user(os_user())


# --------------------------------------------------------------------------------------
# Formats
# --------------------------------------------------------------------------------------


@trades_app.command("formats")
def formats_cmd() -> None:
    """Every export QuestionMe reads, and how to get it from your broker."""
    from questionme.brokers.importers import IMPORTERS

    for imp in IMPORTERS:
        typer.echo(f"{imp.name:20} {imp.title}")
        typer.echo(f"{'':20} How: {imp.how_to_export}")
        if imp.verified:
            typer.echo(f"{'':20} Checked against: {imp.verified}")
    typer.echo(
        "\nAPI sources (questionme trades enable --kind ...): webull_mcp, alpaca_api, ibkr_flex."
    )


@trades_app.command("mapping")
def mapping_cmd() -> None:
    """Print a mapping file to start from, for a broker without a built-in importer."""
    from questionme.brokers.importers.mapped import MAPPING_TEMPLATE

    typer.echo(MAPPING_TEMPLATE.strip("\n"))


# --------------------------------------------------------------------------------------
# On and off
# --------------------------------------------------------------------------------------


@trades_app.command("enable")
def enable_cmd(
    name: Annotated[str, typer.Argument(help="A short name for this source, such as webull.")],
    kind: Annotated[str, typer.Option(help="file, webull_mcp, alpaca_api or ibkr_flex.")] = "file",
    path: Annotated[
        Path | None, typer.Option(help="file: an export, or a folder of exports.")
    ] = None,
    importer: Annotated[str, typer.Option(help="file: the format (default: recognised).")] = "auto",
    mapping: Annotated[
        Path | None, typer.Option(help="file: a mapping TOML (any broker's CSV).")
    ] = None,
    account: Annotated[
        str | None, typer.Option(help="A label shown instead of a masked account number.")
    ] = None,
    tz: Annotated[str | None, typer.Option(help="Time zone for times written without one.")] = None,
    key_secret: Annotated[
        str | None,
        typer.Option(
            help="Name of the secret with the key or token (env var or keychain item; default "
            "WEBULL_APP_KEY, APCA_API_KEY_ID or IBKR_FLEX_TOKEN)."
        ),
    ] = None,
    secret_secret: Annotated[
        str | None,
        typer.Option(
            help="Name of the secret with the key's secret (default WEBULL_APP_SECRET or "
            "APCA_API_SECRET_KEY)."
        ),
    ] = None,
    paper: Annotated[
        bool, typer.Option("--paper/--live", help="alpaca_api: paper or live account.")
    ] = True,
    query_id: Annotated[str | None, typer.Option(help="ibkr_flex: the Flex Query id.")] = None,
    region: Annotated[str, typer.Option(help="webull_mcp: us, hk, jp, sg or th.")] = "us",
    account_id: Annotated[
        list[str] | None, typer.Option(help="webull_mcp: account ids to read (default: all).")
    ] = None,
    yes: Annotated[
        bool, typer.Option("--yes", help="Agree without being asked (you typed it).")
    ] = False,
) -> None:
    """Turn trade reading on for one source, after showing what it lets QuestionMe read."""
    from pydantic import ValidationError

    from questionme.brokers.service import enable_source
    from questionme.brokers.settings import (
        DEFAULT_SECRET_NAMES,
        SOURCE_KINDS,
        TradeSourceConfig,
        consent_text,
    )
    from questionme.schemas import utcnow

    if kind not in SOURCE_KINDS:
        _fail(f"--kind must be one of {', '.join(SOURCE_KINDS)}", 2)
    if kind in DEFAULT_SECRET_NAMES:
        default_key, default_secret = DEFAULT_SECRET_NAMES[kind]
        key_secret = key_secret or default_key
        secret_secret = secret_secret or default_secret
    if path is not None and not path.expanduser().exists():
        _fail(f"{path} does not exist", 2)
    try:
        source = TradeSourceConfig(
            name=name,
            kind=kind,  # type: ignore[arg-type]
            consented_at=utcnow(),
            account=account,
            tz=tz,
            path=path.expanduser().resolve() if path else None,
            importer=importer,
            mapping=mapping.expanduser().resolve() if mapping else None,
            key_secret=key_secret,
            secret_secret=secret_secret,
            paper=paper,
            query_id=query_id,
            region=region,
            account_ids=list(account_id or []),
        )
    except ValidationError as exc:
        _fail(f"Not turned on: {exc.errors()[0]['msg']}", 2)
        return
    typer.echo(consent_text(kind, path=str(source.path) if source.path else None))
    agreed = yes or typer.confirm("Turn it on?", default=False)
    if not agreed:
        typer.echo("Not turned on. Nothing was read.")
        raise typer.Exit(1)
    enable_source(source, agreed=True)
    typer.echo(f"Trade reading is on for {name} ({kind}).")
    _offer_secrets(source, interactive=not yes)
    if kind == "file":
        typer.echo("Read it now with `questionme trades sync`, then `questionme trades check`.")
    elif kind == "webull_mcp":
        typer.echo(
            f"Next, sign in once with `questionme trades webull-signin {name}` and approve it in "
            "the Webull app; then `questionme trades sync`."
        )


def _offer_secrets(source: Any, *, interactive: bool) -> None:
    """For an API source, ask for its key once (stored in the keychain) unless it is set."""
    import sys

    from questionme.brokers.service import default_secrets
    from questionme.brokers.settings import SECRET_LABELS
    from questionme.config.secrets import SecretError, SecretStore
    from questionme.privacy.redact import register_secret

    if source.kind not in SECRET_LABELS:
        return
    lookup = default_secrets()
    for secret_name, label in zip(
        (source.key_secret, source.secret_secret), SECRET_LABELS[source.kind], strict=True
    ):
        if not secret_name or not label:
            continue
        if lookup(secret_name):
            typer.echo(f"{label}: found ({secret_name}).")
            continue
        if not (interactive and sys.stdin.isatty()):
            typer.echo(
                f"{label}: not set. Set the environment variable {secret_name}, or run `questionme "
                "trades enable` again in a terminal to store it in the keychain."
            )
            continue
        value = typer.prompt(
            f"{label} (stored in the keychain as {secret_name})",
            hide_input=True,
            default="",
            show_default=False,
        )
        if not value.strip():
            typer.echo(f"{label}: not stored; set {secret_name} before `questionme trades sync`.")
            continue
        try:
            SecretStore().set_raw(secret_name, value.strip())
            register_secret(value.strip())
            typer.echo(f"{label}: stored in the keychain.")
        except SecretError as exc:
            typer.echo(f"{label} NOT stored: {exc}", err=True)


@trades_app.command("disable")
def disable_cmd(
    name: Annotated[
        str | None, typer.Argument(help="One source; leave out to turn all trade reading off.")
    ] = None,
    remove: Annotated[
        bool, typer.Option("--remove", help="Also remove the source's settings.")
    ] = False,
) -> None:
    """Turn trade reading off (all of it, or one source). Stored trades stay until `forget`."""
    from questionme.brokers.service import TradesDisabledError, disable, remove_source

    try:
        if remove and name:
            remove_source(name)
            typer.echo(f"Removed the source {name}.")
        else:
            disable(name)
            typer.echo(f"Turned off {name}." if name else "Trade reading is off; nothing is read.")
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
    typer.echo("Delete what was read with `questionme trades forget`.")


@trades_app.command("forget")
def forget_cmd(
    source: Annotated[str | None, typer.Option(help="Only this source's trades.")] = None,
    yes: Annotated[bool, typer.Option("--yes", help="Do not ask.")] = False,
) -> None:
    """Delete stored trades (all of them, or one source's). Questions already asked stay."""
    from questionme.brokers.service import forget

    what = f"the trades read from {source}" if source else "every trade QuestionMe has read"
    if not yes and not typer.confirm(f"Delete {what}?", default=False):
        raise typer.Exit(1)
    try:
        count = forget(source)
    except ValueError as exc:
        _fail(str(exc), 2)
        return
    typer.echo(f"Deleted {count} stored fill(s).")
    from questionme.brokers.service import load_trade_settings

    still_on = [s.name for s in load_trade_settings().active_sources() if source in (None, s.name)]
    if still_on:
        typer.echo(
            f"Still turned on: {', '.join(still_on)}, so the next sync reads them again. "
            "Turn them off with `questionme trades disable`."
        )


@trades_app.command("webull-signin")
def webull_signin_cmd(
    name: Annotated[str, typer.Argument(help="The webull_mcp source to sign in for.")],
) -> None:
    """Sign in to Webull once for a webull_mcp source (you approve it in the Webull app)."""
    import subprocess

    from questionme.brokers.adapters.webull_mcp import signin_command, token_dir
    from questionme.brokers.service import (
        TradesDisabledError,
        default_secrets,
        load_trade_settings,
        require_enabled,
    )
    from questionme.brokers.store import trades_dir

    trade = load_trade_settings()
    try:
        cfg = require_enabled(trade, name)
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
        return
    if cfg is None or cfg.kind != "webull_mcp":
        _fail(f"{name} is not a webull_mcp source.", 2)
        return
    lookup = default_secrets()
    key = lookup(cfg.key_secret) if cfg.key_secret else None
    secret = lookup(cfg.secret_secret) if cfg.secret_secret else None
    if not key or not secret:
        _fail(
            f"The Webull app key or secret is not set (secrets {cfg.key_secret!r} and "
            f"{cfg.secret_secret!r}): `questionme keys set` or an environment variable.",
            2,
        )
        return
    folder = token_dir(trades_dir(), name, create=True)
    argv, env = signin_command(
        key=key,
        secret=secret,
        region=cfg.region,
        token_dir=folder,
        command=cfg.command,
        args=cfg.args or None,
    )
    typer.echo(
        "Starting Webull's sign-in. When it asks, approve the request in the Webull app (it waits "
        "up to 5 minutes). The token is kept in QuestionMe's data folder."
    )
    try:
        code = subprocess.run(argv, env=env, cwd=folder, check=False).returncode  # noqa: S603
    except OSError as exc:
        _fail(f"Could not start {argv[0]}: {exc.strerror or exc}. Install uv (it provides uvx).", 2)
        return
    if code == 0:
        typer.echo(f"Signed in. Read your trades with `questionme trades sync --source {name}`.")
    raise typer.Exit(code)


@trades_app.command("status")
def status_cmd(
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Whether trade reading is on, each source, and how much is stored."""
    from questionme.brokers.service import load_trade_settings, status

    info = status(load_trade_settings())
    if as_json:
        typer.echo(json.dumps(info, indent=2))
        return
    typer.echo(f"Trade reading: {'on' if info['enabled'] else 'off'}")
    for s in info["sources"]:
        state = "on" if s["enabled"] else "off"
        typer.echo(
            f"  {s['name']} ({s['kind']}): {state}, {s['stored']} fill(s) stored, agreed "
            f"{s['consented_at'][:10]}"
        )
    for p in info["plans"]:
        typer.echo(f"  plans: {p['name']} ({p['kind']}): {'on' if p['enabled'] else 'off'}")
    typer.echo(
        f"Stored: {info['stored_fills']} fill(s)"
        + (f", {info['first'][:10]} to {info['last'][:10]}" if info["first"] else "")
    )


# --------------------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------------------


def _print_result(result: Any, added: int | None = None, already: int | None = None) -> None:
    typer.echo(
        f"Format: {result.importer}. {len(result.fills)} fill(s), {result.ignored} row(s) that are "
        f"not trades, {len(result.skipped)} row(s) skipped."
    )
    if result.first and result.last:
        typer.echo(f"From {result.first.date().isoformat()} to {result.last.date().isoformat()}.")
    for s in result.skipped[:10]:
        typer.echo(f"  skipped row {s.row}: {s.reason}")
    if len(result.skipped) > 10:
        typer.echo(f"  and {len(result.skipped) - 10} more skipped rows")
    for w in result.warnings:
        typer.echo(f"  note: {w}")
    if added is not None:
        typer.echo(f"Stored {added} new fill(s); {already} were already stored.")


@trades_app.command("import")
def import_cmd(
    file: Annotated[Path, typer.Argument(help="A broker export (CSV, XML, JSON, OFX/QFX).")],
    source: Annotated[str | None, typer.Option(help="The file source to store it under.")] = None,
    broker: Annotated[
        str | None, typer.Option(help="The format, when it is not recognised.")
    ] = None,
    mapping: Annotated[Path | None, typer.Option(help="A mapping TOML, for --dry-run.")] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Read and show; store nothing.")
    ] = False,
    show: Annotated[int, typer.Option(help="With --dry-run, list this many fills.")] = 10,
) -> None:
    """Read one broker export. With --dry-run it stores nothing (and works while trades are off)."""
    from questionme.brokers.importers import ImportFormatError, ImportOptions, import_file
    from questionme.brokers.service import TradesDisabledError, import_into

    try:
        if dry_run:
            options = ImportOptions()
            if mapping is not None:
                import tomllib

                options = ImportOptions(mapping=tomllib.loads(mapping.read_text(encoding="utf-8")))
            result = import_file(file, broker=broker or "auto", options=options)
            _print_result(result)
            for f in result.fills[:show]:
                typer.echo(
                    f"  {f.executed_at.isoformat()}  {f.describe()}"
                    + (f"  ({f.effect.value})" if f.effect.value != "unknown" else "")
                )
            typer.echo("Dry run: nothing was stored.")
            return
        if source is None:
            _fail("Name the source to store it under (--source), or use --dry-run.", 2)
            return
        result, added, already = import_into(source, file, broker=broker)
        _print_result(result, added, already)
    except (ImportFormatError, TradesDisabledError, OSError) as exc:
        _fail(str(exc), 2)


@trades_app.command("sync")
def sync_cmd(source: Annotated[str | None, typer.Option(help="Only this source.")] = None) -> None:
    """Read new trades from the sources you turned on (files re-read when they change)."""
    import asyncio

    from questionme.brokers.service import (
        TradesDisabledError,
        load_trade_settings,
        require_enabled,
        sync,
    )

    trade = load_trade_settings()
    try:
        require_enabled(trade, source)
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
    runs = asyncio.run(sync(trade=trade, only=source))
    if not runs:
        typer.echo("No source is turned on.")
    failed = False
    for r in runs:
        if r.error:
            failed = True
            typer.echo(f"{r.source}: could not read: {r.error}")
            continue
        typer.echo(
            f"{r.source}: {r.added} new fill(s), {r.already} already stored"
            + (f", {r.files} file(s) read" if r.files else "")
        )
        for w in r.warnings[:5]:
            typer.echo(f"  note: {w}")
    if failed:
        raise typer.Exit(1)


@trades_app.command("list")
def list_cmd(
    days: Annotated[int, typer.Option(help="Fills from this many days back.")] = 30,
    source: Annotated[str | None, typer.Option(help="Only this source.")] = None,
) -> None:
    """Stored fills, oldest first (only while trade reading is on)."""
    from questionme.brokers.service import TradesDisabledError, load_trade_settings, require_enabled
    from questionme.brokers.store import TradeStore
    from questionme.schemas import utcnow

    trade = load_trade_settings()
    try:
        require_enabled(trade, source)
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
    names = [source] if source else [s.name for s in trade.active_sources()]
    fills = TradeStore.open().fills(since=utcnow() - timedelta(days=days), sources=names)
    for f in fills:
        typer.echo(f"{f.executed_at.isoformat()}  {f.broker:9} {f.account or '':10} {f.describe()}")
    typer.echo(f"{len(fills)} fill(s).")


@trades_app.command("check")
def check_cmd(
    do_sync: Annotated[
        bool, typer.Option("--sync/--no-sync", help="Read new trades first.")
    ] = True,
) -> None:
    """Compare your trades with your plans, signals and journal, and ask about the differences."""
    import asyncio

    from questionme.brokers.service import (
        TradesDisabledError,
        check,
        load_trade_settings,
        require_enabled,
        sync,
    )
    from questionme.schedule.runner import default_source
    from questionme.store import Store

    trade = load_trade_settings()
    try:
        require_enabled(trade)
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
    if do_sync:
        for r in asyncio.run(sync(trade=trade)):
            if r.error:
                typer.echo(f"{r.source}: could not read: {r.error}")
    fetch, _ = default_source()
    with Store.open() as store:
        run = asyncio.run(check(store, fetch=fetch, requested_by=_user()))
    report = run.report
    for w in run.warnings:
        typer.echo(f"note: {w}")
    typer.echo(
        f"Checked {report.positions} position(s) from {run.fills} stored fill(s) against "
        f"{', '.join(run.plan_sources) or 'no plan sources'}."
    )
    if not report.asked:
        typer.echo(
            "No new questions."
            + (f" ({report.already_asked} asked before.)" if report.already_asked else "")
        )
    for q in report.asked:
        typer.echo(f"\n[{q.severity.value}] {q.text}\n  Why it matters: {q.why_it_matters}")
    if report.held:
        typer.echo(f"\n{report.held} more difference(s) will be asked in a later run.")
    if report.asked:
        typer.echo("\nAnswer them with `questionme open` or `questionme respond`.")


# --------------------------------------------------------------------------------------
# Plan sources
# --------------------------------------------------------------------------------------


@plans_app.command("add")
def plans_add(
    name: Annotated[str, typer.Argument(help="A short name, such as myplans.")],
    kind: Annotated[
        str, typer.Option(help="file, or an installed plan source such as mingstreet.")
    ] = "file",
    path: Annotated[Path | None, typer.Option(help="file: a TOML or JSON plans file.")] = None,
) -> None:
    """Add where plans come from (read only while trade reading is on)."""
    from pydantic import ValidationError

    from questionme.brokers.service import load_trade_settings, save_trade_settings
    from questionme.brokers.settings import PlanSourceConfig
    from questionme.schemas import utcnow

    if path is not None and not path.expanduser().is_file():
        _fail(f"{path} is not a file.", 2)
    trade = load_trade_settings()
    try:
        cfg = PlanSourceConfig(
            name=name, kind=kind, path=path.expanduser().resolve() if path else None
        )
    except ValidationError as exc:
        _fail(f"Not added: {exc.errors()[0]['msg']}", 2)
        return
    others = [p for p in trade.plans if p.name != name]
    save_trade_settings(
        trade.model_copy(update={"plans": [*others, cfg], "last_changed": utcnow()})
    )
    typer.echo(f"Plan source {name} ({kind}) added.")
    if not trade.enabled:
        typer.echo(
            "Trade reading is off, so it is not read until you run `questionme trades enable`."
        )


@plans_app.command("remove")
def plans_remove(name: Annotated[str, typer.Argument()]) -> None:
    """Remove a plan source."""
    from questionme.brokers.service import load_trade_settings, save_trade_settings

    trade = load_trade_settings()
    save_trade_settings(
        trade.model_copy(update={"plans": [p for p in trade.plans if p.name != name]})
    )
    typer.echo(f"Removed {name}.")


@plans_app.command("validate")
def plans_validate(
    file: Annotated[Path, typer.Argument(help="A TOML or JSON plans file.")],
) -> None:
    """Read a plans file and say what is in it (and what could not be read)."""
    from questionme.brokers.plans import PlanFileError, read_plans_file

    try:
        bundle = read_plans_file(file, source="check")
    except PlanFileError as exc:
        _fail(str(exc), 2)
        return
    typer.echo(
        f"{len(bundle.plans)} plan(s), {len(bundle.signals)} signal(s), {len(bundle.notes)} "
        "note(s)."
    )
    for w in bundle.warnings:
        typer.echo(f"  {w}")
    if bundle.warnings:
        raise typer.Exit(1)
