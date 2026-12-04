"""``questionme setup``: the one command that gets QuestionMe running, and keeps it so.

It chooses the model and stores its key in the keychain, connects Mingstreet (one browser
sign-in), adds QuestionMe to Claude Code and the Claude desktop app, installs the background
scheduler, offers to take the exams, and ends with the same checks as ``questionme doctor``.
Run it again at any time: every step notices what is already done.

Setup asks only for what it cannot find out itself. Keys already in the environment or the
keychain are used as they are; a local model server that is running is offered; the SEC
contact defaults to your git identity; Mingstreet's address comes from Claude Code when it
has it. Everything else gets a sensible default you can change with a flag.

Non-interactive use (scripts, CI): ``questionme setup --yes --provider anthropic`` with the
key in ``ANTHROPIC_API_KEY`` or piped in with ``--key-stdin``.
"""

from __future__ import annotations

import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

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


def ollama_context_note(url: str | None) -> str | None:
    """Advice for Ollama on this machine, whose default context is too small for reviews.

    Ollama's docs (docs.ollama.com/context-length, checked 2026-12-04): "< 24 GiB VRAM: 4k
    context", "Tasks which require large context like web search, agents, and coding tools
    should be set to at least 64000 tokens", and the OpenAI-compatible API "does not have a
    way of setting the context size". A review step's prompt plus its 8,192 tokens of output
    room does not fit in 4k, so the prompt would be cut short.
    """
    from urllib.parse import urlsplit

    from questionme.models.pricing import is_local_url

    if not url or not is_local_url(url):
        return None
    try:
        port = urlsplit(url).port
    except ValueError:
        return None
    if port != 11434:
        return None
    return (
        "  Note: Ollama gives models a 4k-token context on computers with less than 24 GiB of "
        "GPU memory, too small for a review step's prompt and answer. Raise it to at least "
        "64000, Ollama's advice for agents and coding tools: start Ollama with "
        "`OLLAMA_CONTEXT_LENGTH=64000 ollama serve`, or use the context length slider in the "
        "Ollama app's settings."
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
        typer.Option(
            "--provider",
            help=(
                "anthropic, openai, openai_compatible or mock. openai_compatible covers any "
                "OpenAI-style API: DeepSeek, Gemini, OpenRouter, Groq, Mistral, xAI, Ollama..."
            ),
        ),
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
    price_in: Annotated[
        str | None,
        typer.Option(
            "--price-in",
            help="Your model's price in dollars per million input tokens, for models "
            "QuestionMe has no price for (DeepSeek, Gemini, OpenRouter...).",
        ),
    ] = None,
    price_out: Annotated[
        str | None,
        typer.Option(
            "--price-out", help="Your model's price in dollars per million output tokens."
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
    mingstreet_url: Annotated[
        str | None,
        typer.Option(
            "--mingstreet-url",
            help="Mingstreet's MCP address (found from Claude Code when it has it).",
        ),
    ] = None,
    mingstreet: Annotated[
        bool, typer.Option("--mingstreet/--no-mingstreet", help="Connect Mingstreet.")
    ] = True,
    claude: Annotated[
        bool,
        typer.Option(
            "--claude/--no-claude", help="Add QuestionMe to Claude Code and the desktop app."
        ),
    ] = True,
    schedule: Annotated[
        bool,
        typer.Option("--schedule/--no-schedule", help="Install the background scheduler."),
    ] = True,
    exams: Annotated[
        bool | None,
        typer.Option(
            "--exams/--no-exams",
            help="Take the exams in the background now (asked when not given).",
        ),
    ] = None,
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
        PriceOverride,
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
    price_in_d = _money(price_in, "--price-in")
    price_out_d = _money(price_out, "--price-out")
    if (price_in_d is None) != (price_out_d is None):
        typer.echo("Give both --price-in and --price-out.", err=True)
        raise typer.Exit(2)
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
        if provider is not None:
            typer.echo(f"Model provider: {provider.value} (change with --provider)")
        elif interactive:
            choices = [k.value for k in ProviderKind if k is not ProviderKind.MOCK]
            default = ProviderKind.ANTHROPIC.value
            while True:
                answer = typer.prompt(f"Model provider ({', '.join(choices)})", default=default)
                if answer in choices:
                    provider = ProviderKind(answer)
                    break
                typer.echo(f"Choose one of: {', '.join(choices)}")
        else:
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
        note = ollama_context_note(url)
        if note:
            typer.echo(note)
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
            if found.source is SecretSource.ENV and not secrets.in_keychain(secret_name):
                _offer_keychain_copy(secrets, found, interactive=interactive)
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
    if interactive and model is None and not suggested:
        suggested = typer.prompt("Model")
    if not suggested:
        typer.echo("Pass --model.", err=True)
        raise typer.Exit(2)
    default_model = ModelChoice(provider=provider, model=suggested)

    # -- price: needed for models the built-in table lacks, or spend caps refuse calls -----
    prices = list(settings.prices)
    model_url = (providers.get(provider) or settings.provider_config(provider)).base_url
    if price_in_d is None and not _price_known(settings, provider, suggested, model_url):
        typer.echo(
            f"QuestionMe has no price for {provider.value} / {suggested}. Without one, its "
            "calls are costed at the highest rate, and most review steps would go over the "
            "per-call spend cap."
        )
        if interactive:
            answer_in = typer.prompt(
                "  Dollars per million input tokens (Enter to skip)",
                default="",
                show_default=False,
            )
            if answer_in:
                price_in_d = _money(answer_in, "input price")
                price_out_d = _money(
                    typer.prompt("  Dollars per million output tokens"), "output price"
                )
    if price_in_d is not None and price_out_d is not None:
        prices = [p for p in prices if not (p.provider is provider and p.model == suggested)] + [
            PriceOverride(
                provider=provider,
                model=suggested,
                input_per_mtok=price_in_d,
                output_per_mtok=price_out_d,
            )
        ]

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
    from_git = False
    if name is None or email is None:
        git_name, git_email = git_identity()
        from_git = bool((name is None and git_name) or (email is None and git_email))
        name = name or git_name
        email = email or git_email
    if interactive and not (name and email):
        typer.echo("SEC EDGAR asks every automated client for a contact name and email.")
        name = typer.prompt("  Contact name", default=name or "") or None
        email = typer.prompt("  Contact email", default=email or "") or None
    if name and email:
        try:
            sec = SecEdgarContact(name=name, email=email)
        except ValueError as exc:
            typer.echo(f"SEC contact not saved: {exc}", err=True)
            raise typer.Exit(2) from exc
        if from_git:
            # It leaves this computer with every EDGAR request, so say where it came from.
            typer.echo(
                f"SEC contact: {sec.name} <{sec.email}>, from your git settings. SEC EDGAR "
                "receives it with every lookup (the SEC asks automated clients for one). "
                "Change it with --sec-name and --sec-email."
            )
    else:
        sec = None
        typer.echo("SEC contact: not set (EDGAR lookups stay off until it is).")

    # -- backup folder ---------------------------------------------------------------------
    backup = settings.backup
    folder = backup_dir or backup.folder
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
            "prices": prices,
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
    if not _price_known(new, provider, default_model.model, model_url):
        typer.echo(
            "  price: unknown, so calls are costed at the highest rate (set it with "
            "--price-in and --price-out, from your provider's price page)"
        )
    if backup.folder is not None:
        typer.echo(f"  backups: {backup.folder} (`questionme backup schedule` turns them on)")
    else:
        typer.echo("  backups: not set (add a folder with --backup-dir)")

    # -- test call -------------------------------------------------------------------------
    if check is None:
        check = interactive  # one short call; its cost is shown
    check_failed = False
    if check:
        from questionme.models.registry import build_client

        try:
            with Store.open(base) as store:
                client = build_client(store, new, secrets)
                call = asyncio.run(
                    client.ask(
                        "setup:check", "Reply with the word OK.", max_tokens=1024, timeout_s=60
                    )
                )
        except (ModelError, SettingsError) as exc:
            typer.echo(f"Test call failed: {exc}", err=True)
            check_failed = True
        else:
            typer.echo(f"Test call worked: {call.cost_line}")
            note = answered_as_note(
                new.model_for("setup:check").model, call.response.model, setup_hint=True
            )
            if note:
                typer.echo(note)

    new = _connect_mingstreet(
        new,
        base,
        secrets,
        url=mingstreet_url,
        enabled=mingstreet,
        interactive=interactive,
    )
    _background_steps(
        new,
        base,
        claude=claude,
        schedule=schedule,
        exams=exams,
        interactive=interactive,
    )
    if check_failed:
        raise typer.Exit(1)


def answered_as_note(configured: str, answered: str, *, setup_hint: bool = False) -> str | None:
    """A note when a server answers under another name than the model in settings (not a
    dated version of it), else ``None``. Exam passes are stored for the name that answered,
    and reviews look for passes by the name in settings, so domains would stay off."""
    from questionme.review.loop import is_version_of

    if is_version_of(answered, configured):
        return None
    fix = (
        f"Run setup again with --model {answered} (and its --price-in and --price-out)"
        if setup_hint
        else f"Run `questionme setup --model {answered}` (with its --price-in and --price-out)"
    )
    return (
        f"  Note: the server answered as {answered!r}, not {configured!r}. Exam passes are kept "
        f"for the model that answered, and reviews look for passes by the name in your "
        f"settings, so they would not count. {fix} so the two match."
    )


def _price_known(settings: Any, provider: ProviderKind, model: str, base_url: str | None) -> bool:
    """Whether calls to ``model`` have a real price (built in, set by you, or local)."""
    from questionme.models.client import price_table_from

    return price_table_from(settings).lookup(provider.value, model, base_url=base_url) is not None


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


def _offer_keychain_copy(secrets: SecretStore, found: Any, *, interactive: bool) -> None:
    """A key only in the shell's environment is invisible to the background scheduler and
    to Claude's apps, which start without that environment. Offer to keep a copy in the
    keychain (asked, since it copies a secret somewhere new)."""
    from questionme.config.secrets import KeychainUnavailableError, SecretError

    unseen = "the background scheduler and Claude's apps cannot see it"
    if not interactive:
        typer.echo(
            f'Note: {unseen}. To fix: echo "${found.env_var}" | questionme setup --key-stdin'
        )
        return
    if not typer.confirm(
        f"It is only in your shell, so {unseen}. Keep a copy in the system keychain?",
        default=True,
    ):
        return
    try:
        secrets.set(found.name, found.value.get_secret_value())
        typer.echo(f"Model key: copied to the system keychain ({secrets.keychain_name()}).")
    except (KeychainUnavailableError, SecretError) as exc:
        typer.echo(f"Model key NOT copied: {exc}", err=True)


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


# --------------------------------------------------------------------------------------
# After the model: Mingstreet, Claude, the scheduler, notifications, exams, health
# --------------------------------------------------------------------------------------


def _connect_mingstreet(
    settings: Any,
    base: Path,
    secrets: SecretStore,
    *,
    url: str | None,
    enabled: bool,
    interactive: bool,
) -> Any:
    """Point QuestionMe at Mingstreet and sign in once. Returns the (saved) settings."""
    import asyncio
    import webbrowser

    from questionme.config.settings import save_settings
    from questionme.connectors.base import ConnectorError
    from questionme.onboarding import mingstreet as ms

    typer.echo("")
    if not enabled:
        return settings
    if not ms.supported(settings):
        typer.echo(
            "Mingstreet: this version cannot keep connectors in settings yet, so scheduled "
            "sweeps and Top Picks follow-ups stay off."
        )
        return settings
    existing = ms.current(settings)
    if existing is not None and existing.transport == "stdio" and not url:
        typer.echo("Mingstreet: connected through the local program you set up (kept as is).")
        return settings
    address = url or (existing.url if existing else None) or ms.detect_url()
    if address and not url and not existing:
        typer.echo(f"Mingstreet: found its address in Claude Code ({address}).")
    if address is None and interactive:
        address = (
            typer.prompt(
                "Mingstreet MCP address (the one Claude uses; Enter to skip)",
                default="",
                show_default=False,
            ).strip()
            or None
        )
    if address is None:
        typer.echo(
            "Mingstreet: not connected, so scheduled sweeps and Top Picks follow-ups stay "
            "off. Connect it with `questionme setup --mingstreet-url <its MCP address>`."
        )
        return settings
    try:
        updated = ms.with_mingstreet(settings, address)
    except ValueError as exc:
        typer.echo(f"Mingstreet: not connected: {exc}", err=True)
        return settings
    if updated != settings:
        save_settings(updated, base, known_secrets=secrets.known_values())
    cfg = ms.current(updated)
    assert cfg is not None
    if existing is not None and existing.url and cfg.url:
        from questionme.connectors.oauth import same_server

        if not same_server(existing.url, cfg.url):
            # The sign-in belongs to the old address; never send its token to the new one.
            ms.forget_sign_in(cfg)
    if not ms.signed_in(cfg):
        if not interactive:
            typer.echo(
                "Mingstreet: added, but it needs one browser sign-in. Run `questionme setup` "
                "in a terminal to do it."
            )
            return updated
        typer.echo("Mingstreet: opening your browser to sign in (once; it stays signed in).")
        try:
            from questionme.connectors.oauth import sign_in

            asyncio.run(sign_in(cfg, open_browser=webbrowser.open))
        except (ConnectorError, OSError) as exc:
            typer.echo(f"Mingstreet: sign-in did not finish: {exc}", err=True)
            return updated
        except Exception as exc:
            typer.echo(f"Mingstreet: sign-in did not finish: {type(exc).__name__}", err=True)
            return updated
    try:
        status = asyncio.run(ms.check(cfg))
    except Exception as exc:
        typer.echo(f"Mingstreet: connected, but a test read failed: {exc}", err=True)
        return updated
    typer.echo(f"Mingstreet: connected ({status}).")
    return updated


def _background_steps(
    settings: Any,
    base: Path,
    *,
    claude: bool,
    schedule: bool,
    exams: bool | None,
    interactive: bool,
) -> None:
    from questionme.onboarding import steps
    from questionme.onboarding.doctor import Context, run_checks
    from questionme.onboarding.install import LASTING_INSTALL_HINT, ephemeral_install

    results: list[steps.StepResult] = []
    lasting = not ephemeral_install()
    if (claude or schedule) and not lasting:
        typer.echo(
            "This QuestionMe runs from a temporary environment, so Claude and the scheduler "
            f"are not pointed at it. {LASTING_INSTALL_HINT}"
        )
    if claude and lasting:
        results += steps.register_with_claude()
    if schedule and lasting:
        results.append(steps.install_scheduler())
    install_notifier = (
        interactive
        and steps.brew_can_install_notifier()
        and typer.confirm(
            "Install terminal-notifier with Homebrew, so clicking a notification opens your "
            "questions?",
            default=True,
        )
    )
    notifier = steps.clickable_notifications(install=install_notifier)
    if notifier is not None:
        results.append(notifier)
    todo = steps.exams_to_take(settings, base) if exams is not False else {}
    to_take = sum(todo.values())
    if to_take:
        take = exams
        if take is None and interactive:
            take = typer.confirm(
                f"Take the exams now, in the background? {to_take} questions, one model call "
                "each; your spend caps apply. Until a domain's exam passes, reviews skip it.",
                default=True,
            )
        if take:
            results.append(steps.start_exams_in_background(todo, base))
        else:
            results.append(
                steps.StepResult("Exams", False, "not taken yet: `questionme exams run`")
            )
    if results:
        typer.echo("")
        for result in results:
            typer.echo(result.line())
    typer.echo("")
    typer.echo("Health check (`questionme doctor` shows this any time):")
    from questionme.schedule.install import loaded

    for check in run_checks(Context(base=base, scheduler_loaded=loaded)):
        typer.echo("  " + check.line().replace("\n", "\n  "))
