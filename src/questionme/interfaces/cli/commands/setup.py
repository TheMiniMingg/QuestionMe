"""``questionme setup``: the one command that gets QuestionMe running, and keeps it so.

It chooses the model and stores its key in the keychain, adds QuestionMe to Claude Code and
the Claude desktop app, installs the background scheduler, offers to take the exams, and ends
with the same checks as ``questionme doctor``. Run it again at any time: every step notices
what is already done. When the model's key is refused, it asks for a new one there and then
(``--replace-key`` asks for one up front).

Setup asks only for what it cannot find out itself. Keys already in the environment or the
keychain are used as they are; a local model server that is running is offered; the SEC
contact defaults to your git identity. Everything else gets a sensible default you can change
with a flag.

Mingstreet (one browser sign-in, its address read from Claude Code) comes up only when it is
connected already, its private add-on is installed, or ``--mingstreet`` asks for it: setup
never asks anyone else about it.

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
from questionme.exams.cost import dollars
from questionme.i18n import LANGUAGES, N_, tr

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
    return "  " + tr(
        "Note: Ollama gives models a 4k-token context on computers with less than 24 GiB of "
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
        raise typer.BadParameter(
            tr("{flag} must be a dollar amount such as 2.50", flag=flag)
        ) from None
    if amount < 0:
        raise typer.BadParameter(tr("{flag} cannot be negative", flag=flag))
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
            hidden=True,  # its owner's site: not shown to everyone else
        ),
    ] = None,
    mingstreet: Annotated[
        bool | None,
        typer.Option(
            "--mingstreet/--no-mingstreet",
            help=(
                "Connect Mingstreet. When not given, setup brings it up only if it is "
                "connected already or its private add-on is installed."
            ),
            hidden=True,
        ),
    ] = None,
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
    language: Annotated[
        str | None,
        typer.Option(
            "--language",
            help="Interface language: en or zh-CN (简体中文). When not given, setup asks the "
            "first time on a computer set to Chinese, and uses English otherwise; change it "
            "later with `questionme settings set language`.",
        ),
    ] = None,
) -> None:
    """Set up QuestionMe: model provider and key, data sources, spend caps and backups."""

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
    from questionme.i18n import normalize

    interactive = not yes and not key_stdin and _stdin_is_tty()
    if language is not None and normalize(language) is None:
        raise typer.BadParameter(tr("--language must be en or zh-CN"))
    secrets = _secret_store()
    review_cap_d = _money(review_cap, "--review-cap")
    price_in_d = _money(price_in, "--price-in")
    price_out_d = _money(price_out, "--price-out")
    if (price_in_d is None) != (price_out_d is None):
        typer.echo(tr("Give both --price-in and --price-out."), err=True)
        raise typer.Exit(2)
    monthly_cap_d = _money(monthly_cap, "--monthly-cap")

    try:
        base = data_dir()
    except UnsafeLocationError as exc:
        typer.echo(tr("Refused: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc
    try:
        settings = load_settings(base)
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    display = _choose_language(settings, base, language, interactive=interactive)
    typer.echo(tr("Data folder: {folder} (outside every git repository)", folder=base))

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
            typer.echo(tr("Model provider: {provider} (change with --provider)", provider=provider))
        elif interactive:
            choices = [k.value for k in ProviderKind if k is not ProviderKind.MOCK]
            default = ProviderKind.ANTHROPIC.value
            while True:
                answer = typer.prompt(
                    tr("Model provider ({choices})", choices=", ".join(choices)), default=default
                )
                if answer in choices:
                    provider = ProviderKind(answer)
                    break
                typer.echo(tr("Choose one of: {choices}", choices=", ".join(choices)))
        else:
            typer.echo(
                tr(
                    "No provider given and none detected. Pass --provider, or set "
                    "ANTHROPIC_API_KEY or OPENAI_API_KEY."
                ),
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
            typer.echo(tr("Found {name} running at {url}.", name=local[0][0], url=local[0][1]))
        if interactive:
            url = typer.prompt(
                tr("Server URL (OpenAI-compatible)"), default=url or "http://localhost:11434/v1"
            )
        if not url:
            typer.echo(tr("openai_compatible needs --base-url."), err=True)
            raise typer.Exit(2)
        try:
            providers[provider] = settings.provider_config(provider).model_copy(
                update={"base_url": ProviderConfig(base_url=url).base_url}
            )
        except ValueError as exc:
            typer.echo(tr("Invalid server URL: {error}", error=exc), err=True)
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
            typer.echo(tr("Invalid --base-url: {error}", error=exc), err=True)
            raise typer.Exit(2) from exc

    # -- key -------------------------------------------------------------------------------
    secret_name = PROVIDER_SECRET[provider]
    if secret_name is not None:
        found = secrets.get(secret_name)
        optional = provider in (ProviderKind.OPENAI_COMPATIBLE, ProviderKind.ANTHROPIC)
        # A piped key is always meant to be stored, even over one that is already there
        # (a rotated key, for example).
        if found is not None and not (replace_key or key_stdin):
            typer.echo(tr("Model key: using the one in your {where}.", where=found.where))
            if found.source is SecretSource.ENV and not secrets.in_keychain(secret_name):
                _offer_keychain_copy(secrets, found, interactive=interactive)
        else:
            key: str | None = None
            if key_stdin:
                key = sys.stdin.readline().strip() or None
            elif interactive:
                hint = (
                    tr(" (Enter to skip if the server needs none)")
                    if provider is ProviderKind.OPENAI_COMPATIBLE
                    # Where a new user gets one (check finding L7: it named `ant auth
                    # login`, which a new user does not know; that sign-in still works).
                    else tr(" (make one at console.anthropic.com, under API keys)")
                    if provider is ProviderKind.ANTHROPIC
                    else ""
                )
                key = (
                    typer.prompt(
                        tr("{provider} API key", provider=provider.value) + hint,
                        hide_input=True,
                        default="",
                        show_default=False,
                    )
                    or None
                )
            if key is None and not optional:
                typer.echo(
                    tr(
                        "No {provider} key. Set {var} or use --key-stdin.",
                        provider=provider.value,
                        var=secret_name.value.upper(),
                    ),
                    err=True,
                )
                raise typer.Exit(2)
            if key is not None:
                if provider is ProviderKind.ANTHROPIC and not key.startswith("sk-ant-"):
                    typer.echo(tr("Note: Anthropic keys usually start with sk-ant-."))
                try:
                    secrets.set(secret_name, key)
                    typer.echo(
                        tr(
                            "Model key: stored in the system keychain ({keychain}).",
                            keychain=secrets.keychain_name(),
                        )
                    )
                    if found is not None and found.source is SecretSource.ENV:
                        typer.echo(
                            tr(
                                "Note: your {where} is still set and is used before "
                                "the keychain. Unset it to use the new key.",
                                where=found.where,
                            )
                        )
                except KeychainUnavailableError as exc:
                    typer.echo(tr("Model key NOT stored: {error}", error=exc), err=True)
                except SecretError as exc:
                    typer.echo(tr("Model key NOT stored: {error}", error=exc), err=True)
                    raise typer.Exit(2) from exc

    # -- model -----------------------------------------------------------------------------
    suggested = model or (existing.model if existing and existing.provider is provider else None)
    if suggested is None:
        if provider is ProviderKind.OPENAI_COMPATIBLE and local and local[0][2]:
            suggested = local[0][2][0]
        else:
            suggested = DEFAULT_MODELS.get(provider)
    if interactive and model is None and not suggested:
        suggested = typer.prompt(tr("Model"))
    if not suggested:
        typer.echo(tr("Pass --model."), err=True)
        raise typer.Exit(2)
    default_model = ModelChoice(provider=provider, model=suggested)

    # -- price: needed for models the built-in table lacks, or spend caps refuse calls -----
    prices = list(settings.prices)
    model_url = (providers.get(provider) or settings.provider_config(provider)).base_url
    if price_in_d is None and not _price_known(settings, provider, suggested, model_url):
        typer.echo(
            tr(
                "QuestionMe has no price for {provider} / {model}. Without one, its "
                "calls are costed at the highest rate, and most review steps would go over the "
                "per-call spend cap.",
                provider=provider.value,
                model=suggested,
            )
        )
        if interactive:
            answer_in = typer.prompt(
                "  " + tr("Dollars per million input tokens (Enter to skip)"),
                default="",
                show_default=False,
            )
            if answer_in:
                price_in_d = _money(answer_in, tr("input price"))
                price_out_d = _money(
                    typer.prompt("  " + tr("Dollars per million output tokens")),
                    tr("output price"),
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
            tr(
                "Free data works without sign-ups. Optional keys (FRED, BLS, BEA, FINRA) add "
                "higher limits and a few extra datasets: `questionme setup --more-keys`."
            )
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
        typer.echo(tr("SEC EDGAR asks every automated client for a contact name and email."))
        name = typer.prompt("  " + tr("Contact name"), default=name or "") or None
        email = typer.prompt("  " + tr("Contact email"), default=email or "") or None
    if name and email:
        try:
            sec = SecEdgarContact(name=name, email=email)
        except ValueError as exc:
            typer.echo(tr("SEC contact not saved: {error}", error=exc), err=True)
            raise typer.Exit(2) from exc
        if from_git:
            # It leaves this computer with every EDGAR request, so say where it came from.
            typer.echo(
                tr(
                    "SEC contact: {name} <{email}>, from your git settings. SEC EDGAR receives "
                    "it with every lookup (the SEC asks automated clients for one). Change it "
                    "with --sec-name and --sec-email.",
                    name=sec.name,
                    email=sec.email,
                )
            )
    else:
        sec = None
        typer.echo(tr("SEC contact: not set (EDGAR lookups stay off until it is)."))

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
            typer.echo(tr("Refused backup folder: {error}", error=exc), err=True)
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
            "display": display,
        }
    )
    try:
        new = type(new).model_validate(new.model_dump())
        path = save_settings(new, base, known_secrets=secrets.known_values())
    except (SettingsError, ValueError) as exc:
        typer.echo(tr("Settings not saved: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc

    typer.echo("")
    typer.echo(tr("Saved settings to {path}", path=path))
    typer.echo(
        "  " + tr("model: {provider} / {model}", provider=provider.value, model=default_model.model)
    )
    typer.echo(
        "  "
        + tr(
            "language: {language} (change with `questionme settings set language`)",
            language=LANGUAGES[display.language],
        )
    )
    monthly = tr("none") if spend.monthly_usd is None else f"${spend.monthly_usd}"
    per_call = tr("none") if spend.per_call_usd is None else f"${spend.per_call_usd}"
    typer.echo(
        "  "
        + tr(
            "spend caps: {review} per review, {monthly} per month, {call} per call "
            "(change with --review-cap / --monthly-cap)",
            review=f"${spend.per_review_usd}",
            monthly=monthly,
            call=per_call,
        )
    )
    if not _price_known(new, provider, default_model.model, model_url):
        typer.echo(
            "  "
            + tr(
                "price: unknown, so calls are costed at the highest rate (set it with "
                "--price-in and --price-out, from your provider's price page)"
            )
        )
    if backup.folder is not None:
        typer.echo(
            "  "
            + tr(
                "backups: {folder} (`questionme backup schedule` turns them on)",
                folder=backup.folder,
            )
        )
    else:
        typer.echo("  " + tr("backups: not set (add a folder with --backup-dir)"))

    # -- test call -------------------------------------------------------------------------
    if check is None:
        check = interactive  # one short call; its cost is shown
    check_failed = False
    if check:
        error = _test_call(base, new, secrets)
        error = _replace_refused_key(error, base, new, secrets, interactive=interactive)
        check_failed = error is not None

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
        model_works=not check_failed,
    )
    if check_failed:
        raise typer.Exit(1)


def _test_call(base: Path, settings: Any, secrets: SecretStore) -> Exception | None:
    """One short call to prove the model and its key work. Says how it went; returns the
    error when it failed."""
    import asyncio

    from questionme.config.settings import SettingsError
    from questionme.models.base import ModelError
    from questionme.models.registry import build_client
    from questionme.store import Store

    try:
        with Store.open(base) as store:
            client = build_client(store, settings, secrets)
            call = asyncio.run(
                client.ask("setup:check", "Reply with the word OK.", max_tokens=1024, timeout_s=60)
            )
    except (ModelError, SettingsError) as exc:
        typer.echo(tr("Test call failed: {error}", error=exc), err=True)
        return exc
    typer.echo(tr("Test call worked: {cost}", cost=call.cost_line))
    note = answered_as_note(
        settings.model_for("setup:check").model, call.response.model, setup_hint=True
    )
    if note:
        typer.echo(note)
    return None


#: How many new keys setup takes in one run after the provider refuses one.
_KEY_TRIES = 3


def _replace_refused_key(
    error: Exception | None,
    base: Path,
    settings: Any,
    secrets: SecretStore,
    *,
    interactive: bool,
) -> Exception | None:
    """When the provider refused the key (HTTP 401), ask for the right one there and then,
    store it and test again; without a terminal, say the one command that does it. Before
    this, a refused key stayed in the keychain and setup kept using it, so running setup
    again never fixed it. Returns the error that is left, if any."""
    from questionme.config.secrets import KeychainUnavailableError, SecretError, SecretSource
    from questionme.config.settings import PROVIDER_SECRET

    provider = settings.model_for("setup:check").provider
    name = PROVIDER_SECRET.get(provider)
    tries = 0
    while name is not None and getattr(error, "status_code", None) == 401:
        found = secrets.get(name)
        if found is not None and found.source is SecretSource.ENV:
            # A new key in the keychain would change nothing: the variable is read first.
            typer.echo(
                tr(
                    "{provider} did not accept the key in your {where}. It is used before the "
                    "keychain, so correct it there or unset it, then run `questionme setup` "
                    "again.",
                    provider=provider.value,
                    where=found.where,
                ),
                err=True,
            )
            return error
        if not interactive or tries >= _KEY_TRIES:
            typer.echo(
                tr(
                    "{provider} did not accept the key. Replace it with `questionme setup "
                    "--replace-key`.",
                    provider=provider.value,
                ),
                err=True,
            )
            return error
        key = typer.prompt(
            tr(
                "{provider} did not accept the key. Paste the right {provider} API key "
                "(Enter to leave it for now)",
                provider=provider.value,
            ),
            hide_input=True,
            default="",
            show_default=False,
        ).strip()
        if not key:
            typer.echo(tr("Replace it later with `questionme setup --replace-key`."))
            return error
        if provider is ProviderKind.ANTHROPIC and not key.startswith("sk-ant-"):
            typer.echo(tr("Note: Anthropic keys usually start with sk-ant-."))
        try:
            secrets.set(name, key)
        except (KeychainUnavailableError, SecretError) as exc:
            typer.echo(tr("Model key NOT stored: {error}", error=exc), err=True)
            return error
        typer.echo(
            tr(
                "Model key: stored in the system keychain ({keychain}).",
                keychain=secrets.keychain_name(),
            )
        )
        tries += 1
        error = _test_call(base, settings, secrets)
    return error


def answered_as_note(configured: str, answered: str, *, setup_hint: bool = False) -> str | None:
    """A note when a server answers under another name than the model in settings (not a
    dated version of it), else ``None``. Exam passes are stored for the name that answered,
    and reviews look for passes by the name in settings, so domains would stay off."""
    from questionme.review.loop import is_version_of

    if is_version_of(answered, configured):
        return None
    fix = (
        tr(
            "Run setup again with --model {answered} (and its --price-in and --price-out)",
            answered=answered,
        )
        if setup_hint
        else tr(
            "Run `questionme setup --model {answered}` (with its --price-in and --price-out)",
            answered=answered,
        )
    )
    return "  " + tr(
        "Note: the server answered as {answered}, not {configured}. Exam passes are kept for "
        "the model that answered, and reviews look for passes by the name in your settings, "
        "so they would not count. {fix} so the two match.",
        answered=repr(answered),
        configured=repr(configured),
        fix=fix,
    )


def _choose_language(settings: Any, base: Path, language: str | None, *, interactive: bool) -> Any:
    """The interface language: ``--language``, else the saved one, else English. Setup asks
    only when the computer itself is set to Chinese and no language is saved yet (the one
    case with a real choice to make); the rest of setup is then shown in the answer.
    Returns the display settings to save."""
    from questionme.i18n import ZH_CN, normalize, saved_language, set_language, system_language

    display = settings.display
    chosen = normalize(language) if language else None
    if (
        chosen is None
        and interactive
        and saved_language(base) is None
        and system_language() == ZH_CN
    ):
        use_chinese = typer.confirm(
            "Show QuestionMe in Simplified Chinese? / 使用简体中文显示 QuestionMe？",  # noqa: RUF001
            default=True,
        )
        chosen = ZH_CN if use_chinese else "en"
    if chosen is not None:
        display = display.model_copy(update={"language": chosen})
    set_language(display.language)
    return display


def _price_known(settings: Any, provider: ProviderKind, model: str, base_url: str | None) -> bool:
    """Whether calls to ``model`` have a real price (built in, set by you, or local)."""
    from questionme.models.client import price_table_from

    return price_table_from(settings).lookup(provider.value, model, base_url=base_url) is not None


#: Optional keys for free data sources: (secret, label, prompt).
_FREE_DATA_KEYS: tuple[tuple[str, str, str], ...] = (
    (
        "fred_api_key",
        N_("FRED key"),
        N_(
            "FRED API key (optional: adds metadata, search and past vintages; free from "
            "fred.stlouisfed.org; Enter to skip)"
        ),
    ),
    (
        "bls_api_key",
        N_("BLS key"),
        N_(
            "BLS API key (optional: higher daily limit; free from "
            "data.bls.gov/registrationEngine; Enter to skip)"
        ),
    ),
    (
        "bea_api_key",
        N_("BEA UserID"),
        N_(
            "BEA UserID (optional: BEA's own tables; FRED mirrors the main ones without it; "
            "free from apps.bea.gov/API/signup; Enter to skip)"
        ),
    ),
    (
        "finra_client_id",
        N_("FINRA client id"),
        N_(
            "FINRA API client id (optional: FINRA's query API; the public short-volume and "
            "short-interest files need none; Enter to skip)"
        ),
    ),
    (
        "finra_client_secret",
        N_("FINRA client secret"),
        N_("FINRA API client secret (Enter to skip)"),
    ),
)


def _offer_keychain_copy(secrets: SecretStore, found: Any, *, interactive: bool) -> None:
    """A key only in the shell's environment is invisible to the background scheduler and
    to Claude's apps, which start without that environment. Offer to keep a copy in the
    keychain (asked, since it copies a secret somewhere new)."""
    from questionme.config.secrets import KeychainUnavailableError, SecretError

    unseen = tr("the background scheduler and Claude's apps cannot see it")
    if not interactive:
        typer.echo(
            tr(
                "Note: {unseen}. To fix: {command}",
                unseen=unseen,
                command=f'echo "${found.env_var}" | questionme setup --key-stdin',
            )
        )
        return
    if not typer.confirm(
        tr(
            "It is only in your shell, so {unseen}. Keep a copy in the system keychain?",
            unseen=unseen,
        ),
        default=True,
    ):
        return
    try:
        secrets.set(found.name, found.value.get_secret_value())
        typer.echo(
            tr(
                "Model key: copied to the system keychain ({keychain}).",
                keychain=secrets.keychain_name(),
            )
        )
    except (KeychainUnavailableError, SecretError) as exc:
        typer.echo(tr("Model key NOT copied: {error}", error=exc), err=True)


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
    label = tr(label)
    if found is not None:
        typer.echo(tr("{label}: using the one in your {where}.", label=label, where=found.where))
        return
    if not interactive:
        return  # optional: say nothing about keys the user never asked for
    value = typer.prompt(tr(ask), hide_input=True, default="", show_default=False)
    if not value:
        return
    try:
        secrets.set(name, value)
        typer.echo(tr("{label}: stored in the system keychain.", label=label))
    except (KeychainUnavailableError, SecretError) as exc:
        typer.echo(tr("{label} NOT stored: {error}", label=label, error=exc), err=True)


# --------------------------------------------------------------------------------------
# After the model: Mingstreet, Claude, the scheduler, notifications, exams, health
# --------------------------------------------------------------------------------------


def _connect_mingstreet(
    settings: Any,
    base: Path,
    secrets: SecretStore,
    *,
    url: str | None,
    enabled: bool | None,
    interactive: bool,
) -> Any:
    """Point QuestionMe at Mingstreet and sign in once. Returns the (saved) settings.

    ``enabled`` is ``--mingstreet``: ``None`` (not given) does this only when Mingstreet is
    connected already or its add-on is installed (:func:`questionme.onboarding.mingstreet.
    offered`), so nobody else is asked about it."""
    import asyncio
    import webbrowser

    from questionme.config.settings import save_settings
    from questionme.connectors.base import ConnectorError
    from questionme.onboarding import mingstreet as ms

    if enabled is False:
        return settings
    if enabled is None and not url and not ms.offered(settings):
        # Mingstreet is one person's site: nobody else is asked about it or told it is off.
        return settings
    typer.echo("")
    if not ms.supported(settings):
        typer.echo(
            tr(
                "Mingstreet: this version cannot keep connectors in settings yet, so scheduled "
                "sweeps and Top Picks follow-ups stay off."
            )
        )
        return settings
    existing = ms.current(settings)
    if existing is not None and existing.transport == "stdio" and not url:
        typer.echo(tr("Mingstreet: connected through the local program you set up (kept as is)."))
        return settings
    address = url or (existing.url if existing else None) or ms.detect_url()
    if address and not url and not existing:
        typer.echo(tr("Mingstreet: found its address in Claude Code ({address}).", address=address))
    if address is None and interactive:
        address = (
            typer.prompt(
                tr("Mingstreet MCP address (the one Claude uses; Enter to skip)"),
                default="",
                show_default=False,
            ).strip()
            or None
        )
    if address is None:
        typer.echo(
            tr(
                "Mingstreet: not connected, so scheduled sweeps and Top Picks follow-ups stay "
                "off. Connect it with `questionme setup --mingstreet-url <its MCP address>`."
            )
        )
        return settings
    try:
        updated = ms.with_mingstreet(settings, address)
    except ValueError as exc:
        typer.echo(tr("Mingstreet: not connected: {error}", error=exc), err=True)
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
                tr(
                    "Mingstreet: added, but it needs one browser sign-in. Run `questionme setup` "
                    "in a terminal to do it."
                )
            )
            return updated
        typer.echo(tr("Mingstreet: opening your browser to sign in (once; it stays signed in)."))
        try:
            from questionme.connectors.oauth import sign_in

            asyncio.run(sign_in(cfg, open_browser=webbrowser.open))
        except (ConnectorError, OSError) as exc:
            typer.echo(tr("Mingstreet: sign-in did not finish: {error}", error=exc), err=True)
            return updated
        except Exception as exc:
            typer.echo(
                tr("Mingstreet: sign-in did not finish: {error}", error=type(exc).__name__),
                err=True,
            )
            return updated
    try:
        status = asyncio.run(ms.check(cfg))
    except Exception as exc:
        typer.echo(
            tr("Mingstreet: connected, but a test read failed: {error}", error=exc), err=True
        )
        return updated
    typer.echo(tr("Mingstreet: connected ({status}).", status=status))
    return updated


def _background_steps(
    settings: Any,
    base: Path,
    *,
    claude: bool,
    schedule: bool,
    exams: bool | None,
    interactive: bool,
    model_works: bool = True,
) -> None:
    from questionme.onboarding import steps
    from questionme.onboarding.doctor import Context, run_checks
    from questionme.onboarding.install import INSTALL_COMMAND, ephemeral_install

    results: list[steps.StepResult] = []
    lasting = not ephemeral_install()
    if (claude or schedule) and not lasting:
        typer.echo(
            tr(
                "This QuestionMe runs from a temporary environment, so Claude and the scheduler "
                "are not pointed at it. {hint}",
                hint=tr(
                    "Install it to a lasting place first, for example with `{command}` "
                    "(or `uv sync` in a clone, then `uv run questionme setup`).",
                    command=INSTALL_COMMAND,
                ),
            )
        )
    if claude and lasting:
        results += steps.register_with_claude()
    if schedule and lasting:
        results.append(steps.install_scheduler())
    install_notifier = (
        interactive
        and steps.brew_can_install_notifier()
        and typer.confirm(
            tr(
                "Install terminal-notifier with Homebrew, so clicking a notification opens your "
                "questions?"
            ),
            default=True,
        )
    )
    notifier = steps.clickable_notifications(install=install_notifier)
    if notifier is not None:
        results.append(notifier)
    todo = steps.exams_to_take(settings, base) if exams is not False else {}
    to_take = sum(todo.values())
    if exams is not False and not to_take and steps.published_spare(settings, base):
        results.append(
            steps.StepResult(
                "Exams",
                True,
                tr(
                    "not needed: every topic is on, counting the runs published with QuestionMe "
                    "for your model (`questionme exams` shows them)"
                ),
            )
        )
    if to_take and not model_works:
        # Every exam call would fail the same way, and a run that scores nothing reads as
        # "not passed" until it is taken again.
        results.append(
            steps.StepResult(
                "Exams",
                False,
                tr(
                    "not started, because the test call failed. Fix the model, or replace its "
                    "key with `questionme setup --replace-key`, then `questionme exams run`"
                ),
            )
        )
    elif to_take:
        take = exams
        if take is None and interactive:
            typer.echo(steps.exams_why())
            note = steps.shipped_note(settings)
            if note:
                typer.echo(note)
            estimate = steps.exams_estimate(settings, base)
            # No by default: exams cost real money (about $25 on Claude Opus 5.5), and most
            # people never need them because results ship with QuestionMe for their model.
            take = typer.confirm(
                tr(
                    "Take the exams now, in the background? {count} questions, one model call "
                    "each, about ${cost} at your model's prices; your spend caps apply. Until "
                    "a domain's exam passes, reviews skip it.",
                    count=to_take,
                    cost=dollars(estimate),
                )
                if estimate
                else tr(
                    "Take the exams now, in the background? {count} questions, one model call "
                    "each; your spend caps apply. Until a domain's exam passes, reviews skip it.",
                    count=to_take,
                ),
                default=False,
            )
        if take:
            results.append(steps.start_exams_in_background(base))
        else:
            results.append(
                steps.StepResult("Exams", False, tr("not taken yet: `questionme exams run`"))
            )
    if results:
        typer.echo("")
        for result in results:
            typer.echo(result.line())
    typer.echo("")
    typer.echo(tr("Health check (`questionme doctor` shows this any time):"))
    from questionme.schedule.install import loaded

    for check in run_checks(Context(base=base, scheduler_loaded=loaded)):
        typer.echo("  " + check.line().replace("\n", "\n  "))
