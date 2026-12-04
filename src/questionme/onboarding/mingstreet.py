"""Connecting QuestionMe to the Mingstreet MCP server.

Mingstreet is one person's site, so setup and doctor bring it up only for that person:
when Mingstreet is already connected, when an add-on installed into QuestionMe brings it
(the private ``questionme-mingstreet`` package does), or when it is asked for with
``questionme setup --mingstreet`` or ``--mingstreet-url``. Everyone else never sees it.

The address is found, not asked for, when Claude Code already knows it (``claude mcp
list``). Mingstreet takes a browser sign-in rather than a key: setup does it once and the
token lives in the keychain (``connectors.oauth``). The read allowlist is the preset in
``connectors.mingstreet``; a list you narrowed in settings is kept.
"""

from __future__ import annotations

import contextlib
import re
import subprocess
from collections.abc import Callable, Sequence
from typing import Any

from questionme.connectors.mcp_client import McpServerConfig, mcp_locator
from questionme.connectors.mingstreet import SERVER_NAME, server_config
from questionme.i18n import tr
from questionme.onboarding.claude import find_claude_cli

Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]

_URL = re.compile(r"https://[^\s)\]'\"<>]+")


def _run(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed program and arguments, no shell
        list(argv), capture_output=True, text=True, timeout=60, check=False
    )


def detect_url(*, claude: str | None = None, run: Runner = _run) -> str | None:
    """Mingstreet's MCP address as Claude Code lists it, if Claude Code has it."""
    claude = claude or find_claude_cli()
    if claude is None:
        return None
    try:
        out = run([claude, "mcp", "list"])
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    found: list[tuple[int, str]] = []
    for line in out.stdout.splitlines():
        if SERVER_NAME not in line.lower():
            continue
        url = _URL.search(line)
        if url is None:
            continue
        # A server named exactly Mingstreet wins over one that only has the word in its
        # name (``mingstreet-dev``) or its address.
        name = line.split(": ", 1)[0].strip().lower().removeprefix("claude.ai ").strip()
        rank = 0 if name == SERVER_NAME else 1 if SERVER_NAME in name else 2
        found.append((rank, url.group(0).rstrip(".,;:")))
    return min(found, key=lambda f: f[0])[1] if found else None


def addon_installed() -> bool:
    """Whether an add-on installed into QuestionMe brings Mingstreet: a package other than
    QuestionMe with an entry point named ``mingstreet`` in a ``questionme.*`` group. The
    private ``questionme-mingstreet`` package has one (its ``questionme.plan_sources``
    entry); nothing public does."""
    from importlib import metadata

    try:
        found = metadata.entry_points()
    except Exception:
        return False
    for ep in found:
        if ep.name != SERVER_NAME or not ep.group.startswith("questionme."):
            continue
        dist = getattr(ep, "dist", None)
        name = (dist.metadata["Name"] or "").lower() if dist is not None else ""
        if name != "questionme":
            return True
    return False


def offered(settings: Any) -> bool:
    """Whether setup and doctor bring Mingstreet up without being asked: it is connected
    already, or an add-on brings it (:func:`addon_installed`). For everyone else it never
    comes up."""
    if supported(settings) and current(settings) is not None:
        return True
    return addon_installed()


def offered_here(base: Any = None) -> bool:
    """:func:`offered` for the settings saved in ``base`` (the data folder by default). When
    they cannot be read, whether the add-on is installed."""
    from questionme.config.settings import load_settings

    try:
        return offered(load_settings(base))
    except Exception:
        return addon_installed()


#: The source the Mingstreet jobs read (``Job.needs_source``).
SOURCE = f"mcp:{SERVER_NAME}"


def supported(settings: Any) -> bool:
    """True when this version's settings can hold connectors."""
    return "connectors" in type(settings).model_fields


def current(settings: Any) -> McpServerConfig | None:
    from questionme.connectors.registry import connector_settings

    conn = connector_settings(settings) if supported(settings) else None
    if conn is None:
        return None
    return next((s for s in conn.mcp_servers if s.name == SERVER_NAME), None)


def with_mingstreet(settings: Any, url: str) -> Any:
    """``settings`` with the Mingstreet server at ``url`` (OAuth sign-in, preset allowlist,
    or the allowlist you already narrowed)."""
    from questionme.connectors import ConnectorSettings
    from questionme.connectors.registry import connector_settings

    if not supported(settings):
        raise ValueError(
            tr("this version of QuestionMe cannot keep connectors in its settings yet")
        )
    conn = connector_settings(settings) or ConnectorSettings()
    existing = next((s for s in conn.mcp_servers if s.name == SERVER_NAME), None)
    if existing is not None and existing.transport == "http":
        # Keep everything you set (headers, timeouts, allowlist); change only the address.
        # A server you gave a header key keeps using it rather than a browser sign-in.
        auth = existing.auth if existing.header_secrets else "oauth"
        cfg = existing.model_copy(update={"url": url, "auth": auth})
    else:
        cfg = server_config(
            url=url, allowed_tools=list(existing.allowed_tools) if existing else None
        ).model_copy(update={"auth": "oauth"})
    cfg = McpServerConfig.model_validate(cfg.model_dump())  # re-check the url
    servers = [s for s in conn.mcp_servers if s.name != SERVER_NAME] + [cfg]
    conn = conn.model_copy(update={"mcp_servers": servers})
    connectors: Any = conn.model_dump(mode="json")
    field = type(settings).model_fields["connectors"]
    if field.annotation is ConnectorSettings:
        connectors = conn
    return settings.model_copy(update={"connectors": connectors})


def signed_in(cfg: McpServerConfig) -> bool:
    from questionme.connectors.oauth import KeychainKeyValue, TokenStore

    if cfg.auth != "oauth":
        return True
    try:
        return TokenStore(cfg.name, KeychainKeyValue(), url=cfg.url).signed_in()
    except Exception:
        return False


def forget_sign_in(cfg: McpServerConfig) -> None:
    """Drop the stored sign-in for ``cfg``'s server name (its address changed): the old
    server's token must never be sent to a new address."""
    from questionme.connectors.oauth import KeychainKeyValue, TokenStore

    # Nothing stored, or no keychain: nothing to forget.
    with contextlib.suppress(Exception):
        TokenStore(cfg.name, KeychainKeyValue()).forget()


async def check(cfg: McpServerConfig) -> str:
    """One read (data health) to prove the connection works. Returns a short status."""
    from questionme.config.secrets import SecretStore
    from questionme.connectors.mcp_client import McpConnector

    store = SecretStore()
    lookup = getattr(store, "lookup", None)
    kwargs: dict[str, Any] = {"secrets": lookup} if callable(lookup) else {}
    item = await McpConnector(cfg, **kwargs).fetch(
        mcp_locator(SERVER_NAME, "get_data_health", {"problems_only": True})
    )
    as_of = item.source.as_of
    return tr("data as of {time} UTC", time=f"{as_of:%Y-%m-%d %H:%M}") if as_of else tr("connected")
