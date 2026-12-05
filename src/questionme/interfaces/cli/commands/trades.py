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

from questionme.i18n import labelled, list_sep, term, tr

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


#: How a dry run marks a fill the export says opens or closes a position.
_EFFECTS = {"open": lambda: tr("open"), "close": lambda: tr("close")}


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
        typer.echo(f"{imp.name:20} {tr(imp.title)}")
        typer.echo(f"{'':20} " + labelled(tr("How"), tr(imp.how_to_export)))
        if imp.verified:
            typer.echo(f"{'':20} " + labelled(tr("Checked against"), tr(imp.verified)))
    typer.echo(
        "\n"
        + tr(
            "API sources (`questionme trades enable --kind ...`): {kinds}.",
            kinds="webull_mcp, alpaca_api, ibkr_flex",
        )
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
    kind: Annotated[
        str | None,
        typer.Option(
            help="file, webull_mcp, alpaca_api or ibkr_flex (default file, or the kind the "
            "source already has)."
        ),
    ] = None,
    path: Annotated[
        Path | None, typer.Option(help="file: an export, or a folder of exports.")
    ] = None,
    importer: Annotated[
        str | None, typer.Option(help="file: the format (default: recognised).")
    ] = None,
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
        bool | None,
        typer.Option(
            "--paper/--live",
            help="alpaca_api: the paper or live account (default paper). webull_mcp: paper "
            "trading keys, read in Webull's test environment, or live keys (default live).",
        ),
    ] = None,
    query_id: Annotated[str | None, typer.Option(help="ibkr_flex: the Flex Query id.")] = None,
    region: Annotated[
        str | None, typer.Option(help="webull_mcp: us, hk, jp, sg or th (default us).")
    ] = None,
    account_id: Annotated[
        list[str] | None, typer.Option(help="webull_mcp: account ids to read (default: all).")
    ] = None,
    yes: Annotated[
        bool, typer.Option("--yes", help="Agree without being asked (you typed it).")
    ] = False,
) -> None:
    """Turn trade reading on for one source, after showing what it lets QuestionMe read.
    Run again for a source you have, it changes only what you pass (``--paper``, say)."""
    from pydantic import ValidationError

    from questionme.brokers.service import enable_source, load_trade_settings
    from questionme.brokers.settings import (
        DEFAULT_SECRET_NAMES,
        SOURCE_KINDS,
        TradeSourceConfig,
        consent_text,
    )
    from questionme.schemas import utcnow

    # A source you already have, of the same kind, keeps what you do not pass: turning
    # Paper on is `enable webull --paper`, and its region, accounts and key names stay.
    before = load_trade_settings().source(name)
    kind = kind or (before.kind if before is not None else "file")
    if kind not in SOURCE_KINDS:
        _fail(tr("--kind must be one of {kinds}", kinds=", ".join(SOURCE_KINDS)), 2)
    kept = before.model_dump() if before is not None and before.kind == kind else {}
    if kind in DEFAULT_SECRET_NAMES:
        default_key, default_secret = DEFAULT_SECRET_NAMES[kind]
        key_secret = key_secret or kept.get("key_secret") or default_key
        secret_secret = secret_secret or kept.get("secret_secret") or default_secret
    if path is not None and not path.expanduser().exists():
        _fail(tr("{path} does not exist", path=path), 2)
    passed: dict[str, Any] = {
        "account": account,
        "tz": tz,
        "path": path.expanduser().resolve() if path else None,
        "importer": importer,
        "mapping": mapping.expanduser().resolve() if mapping else None,
        "key_secret": key_secret,
        "secret_secret": secret_secret,
        "query_id": query_id,
        "region": region,
        "account_ids": list(account_id) if account_id else None,
    }
    if paper is not None:
        # One switch, two fields: Alpaca's paper account, Webull's paper trading keys.
        passed["paper"] = paper
        passed["webull_paper"] = kind == "webull_mcp" and paper
    try:
        source = TradeSourceConfig.model_validate(
            {
                **kept,
                **{k: v for k, v in passed.items() if v is not None},
                "name": name,
                "kind": kind,
                "enabled": True,
                "consented_at": utcnow(),
            }
        )
    except ValidationError as exc:
        _fail(tr("Not turned on: {reason}", reason=exc.errors()[0]["msg"]), 2)
        return
    typer.echo(consent_text(kind, path=str(source.path) if source.path else None))
    agreed = yes or typer.confirm(tr("Turn it on?"), default=False)
    if not agreed:
        typer.echo(tr("Not turned on. Nothing was read."))
        raise typer.Exit(1)
    enable_source(source, agreed=True)
    typer.echo(tr("Trade reading is on for {name} ({kind}).", name=name, kind=kind))
    _offer_secrets(source, interactive=not yes)
    if kind == "file":
        typer.echo(tr("Read it now with `questionme trades sync`, then `questionme trades check`."))
    elif kind == "webull_mcp" and source.webull_paper:
        typer.echo(
            tr(
                "Paper trading keys: next, sign in once with `questionme trades webull-signin "
                "{name}` (no approval in the Webull app is needed); then `questionme trades sync`.",
                name=name,
            )
        )
    elif kind == "webull_mcp":
        typer.echo(
            tr(
                "Next, sign in once with `questionme trades webull-signin {name}` and approve it "
                "in the Webull app; then `questionme trades sync`.",
                name=name,
            )
        )


def _offer_secrets(source: Any, *, interactive: bool, replace: bool = False) -> None:
    """For an API source, ask for its key once (stored in the keychain) unless it is set;
    with ``replace``, ask even then (a key typed wrong, or a new one)."""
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
        label = tr(label)
        if lookup(secret_name) and not replace:
            typer.echo(labelled(label, tr("found ({name}).", name=secret_name)))
            continue
        if not (interactive and sys.stdin.isatty()):
            typer.echo(
                labelled(
                    label,
                    tr(
                        "not set. Set the environment variable {name}, or run `questionme trades "
                        "enable` again in a terminal to store it in the keychain.",
                        name=secret_name,
                    ),
                )
            )
            continue
        value = typer.prompt(
            tr("{label} (stored in the keychain as {name})", label=label, name=secret_name),
            hide_input=True,
            default="",
            show_default=False,
        )
        if not value.strip():
            if replace and lookup(secret_name):
                typer.echo(labelled(label, tr("kept the stored one.")))
                continue
            typer.echo(
                labelled(
                    label,
                    tr("not stored; set {name} before `questionme trades sync`.", name=secret_name),
                )
            )
            continue
        try:
            SecretStore().set_raw(secret_name, value.strip())
            register_secret(value.strip())
            typer.echo(labelled(label, tr("stored in the keychain.")))
        except SecretError as exc:
            typer.echo(tr("{label} NOT stored: {error}", label=label, error=exc), err=True)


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
            typer.echo(tr("Removed the source {name}.", name=name))
        else:
            disable(name)
            typer.echo(
                tr("Turned off {name}.", name=name)
                if name
                else tr("Trade reading is off; nothing is read.")
            )
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
    typer.echo(tr("Delete what was read with `questionme trades forget`."))


@trades_app.command("forget")
def forget_cmd(
    source: Annotated[str | None, typer.Option(help="Only this source's trades.")] = None,
    yes: Annotated[bool, typer.Option("--yes", help="Do not ask.")] = False,
) -> None:
    """Delete stored trades (all of them, or one source's). Questions already asked stay."""
    from questionme.brokers.service import forget

    ask = (
        tr("Delete the trades read from {source}?", source=source)
        if source
        else tr("Delete every trade QuestionMe has read?")
    )
    if not yes and not typer.confirm(ask, default=False):
        raise typer.Exit(1)
    try:
        count = forget(source)
    except ValueError as exc:
        _fail(str(exc), 2)
        return
    typer.echo(tr("Deleted {count} stored fill(s).", count=count))
    from questionme.brokers.service import backups_with_trade_details

    folder, older = backups_with_trade_details()
    if older:
        typer.echo(
            tr(
                "{count} earlier backup(s) in {folder} still hold the fills of earlier trade "
                "checks (backups now leave them out; `forget` cannot reach into old ones). "
                "Delete them if no copy may remain: {names}",
                count=len(older),
                folder=folder,
                names=list_sep().join(p.name for p in older[:5])
                + (list_sep() + "..." if len(older) > 5 else ""),
            )
        )
    from questionme.brokers.service import load_trade_settings

    still_on = [s.name for s in load_trade_settings().active_sources() if source in (None, s.name)]
    if still_on:
        typer.echo(
            tr(
                "Still turned on: {names}, so the next sync reads them again. Turn them off with "
                "`questionme trades disable`.",
                names=list_sep().join(still_on),
            )
        )


@trades_app.command("webull-signin")
def webull_signin_cmd(
    name: Annotated[
        str | None,
        typer.Argument(help="The webull_mcp source to sign in for (needed if you have several)."),
    ] = None,
) -> None:
    """Sign in to Webull once for a webull_mcp source (you approve it in the Webull app)."""
    import subprocess

    from questionme.brokers.adapters.webull_mcp import (
        signin_command,
        signin_failure_hint,
        token_dir,
    )
    from questionme.brokers.service import (
        TradesDisabledError,
        default_secrets,
        load_trade_settings,
        require_enabled,
    )
    from questionme.brokers.store import trades_dir

    trade = load_trade_settings()
    if name is None:
        # The app's "Sign in to Webull" names no source: the one there is.
        webull = [s.name for s in trade.sources if s.kind == "webull_mcp"]
        if len(webull) != 1:
            _fail(
                tr("Add a webull_mcp source first.")
                if not webull
                else tr(
                    "Name the Webull source to sign in for: {names}.",
                    names=list_sep().join(webull),
                ),
                2,
            )
            return
        name = webull[0]
    try:
        cfg = require_enabled(trade, name)
    except TradesDisabledError as exc:
        _fail(str(exc), 2)
        return
    if cfg is None or cfg.kind != "webull_mcp":
        _fail(tr("{name} is not a webull_mcp source.", name=name), 2)
        return
    lookup = default_secrets()
    key = lookup(cfg.key_secret) if cfg.key_secret else None
    secret = lookup(cfg.secret_secret) if cfg.secret_secret else None
    if not key or not secret:
        _fail(
            tr(
                "The Webull app key or secret is not set (secrets {key} and {secret}). Run "
                "`questionme trades enable {name} --kind webull_mcp` again in a terminal to "
                "store them in the keychain, or set them as environment variables.",
                key=repr(cfg.key_secret),
                secret=repr(cfg.secret_secret),
                name=name,
            ),
            2,
        )
        return
    folder = token_dir(trades_dir(), name, create=True, paper=cfg.webull_paper)
    argv, env = signin_command(
        key=key,
        secret=secret,
        region=cfg.region,
        token_dir=folder,
        command=cfg.command,
        args=cfg.args or None,
        paper=cfg.webull_paper,
    )
    if cfg.webull_paper:
        typer.echo(
            tr(
                "Starting Webull's sign-in with your paper trading key, in Webull's test "
                "environment: it needs no approval in the Webull app. The token is kept in "
                "QuestionMe's data folder."
            )
        )
    else:
        typer.echo(
            tr(
                "Starting Webull's sign-in. When it asks, approve the request in the Webull app "
                "(it waits up to {minutes} minutes). The token is kept in QuestionMe's data "
                "folder.",
                minutes=5,
            )
        )
    said: list[str] = []
    try:
        # What it prints is shown as it comes and kept, to explain a failure (a 401).
        process = subprocess.Popen(  # noqa: S603
            argv,
            env={**env, "PYTHONUNBUFFERED": "1"},
            cwd=folder,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )
    except OSError as exc:
        _fail(
            tr(
                "Could not start {program}: {error}. Install uv (it provides uvx).",
                program=argv[0],
                error=exc.strerror or exc,
            ),
            2,
        )
        return
    assert process.stdout is not None
    for line in process.stdout:
        typer.echo(line.rstrip("\n"))
        said = [*said[-199:], line]
    code = process.wait()
    output = "".join(said)
    if code == 0 and "[FAIL]" not in output:
        typer.echo(
            tr(
                "Signed in. Read your trades with `questionme trades sync --source {name}`.",
                name=name,
            )
        )
        raise typer.Exit(0)
    hint = signin_failure_hint(output, name=name, region=cfg.region, paper=cfg.webull_paper)
    if hint:
        typer.echo("")
        typer.echo(hint, err=True)
    raise typer.Exit(code or 1)


@trades_app.command("keys")
def keys_cmd(
    name: Annotated[str, typer.Argument(help="The source whose key and secret to store.")],
) -> None:
    """Type a source's key and secret again (Webull, Alpaca, IBKR); they replace the stored
    ones in the keychain. The source stays as it is."""
    import sys

    from questionme.brokers.service import load_trade_settings

    trade = load_trade_settings()
    cfg = next((s for s in trade.sources if s.name == name), None)
    if cfg is None or not (cfg.key_secret or cfg.secret_secret):
        _fail(tr("{name} is not a source with a key.", name=name), 2)
        return
    if not sys.stdin.isatty():
        _fail(tr("Run it in a terminal: it asks for the key, hidden as you type."), 2)
        return
    _offer_secrets(cfg, interactive=True, replace=True)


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

    def on(value: bool) -> str:
        return tr("on") if value else tr("off")

    typer.echo(labelled(tr("Trade reading"), on(info["enabled"])))
    for s in info["sources"]:
        typer.echo(
            "  "
            + tr(
                "{name} ({kind}): {state}, {stored} fill(s) stored, agreed {day}",
                name=s["name"],
                kind=s["kind"] + (", " + tr("paper") if s.get("paper") else ""),
                state=on(s["enabled"]),
                stored=s["stored"],
                day=s["consented_at"][:10],
            )
        )
    for p in info["plans"]:
        typer.echo(
            "  "
            + tr(
                "plans: {name} ({kind}): {state}",
                name=p["name"],
                kind=p["kind"],
                state=on(p["enabled"]),
            )
        )
    typer.echo(
        tr(
            "Stored: {count} fill(s), {first} to {last}",
            count=info["stored_fills"],
            first=info["first"][:10],
            last=info["last"][:10],
        )
        if info["first"]
        else tr("Stored: {count} fill(s)", count=info["stored_fills"])
    )


# --------------------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------------------


def _print_result(result: Any, added: int | None = None, already: int | None = None) -> None:
    typer.echo(
        tr(
            "Format: {importer}. {fills} fill(s), {ignored} row(s) that are not trades, "
            "{skipped} row(s) skipped.",
            importer=result.importer,
            fills=len(result.fills),
            ignored=result.ignored,
            skipped=len(result.skipped),
        )
    )
    if result.first and result.last:
        typer.echo(
            tr(
                "From {first} to {last}.",
                first=result.first.date().isoformat(),
                last=result.last.date().isoformat(),
            )
        )
    for s in result.skipped[:10]:
        typer.echo("  " + tr("skipped row {row}: {reason}", row=s.row, reason=s.reason))
    if len(result.skipped) > 10:
        typer.echo("  " + tr("and {count} more skipped rows", count=len(result.skipped) - 10))
    for w in result.warnings:
        typer.echo("  " + labelled(tr("note"), w))
    if added is not None:
        typer.echo(
            tr(
                "Stored {added} new fill(s); {already} were already stored.",
                added=added,
                already=already,
            )
        )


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
                    f"  {f.executed_at.isoformat()}  {f.shown()}"
                    + (f"  ({_EFFECTS[f.effect.value]()})" if f.effect.value in _EFFECTS else "")
                )
            typer.echo(tr("Dry run: nothing was stored."))
            return
        if source is None:
            _fail(tr("Name the source to store it under (--source), or use --dry-run."), 2)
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
        typer.echo(tr("No source is turned on."))
    failed = False
    for r in runs:
        if r.error:
            failed = True
            typer.echo(tr("{source}: could not read: {error}", source=r.source, error=r.error))
            continue
        values = {"source": r.source, "added": r.added, "already": r.already, "files": r.files}
        typer.echo(
            tr(
                "{source}: {added} new fill(s), {already} already stored, {files} file(s) read",
                **values,
            )
            if r.files
            else tr("{source}: {added} new fill(s), {already} already stored", **values)
        )
        for w in r.warnings[:5]:
            typer.echo("  " + labelled(tr("note"), w))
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
        typer.echo(f"{f.executed_at.isoformat()}  {f.broker:9} {f.account or '':10} {f.shown()}")
    typer.echo(tr("{count} fill(s).", count=len(fills)))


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
                typer.echo(tr("{source}: could not read: {error}", source=r.source, error=r.error))
    fetch, _ = default_source()
    with Store.open() as store:
        run = asyncio.run(check(store, fetch=fetch, requested_by=_user()))
    report = run.report
    for w in run.warnings:
        typer.echo(labelled(tr("note"), w))
    counts = {"positions": report.positions, "fills": run.fills}
    typer.echo(
        tr(
            "Checked {positions} position(s) from {fills} stored fill(s) against {sources}.",
            sources=list_sep().join(run.plan_sources),
            **counts,
        )
        if run.plan_sources
        else tr(
            "Checked {positions} position(s) from {fills} stored fill(s) against no plan sources.",
            **counts,
        )
    )
    if not report.asked:
        typer.echo(
            tr("No new questions. ({count} asked before.)", count=report.already_asked)
            if report.already_asked
            else tr("No new questions.")
        )
    for q in report.asked:
        typer.echo(
            f"\n[{term(q.severity)}] {q.text}\n  "
            + labelled(tr("Why it matters"), q.why_it_matters)
        )
    if report.held:
        typer.echo(
            "\n" + tr("{count} more difference(s) will be asked in a later run.", count=report.held)
        )
    if report.asked:
        typer.echo("\n" + tr("Answer them with `questionme open` or `questionme respond`."))


# --------------------------------------------------------------------------------------
# Plan sources
# --------------------------------------------------------------------------------------


@plans_app.command("add")
def plans_add(
    name: Annotated[str, typer.Argument(help="A short name, such as myplans.")],
    kind: Annotated[
        str, typer.Option(help="file, or the name of an installed plan source.")
    ] = "file",
    path: Annotated[Path | None, typer.Option(help="file: a TOML or JSON plans file.")] = None,
) -> None:
    """Add where plans come from (read only while trade reading is on)."""
    from pydantic import ValidationError

    from questionme.brokers.service import load_trade_settings, save_trade_settings
    from questionme.brokers.settings import PlanSourceConfig
    from questionme.schemas import utcnow

    if path is not None and not path.expanduser().is_file():
        _fail(tr("{path} is not a file.", path=path), 2)
    trade = load_trade_settings()
    try:
        cfg = PlanSourceConfig(
            name=name, kind=kind, path=path.expanduser().resolve() if path else None
        )
    except ValidationError as exc:
        _fail(tr("Not added: {reason}", reason=exc.errors()[0]["msg"]), 2)
        return
    others = [p for p in trade.plans if p.name != name]
    save_trade_settings(
        trade.model_copy(update={"plans": [*others, cfg], "last_changed": utcnow()})
    )
    typer.echo(tr("Plan source {name} ({kind}) added.", name=name, kind=kind))
    if not trade.enabled:
        typer.echo(
            tr("Trade reading is off, so it is not read until you run `questionme trades enable`.")
        )


@plans_app.command("remove")
def plans_remove(name: Annotated[str, typer.Argument()]) -> None:
    """Remove a plan source."""
    from questionme.brokers.service import load_trade_settings, save_trade_settings

    trade = load_trade_settings()
    save_trade_settings(
        trade.model_copy(update={"plans": [p for p in trade.plans if p.name != name]})
    )
    typer.echo(tr("Removed {name}.", name=name))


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
        tr(
            "{plans} plan(s), {signals} signal(s), {notes} note(s).",
            plans=len(bundle.plans),
            signals=len(bundle.signals),
            notes=len(bundle.notes),
        )
    )
    for w in bundle.warnings:
        typer.echo(f"  {w}")
    if bundle.warnings:
        raise typer.Exit(1)
