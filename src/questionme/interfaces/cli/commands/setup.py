"""``questionme setup``: choose a model, store keys in the keychain, write settings.

Setup asks only for what it cannot find out itself. Keys already in the environment or the
keychain are used as they are; a local model server that is running is offered; the SEC
contact defaults to your git identity. Everything else gets a sensible default you can
change later by running setup again.

Non-interactive use (scripts, CI): ``questionme setup --yes --provider anthropic`` with the
key in ``ANTHROPIC_API_KEY`` or piped in with ``--key-stdin``.
"""

from __future__ import annotations

import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from questionme.config.settings import ProviderKind

if TYPE_CHECKING:
    from questionme.config.secrets import SecretStore


def register(app: typer.Typer) -> None:
    app.command("setup")(setup)


def _secret_store():  # indirection so tests can supply an in-memory keychain
    from questionme.config.secrets import SecretStore

    return SecretStore()


def _stdin_is_tty() -> bool:
    return sys.stdin.isatty()


LOCAL_SERVERS = (
    ("Ollama", "http://localhost:11434/v1"),
    ("LM Studio", "http://localhost:1234/v1"),
)


def detect_local_servers(timeout_s: float = 0.4) -> list[tuple[str, str, list[str]]]:
    """Local OpenAI-compatible servers that answer right now: (name, base_url, models)."""
    import json
    import urllib.error
    import urllib.request

    found: list[tuple[str, str, list[str]]] = []
    for name, base in LOCAL_SERVERS:
        try:
            with urllib.request.urlopen(f"{base}/models", timeout=timeout_s) as resp:  # noqa: S310 - fixed localhost URLs
                payload = json.loads(resp.read(1_000_000))
        except (OSError, ValueError, urllib.error.URLError):
            continue
        models = [m.get("id") for m in payload.get("data", []) if isinstance(m, dict)]
        found.append((name, base, [m for m in models if isinstance(m, str)]))
    return found


def git_identity() -> tuple[str | None, str | None]:
    import subprocess

    def get(key: str) -> str | None:
        try:
            out = subprocess.run(  # noqa: S603
                ["git", "config", "--get", key],  # noqa: S607
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        value = out.stdout.strip()
        return value or None

    return get("user.name"), get("user.email")


def _money(value: str | None, flag: str) -> Decimal | None:
    if value is None:
        return None
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise typer.BadParameter(f"{flag} must be a dollar amount such as 2.50") from None
    if amount < 0:
        raise typer.BadParameter(f"{flag} cannot be negative")
    return amount


def setup(
    provider: Annotated[
        ProviderKind | None,
        typer.Option("--provider", help="anthropic, openai, openai_compatible or mock."),
    ] = None,
    model: Annotated[
        str | None, typer.Option("--model", help="Model to use for every step.")
    ] = None,
    base_url: Annotated[
        str | None,
        typer.Option(
            "--base-url",
            help="Server URL for openai_compatible, such as http://localhost:11434/v1.",
        ),
    ] = None,
    key_stdin: Annotated[
        bool,
        typer.Option(
            "--key-stdin",
            help="Read the model key from standard input (never pass it as an argument).",
        ),
    ] = False,
    replace_key: Annotated[
        bool, typer.Option("--replace-key", help="Ask for a new model key even if one is stored.")
    ] = False,
    sec_name: Annotated[
        str | None, typer.Option("--sec-name", help="Contact name sent to SEC EDGAR.")
    ] = None,
    sec_email: Annotated[
        str | None, typer.Option("--sec-email", help="Contact email sent to SEC EDGAR.")
    ] = None,
    backup_dir: Annotated[
        Path | None,
        typer.Option(
            "--backup-dir", help="Folder for scheduled backups (outside every git repository)."
        ),
    ] = None,
    review_cap: Annotated[
        str | None, typer.Option("--review-cap", help="Dollar cap per review.")
    ] = None,
    monthly_cap: Annotated[
        str | None, typer.Option("--monthly-cap", help="Dollar cap per calendar month.")
    ] = None,
    check: Annotated[
        bool | None,
        typer.Option("--check/--no-check", help="Send one short test call and show its cost."),
    ] = None,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Do not ask; use flags, detected values and defaults."),
    ] = False,
    more_keys: Annotated[
        bool,
        typer.Option(
            "--more-keys",
            help=(
                "Also ask for optional free-data keys (FRED, BLS, BEA, FINRA). Every source "
                "works without them; keys add higher limits and a few extra datasets."
            ),
        ),
    ] = False,
) -> None:
    """Set up QuestionMe: model provider and key, data sources, spend caps and backups."""
    import asyncio

    from questionme.config.paths import UnsafeLocationError, data_dir
    from questionme.config.secrets import (
        KeychainUnavailableError,
        SecretError,
        SecretName,
        SecretSource,
    )
    from questionme.config.settings import (
        DEFAULT_MODELS,
        PROVIDER_SECRET,
        BackupSettings,
        ModelChoice,
        ProviderConfig,
        SecEdgarContact,
        SettingsError,
        load_settings,
        save_settings,
    )
    from questionme.data.backup import BackupError, backup_folder
    from questionme.models.base import ModelError
    from questionme.store import Store

    interactive = not yes and not key_stdin and _stdin_is_tty()
    secrets = _secret_store()
    review_cap_d = _money(review_cap, "--review-cap")
    monthly_cap_d = _money(monthly_cap, "--monthly-cap")

    try:
        base = data_dir()
    except UnsafeLocationError as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(2) from exc
    try:
        settings = load_settings(base)
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"Data folder: {base} (outside every git repository)")

    # -- provider -----------------------------------------------------------------------
    existing = settings.default_model
    local = [] if provider not in (None, ProviderKind.OPENAI_COMPATIBLE) else detect_local_servers()
    if provider is None:
        if existing is not None:
            provider = existing.provider
        elif secrets.get(SecretName.ANTHROPIC_API_KEY):
            provider = ProviderKind.ANTHROPIC
        elif secrets.get(SecretName.OPENAI_API_KEY):
            provider = ProviderKind.OPENAI
        elif local:
            provider = ProviderKind.OPENAI_COMPATIBLE
        if interactive:
            choices = [k.value for k in ProviderKind if k is not ProviderKind.MOCK]
            default = (provider or ProviderKind.ANTHROPIC).value
            while True:
                answer = typer.prompt(f"Model provider ({', '.join(choices)})", default=default)
                if answer in choices:
                    provider = ProviderKind(answer)
                    break
                typer.echo(f"Choose one of: {', '.join(choices)}")
        elif provider is None:
            typer.echo(
                "No provider given and none detected. Pass --provider, or set "
                "ANTHROPIC_API_KEY or OPENAI_API_KEY.",
                err=True,
            )
            raise typer.Exit(2)
    assert provider is not None

    # -- server URL (openai_compatible) ---------------------------------------------------
    providers = dict(settings.providers)
    if provider is ProviderKind.OPENAI_COMPATIBLE:
        current = settings.provider_config(provider).base_url
        url = base_url or current or (local[0][1] if local else None)
        if local and not base_url and not current:
            typer.echo(f"Found {local[0][0]} running at {local[0][1]}.")
        if interactive:
            url = typer.prompt(
                "Server URL (OpenAI-compatible)", default=url or "http://localhost:11434/v1"
            )
        if not url:
            typer.echo("openai_compatible needs --base-url.", err=True)
            raise typer.Exit(2)
        try:
            providers[provider] = settings.provider_config(provider).model_copy(
                update={"base_url": ProviderConfig(base_url=url).base_url}
            )
        except ValueError as exc:
            typer.echo(f"Invalid server URL: {exc}", err=True)
            raise typer.Exit(2) from exc
    elif base_url is not None:
        try:
            providers[provider] = settings.provider_config(provider).model_copy(
                update={"base_url": ProviderConfig(base_url=base_url).base_url}
            )
        except ValueError as exc:
            typer.echo(f"Invalid --base-url: {exc}", err=True)
            raise typer.Exit(2) from exc

    # -- key -------------------------------------------------------------------------------
    secret_name = PROVIDER_SECRET[provider]
    if secret_name is not None:
        found = secrets.get(secret_name)
        optional = provider in (ProviderKind.OPENAI_COMPATIBLE, ProviderKind.ANTHROPIC)
        # A piped key is always meant to be stored, even over one that is already there
        # (a rotated key, for example).
        if found is not None and not (replace_key or key_stdin):
            typer.echo(f"Model key: using the one in your {found.where}.")
        else:
            key: str | None = None
            if key_stdin:
                key = sys.stdin.readline().strip() or None
            elif interactive:
                hint = (
                    " (Enter to skip if the server needs none)"
                    if provider is ProviderKind.OPENAI_COMPATIBLE
                    else " (Enter to skip if you signed in with `ant auth login`)"
                    if provider is ProviderKind.ANTHROPIC
                    else ""
                )
                key = (
                    typer.prompt(
                        f"{provider.value} API key{hint}",
                        hide_input=True,
                        default="",
                        show_default=False,
                    )
                    or None
                )
            if key is None and not optional:
                typer.echo(
                    f"No {provider.value} key. Set {secret_name.value.upper()} or use --key-stdin.",
                    err=True,
                )
                raise typer.Exit(2)
            if key is not None:
                if provider is ProviderKind.ANTHROPIC and not key.startswith("sk-ant-"):
                    typer.echo("Note: Anthropic keys usually start with sk-ant-.")
                try:
                    secrets.set(secret_name, key)
                    typer.echo(
                        f"Model key: stored in the system keychain ({secrets.keychain_name()})."
                    )
                    if found is not None and found.source is SecretSource.ENV:
                        typer.echo(
                            f"Note: your {found.where} is still set and is used before "
                            "the keychain. Unset it to use the new key."
                        )
                except KeychainUnavailableError as exc:
                    typer.echo(f"Model key NOT stored: {exc}", err=True)
                except SecretError as exc:
                    typer.echo(f"Model key NOT stored: {exc}", err=True)
                    raise typer.Exit(2) from exc

    # -- model -----------------------------------------------------------------------------
    suggested = model or (existing.model if existing and existing.provider is provider else None)
    if suggested is None:
        if provider is ProviderKind.OPENAI_COMPATIBLE and local and local[0][2]:
            suggested = local[0][2][0]
        else:
            suggested = DEFAULT_MODELS.get(provider)
    if interactive and model is None:
        suggested = typer.prompt("Model", default=suggested) if suggested else typer.prompt("Model")
    if not suggested:
        typer.echo("Pass --model.", err=True)
        raise typer.Exit(2)
    default_model = ModelChoice(provider=provider, model=suggested)

    # -- free-data keys: optional, asked for only with --more-keys --------------------------
    for secret_name, label, ask in _FREE_DATA_KEYS:
        _optional_key(secrets, secret_name, label, ask, interactive=interactive and more_keys)
    if not more_keys:
        typer.echo(
            "Free data works without sign-ups. Optional keys (FRED, BLS, BEA, FINRA) add "
            "higher limits and a few extra datasets: `questionme setup --more-keys`."
        )

    # -- SEC EDGAR contact -----------------------------------------------------------------
    sec = settings.sec_edgar
    name = sec_name or (sec.name if sec else None)
    email = sec_email or (sec.email if sec else None)
    if name is None or email is None:
        git_name, git_email = git_identity()
        name = name or git_name
        email = email or git_email
    if interactive:
        typer.echo("SEC EDGAR asks every automated client for a contact name and email.")
        name = typer.prompt("  Contact name", default=name or "") or None
        email = typer.prompt("  Contact email", default=email or "") or None
    if name and email:
        try:
            sec = SecEdgarContact(name=name, email=email)
        except ValueError as exc:
            typer.echo(f"SEC contact not saved: {exc}", err=True)
            raise typer.Exit(2) from exc
    else:
        sec = None
        typer.echo("SEC contact: not set (EDGAR lookups stay off until it is).")

    # -- backup folder ---------------------------------------------------------------------
    backup = settings.backup
    folder = backup_dir or backup.folder
    if interactive and backup_dir is None:
        answer = typer.prompt(
            "Backup folder outside any repository (Enter to skip)",
            default=str(folder) if folder else "",
            show_default=bool(folder),
        )
        folder = Path(answer).expanduser() if answer else None
    if folder is not None:
        try:
            candidate = BackupSettings(
                folder=folder, every_hours=backup.every_hours, keep=backup.keep
            )
            backup_folder(settings.model_copy(update={"backup": candidate}), base=base)
            backup = candidate
        except (UnsafeLocationError, BackupError, ValueError) as exc:
            typer.echo(f"Refused backup folder: {exc}", err=True)
            raise typer.Exit(2) from exc

    # -- spend caps ------------------------------------------------------------------------
    spend = settings.spend
    if review_cap_d is not None:
        spend = spend.model_copy(update={"per_review_usd": review_cap_d})
    if monthly_cap_d is not None:
        spend = spend.model_copy(update={"monthly_usd": monthly_cap_d})

    new = settings.model_copy(
        update={
            "default_model": default_model,
            "providers": providers,
            "sec_edgar": sec,
            "backup": backup,
            "spend": spend,
        }
    )
    try:
        new = type(new).model_validate(new.model_dump())
        path = save_settings(new, base, known_secrets=secrets.known_values())
    except (SettingsError, ValueError) as exc:
        typer.echo(f"Settings not saved: {exc}", err=True)
        raise typer.Exit(2) from exc

    typer.echo("")
    typer.echo(f"Saved settings to {path}")
    typer.echo(f"  model: {provider.value} / {default_model.model}")
    monthly = "none" if spend.monthly_usd is None else f"${spend.monthly_usd}"
    per_call = "none" if spend.per_call_usd is None else f"${spend.per_call_usd}"
    typer.echo(
        f"  spend caps: ${spend.per_review_usd} per review, {monthly} per month, "
        f"{per_call} per call (change with --review-cap / --monthly-cap)"
    )
    typer.echo(f"  backups: {backup.folder or 'not set'}")
    if backup.folder is not None:
        typer.echo("    turn on the schedule with `questionme backup schedule`")

    # -- test call -------------------------------------------------------------------------
    if check is None:
        check = interactive and typer.confirm(
            "Send one short test call to check the model?", default=True
        )
    if check:
        from questionme.models.registry import build_client

        try:
            with Store.open(base) as store:
                client = build_client(store, new, secrets)
                call = asyncio.run(
                    client.ask(
                        "setup:check", "Reply with the word OK.", max_tokens=64, timeout_s=60
                    )
                )
        except (ModelError, SettingsError) as exc:
            typer.echo(f"Test call failed: {exc}", err=True)
            raise typer.Exit(1) from exc
        typer.echo(f"Test call worked: {call.cost_line}")


#: Optional keys for free data sources: (secret, label, prompt).
_FREE_DATA_KEYS: tuple[tuple[str, str, str], ...] = (
    (
        "fred_api_key",
        "FRED key",
        "FRED API key (optional: adds metadata, search and past vintages; free from "
        "fred.stlouisfed.org; Enter to skip)",
    ),
    (
        "bls_api_key",
        "BLS key",
        "BLS API key (optional: higher daily limit; free from "
        "data.bls.gov/registrationEngine; Enter to skip)",
    ),
    (
        "bea_api_key",
        "BEA UserID",
        "BEA UserID (optional: BEA's own tables; FRED mirrors the main ones without it; "
        "free from apps.bea.gov/API/signup; Enter to skip)",
    ),
    (
        "finra_client_id",
        "FINRA client id",
        "FINRA API client id (optional: FINRA's query API; the public short-volume and "
        "short-interest files need none; Enter to skip)",
    ),
    (
        "finra_client_secret",
        "FINRA client secret",
        "FINRA API client secret (Enter to skip)",
    ),
)


def _optional_key(
    secrets: SecretStore, secret: str, label: str, ask: str, *, interactive: bool
) -> None:
    from questionme.config.secrets import (
        KeychainUnavailableError,
        SecretError,
        SecretName,
    )

    name = SecretName(secret)
    if name is SecretName.FINRA_CLIENT_SECRET and secrets.get(SecretName.FINRA_CLIENT_ID) is None:
        return  # no client id, so the secret is not needed
    found = secrets.get(name)
    if found is not None:
        typer.echo(f"{label}: using the one in your {found.where}.")
        return
    if not interactive:
        return  # optional: say nothing about keys the user never asked for
    value = typer.prompt(ask, hide_input=True, default="", show_default=False)
    if not value:
        return
    try:
        secrets.set(name, value)
        typer.echo(f"{label}: stored in the system keychain.")
    except (KeychainUnavailableError, SecretError) as exc:
        typer.echo(f"{label} NOT stored: {exc}", err=True)
