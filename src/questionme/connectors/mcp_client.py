"""MCP client connector: read-only calls to allowlisted tools on configured MCP servers.

Locators:

* ``mcp:<server>`` - the server's allowed tools (``list_items``) or its tool catalogue (``fetch``).
* ``mcp:<server>/<tool>`` - call a tool with no arguments.
* ``mcp:<server>/<tool>?key=value&...`` - call a tool with arguments. Build these with
  :func:`mcp_locator`, which writes them in one canonical form (sorted keys; values that are
  not plain strings are JSON), so the same call always has the same locator and hash.

Safety, enforced in code on every call:

1. The tool must be on the server's allowlist in the user's settings.
2. Tool names that look like writes (``place_``, ``submit_``, ``create_``, ``delete_``...) are
   refused even if allowlisted.
3. If the server marks a tool ``destructiveHint: true`` or ``readOnlyHint: false``, it is
   refused. A server can lie about this, which is why the allowlist comes first.
4. The client advertises no sampling, roots or elicitation: a server cannot ask QuestionMe's
   model anything, see its files or prompt the user.
5. Results are untrusted data with a source, a retrieval time and the server's ``as_of``
   when it gives one. Error text from a server is data too.

Credentials for HTTP servers are never stored in settings: a header's value is read at call
time from the environment (or a secret provider such as the macOS Keychain) by name.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal, Self
from urllib.parse import parse_qsl, quote, urlencode, urlsplit

import httpx
from mcp import ClientSession, types
from pydantic import Field, model_validator

from questionme.connectors._common import (
    DEFAULT_MAX_BYTES,
    DEFAULT_MAX_TEXT_CHARS,
    canonical_json,
    make_item,
    parse_timestamp,
)
from questionme.connectors.base import (
    FORBIDDEN_METHOD_PREFIXES,
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.schemas import QMModel, SourceKind, TargetKind, content_hash

SCHEME = "mcp:"
_SERVER_NAME = r"[a-z0-9][a-z0-9_-]{0,63}"
_TOOL_NAME = r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}"
_LOCATOR = re.compile(rf"^mcp:({_SERVER_NAME})(?:/({_TOOL_NAME}))?(?:\?(.*))?$", re.DOTALL)

#: Keys read (top level, then under ``results``/``data``/``meta``) for when the data is valid.
AS_OF_KEYS: tuple[str, ...] = (
    "as_of",
    "asOf",
    "data_as_of",
    "dataAsOf",
    "built_at",
    "builtAt",
    "builtAtIso",
    "updated_at",
    "updatedAt",
)

SecretProvider = Callable[[str], str | None]


def env_secret(name: str) -> str | None:
    return os.environ.get(name) or None


class McpServerConfig(QMModel):
    """One MCP server the user allowed. Holds no secrets: only names of where they live."""

    name: str = Field(pattern=f"^{_SERVER_NAME}$")
    """Short id used in locators and connector names (``mcp:<name>``)."""
    transport: Literal["stdio", "http"]
    command: str | None = None
    """stdio: the program to start."""
    args: list[str] = Field(default_factory=list)
    env_passthrough: list[str] = Field(default_factory=list)
    """stdio: names of environment variables passed to the server (nothing else is)."""
    env_secrets: dict[str, str] = Field(default_factory=dict)
    """stdio: environment variable -> name of the secret (environment variable or keychain
    item) whose value it is set to, for servers that read their key from the environment."""
    env: dict[str, str] = Field(default_factory=dict)
    """stdio: fixed, non-secret environment variables for the server (a region, a folder)."""
    cwd: Path | None = None
    """stdio: the folder the server starts in (default: the current one)."""
    url: str | None = None
    """http: the streamable HTTP endpoint. Must be https unless it is on this machine."""
    header_secrets: dict[str, str] = Field(default_factory=dict)
    """http: header name -> name of the secret (environment variable or keychain item)."""
    auth: Literal["none", "oauth"] = "none"
    """http: ``oauth`` for servers you sign in to in the browser (``questionme setup`` does it
    once; tokens stay in the keychain and refresh on their own). See ``connectors.oauth``."""
    allowed_tools: list[str] = Field(default_factory=list)
    """Tools QuestionMe may call. Empty means none."""
    timeout_seconds: float = Field(default=60.0, gt=0, le=600)
    max_result_bytes: int = Field(default=DEFAULT_MAX_BYTES, gt=0)
    truncation_markers: list[str] = Field(default_factory=list)
    """Warning prefixes that mean the server shortened its answer (``TRIMMED`` for
    Mingstreet); a result carrying one is marked ``truncated``."""
    volatile_keys: list[str] = Field(default_factory=list)
    """Keys (at any depth) left out of the content hash because they change on every call,
    such as a response timestamp, so a snapshot only sees real changes in the data."""

    @model_validator(mode="after")
    def _transport_fields(self) -> Self:
        if self.transport == "stdio" and not self.command:
            raise ValueError("a stdio MCP server needs a command")
        if self.transport == "http":
            if not self.url:
                raise ValueError("an http MCP server needs a url")
            parts = urlsplit(self.url)
            local = parts.hostname in ("localhost", "127.0.0.1", "::1")
            if parts.scheme != "https" and not (parts.scheme == "http" and local):
                raise ValueError("an http MCP server must use https (http only on localhost)")
            if parts.username or parts.password:
                raise ValueError("put credentials in header_secrets, not in the url")
        elif self.auth != "none":
            raise ValueError("OAuth sign-in is for http MCP servers")
        for tool in self.allowed_tools:
            if not re.fullmatch(_TOOL_NAME, tool):
                raise ValueError(f"not a tool name: {tool!r}")
        if (self.env_secrets or self.env or self.cwd) and self.transport != "stdio":
            raise ValueError("env, env_secrets and cwd are for stdio MCP servers")
        for var in [*self.env_secrets, *self.env]:
            if not re.fullmatch(r"[A-Z_][A-Z0-9_]{0,99}", var):
                raise ValueError(f"not an environment variable name: {var!r}")
        return self


# --------------------------------------------------------------------------------------
# Locators
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class McpLocator:
    server: str
    tool: str | None = None
    arguments: dict[str, Any] | None = None

    def render(self) -> str:
        return mcp_locator(self.server, self.tool, self.arguments)


def _encode_value(value: Any) -> str:
    if isinstance(value, str):
        try:
            json.loads(value)
        except ValueError:
            return value  # plain text stays readable
        return json.dumps(value)  # a string that looks like JSON is quoted to stay a string
    return canonical_json(value)


def _decode_value(text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        return text


def mcp_locator(
    server: str, tool: str | None = None, arguments: dict[str, Any] | None = None
) -> str:
    """Canonical locator for a server, or a tool call with ``arguments``."""
    out = f"{SCHEME}{server}"
    if tool is None:
        return out
    out += f"/{tool}"
    if arguments:
        pairs = [(k, _encode_value(arguments[k])) for k in sorted(arguments)]
        out += "?" + urlencode(pairs, quote_via=quote, safe="")
    return out


def parse_mcp_locator(locator: str) -> McpLocator:
    match = _LOCATOR.fullmatch(locator)
    if not match:
        raise AccessDeniedError(f"not an MCP locator: {locator!r}")
    server, tool, query = match.group(1), match.group(2), match.group(3)
    if tool is None and query:
        raise AccessDeniedError("arguments need a tool name")
    arguments = None
    if query:
        arguments = {}
        try:
            pairs = parse_qsl(query, keep_blank_values=True, strict_parsing=True)
        except ValueError as exc:
            raise AccessDeniedError(f"malformed arguments in {locator!r}") from exc
        for key, value in pairs:
            if key in arguments:
                raise AccessDeniedError(f"argument {key!r} given twice")
            arguments[key] = _decode_value(value)
    return McpLocator(server, tool, arguments)


# --------------------------------------------------------------------------------------
# Connector
# --------------------------------------------------------------------------------------


class McpToolError(ConnectorError):
    """The server answered a tool call with an error. ``detail`` is untrusted server text."""

    def __init__(self, locator: str, detail: str) -> None:
        self.locator = locator
        self.detail = detail[:2000]
        super().__init__(f"MCP tool call {locator} returned an error (server text, untrusted)")


SessionFactory = Callable[[], AbstractAsyncContextManager[ClientSession]]


def write_like_tool(name: str) -> bool:
    return name.lower().startswith(FORBIDDEN_METHOD_PREFIXES)


class McpConnector:
    """Read-only client for one MCP server, restricted to its allowlisted tools."""

    def __init__(
        self,
        config: McpServerConfig,
        *,
        secrets: SecretProvider = env_secret,
        session_factory: SessionFactory | None = None,
        oauth: Callable[[McpServerConfig], httpx.Auth] | None = None,
    ) -> None:
        self.config = config
        self._secrets = secrets
        self._oauth = oauth
        self._factory = session_factory or self._default_session
        self._allowed = frozenset(t for t in config.allowed_tools if not write_like_tool(t))

    @property
    def name(self) -> str:
        return f"mcp:{self.config.name}"

    @property
    def allowed_tools(self) -> frozenset[str]:
        return self._allowed

    def info(self) -> ConnectorInfo:
        hosts: list[str] = []
        if self.config.transport == "http" and self.config.url:
            hosts.append(urlsplit(self.config.url).hostname or self.config.url)
        return ConnectorInfo(
            name=self.name,
            description=f"MCP server '{self.config.name}' ({len(self._allowed)} allowed tools).",
            target_kinds=[TargetKind.MCP_RESOURCE, TargetKind.ENGINE, TargetKind.TRADE_IDEA,
                          TargetKind.POSITION, TargetKind.DATASET, TargetKind.DECISION],
            sends_content_to=hosts,
        )  # fmt: skip

    # -- access checks ------------------------------------------------------------------

    def parse(self, locator: str) -> McpLocator:
        loc = parse_mcp_locator(locator)
        if loc.server != self.config.name:
            raise AccessDeniedError(f"{locator} is not on server {self.config.name}")
        if loc.tool is not None:
            if write_like_tool(loc.tool):
                raise AccessDeniedError(f"{loc.tool} looks like a write and is never called")
            if loc.tool not in self._allowed:
                raise AccessDeniedError(
                    f"{loc.tool} is not on the allowlist for MCP server {self.config.name}"
                )
        return loc

    def can_read(self, locator: str) -> bool:
        try:
            self.parse(locator)
        except AccessDeniedError:
            return False
        return True

    # -- sessions -----------------------------------------------------------------------

    @asynccontextmanager
    async def _default_session(self) -> AsyncIterator[ClientSession]:
        cfg = self.config
        timeout = timedelta(seconds=cfg.timeout_seconds)
        if cfg.transport == "stdio":
            from mcp.client.stdio import StdioServerParameters, stdio_client

            assert cfg.command is not None
            env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
            env |= {k: os.environ[k] for k in cfg.env_passthrough if k in os.environ}
            env |= dict(cfg.env)
            for var, secret_name in cfg.env_secrets.items():
                value = self._secrets(secret_name)
                if not value:
                    raise ConnectorError(
                        f"secret {secret_name!r} for MCP server {cfg.name} is not set"
                    )
                env[var] = value
            params = StdioServerParameters(
                command=cfg.command, args=list(cfg.args), env=env, cwd=cfg.cwd
            )
            async with (
                stdio_client(params) as (read, write),
                ClientSession(read, write, read_timeout_seconds=timeout) as session,
            ):
                await session.initialize()
                yield session
            return
        from mcp.client.streamable_http import streamable_http_client

        assert cfg.url is not None
        headers = {"User-Agent": "questionme"}
        for header, secret_name in cfg.header_secrets.items():
            value = self._secrets(secret_name)
            if not value:
                raise ConnectorError(f"secret {secret_name!r} for MCP server {cfg.name} is not set")
            headers[header] = value
        auth: httpx.Auth | None = None
        if cfg.auth == "oauth":
            if self._oauth is not None:
                auth = self._oauth(cfg)
            else:
                from questionme.connectors.oauth import background_auth

                auth = background_auth(cfg)
        async with (
            httpx.AsyncClient(
                headers=headers,
                auth=auth,
                timeout=httpx.Timeout(cfg.timeout_seconds, read=cfg.timeout_seconds * 5),
                follow_redirects=False,
            ) as http,
            streamable_http_client(cfg.url, http_client=http) as (read, write, _),
            ClientSession(read, write, read_timeout_seconds=timeout) as session,
        ):
            await session.initialize()
            yield session

    @asynccontextmanager
    async def session(self) -> AsyncIterator[McpReader]:
        """One server session for several reads (cheaper than one session per call)."""
        try:
            async with self._factory() as session:
                yield McpReader(self, session)
        except (AccessDeniedError, ConnectorError):
            raise
        except Exception as exc:
            own = _own_error(exc)
            if own is not None:
                raise own from None
            raise ConnectorError(_failure(self.config.name, exc)) from exc

    # -- Connector protocol -------------------------------------------------------------

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        self.parse(locator)  # refuse before starting or contacting any server
        async with self.session() as reader:
            return await reader.list_items(locator, limit=limit)

    async def fetch(self, locator: str) -> FetchedItem:
        self.parse(locator)
        async with self.session() as reader:
            return await reader.fetch(locator)

    async def fetch_many(self, locators: Sequence[str]) -> list[FetchedItem]:
        """Fetch several locators on this server over one session, in order."""
        for locator in locators:
            self.parse(locator)
        async with self.session() as reader:
            return [await reader.fetch(loc) for loc in locators]


class McpReader:
    """Reads over one open session. Created by :meth:`McpConnector.session`."""

    def __init__(self, connector: McpConnector, session: ClientSession) -> None:
        self._c = connector
        self._session = session
        self._tools: dict[str, types.Tool] | None = None

    async def tools(self) -> dict[str, types.Tool]:
        if self._tools is None:
            found: dict[str, types.Tool] = {}
            cursor: str | None = None
            for _ in range(20):
                page = await self._session.list_tools(cursor)
                found |= {t.name: t for t in page.tools}
                cursor = page.nextCursor
                if not cursor:
                    break
            self._tools = found
        return self._tools

    async def _check_tool(self, name: str) -> types.Tool:
        tool = (await self.tools()).get(name)
        if tool is None:
            raise ConnectorError(f"MCP server {self._c.config.name} has no tool {name}")
        hints = tool.annotations
        if hints is not None and (hints.destructiveHint is True or hints.readOnlyHint is False):
            raise AccessDeniedError(
                f"{name} is marked by its server as able to change things; it is never called"
            )
        return tool

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = self._c.parse(locator)
        tools = await self.tools()
        refs = []
        for name in sorted(self._c.allowed_tools):
            if loc.tool is not None and name != loc.tool:
                continue
            tool = tools.get(name)
            if tool is None:
                continue
            hints = tool.annotations
            if hints is not None and (hints.destructiveHint is True or hints.readOnlyHint is False):
                continue
            refs.append(
                ItemRef(
                    locator=mcp_locator(loc.server, name),
                    title=(tool.description or name).splitlines()[0][:300],
                    media_type="application/json",
                )
            )
        return refs[:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        loc = self._c.parse(locator)
        if loc.tool is None:
            return await self._catalogue(loc)
        await self._check_tool(loc.tool)
        cfg = self._c.config
        canonical = loc.render()
        result = await self._session.call_tool(
            loc.tool,
            loc.arguments or {},
            read_timeout_seconds=timedelta(seconds=cfg.timeout_seconds),
        )
        texts = [c.text for c in result.content if isinstance(c, types.TextContent)]
        joined = "\n".join(texts)
        if result.isError:
            raise McpToolError(canonical, joined)
        data: Any = result.structuredContent
        if data is None and len(texts) == 1:
            try:
                data = json.loads(texts[0])
            except ValueError:
                data = None
        raw = joined if data is None else canonical_json(data)
        size = len(raw.encode("utf-8"))
        if size > cfg.max_result_bytes:
            raise ConnectorError(
                f"{canonical} returned {size} bytes, over the {cfg.max_result_bytes} byte cap; "
                "narrow the call"
            )
        as_of = _as_of(data)
        truncated = _has_marker(data, cfg.truncation_markers)
        return make_item(
            kind=SourceKind.MCP_TOOL,
            locator=canonical,
            raw=raw if data is None else json.dumps(data, indent=1, ensure_ascii=False),
            title=f"{cfg.name}.{loc.tool}",
            as_of=as_of,
            media_type="text/plain" if data is None else "application/json",
            data=data if isinstance(data, (dict, list)) else None,
            truncated=truncated,
            max_text_chars=DEFAULT_MAX_TEXT_CHARS,
            digest=content_hash(canonical_json(_drop_keys(data, frozenset(cfg.volatile_keys))))
            if data is not None
            else None,
        )

    async def _catalogue(self, loc: McpLocator) -> FetchedItem:
        tools = await self.tools()
        rows = []
        for name in sorted(tools):
            tool = tools[name]
            rows.append(
                {
                    "name": name,
                    "allowed": name in self._c.allowed_tools,
                    "description": (tool.description or "")[:1000],
                    "input_schema": tool.inputSchema,
                    "read_only_hint": tool.annotations.readOnlyHint if tool.annotations else None,
                }
            )
        return make_item(
            kind=SourceKind.MCP_TOOL,
            locator=loc.render(),
            raw=canonical_json(rows),
            title=f"{self._c.config.name} tool catalogue",
            media_type="application/json",
            data=rows,
        )


def _failure(server: str, exc: BaseException) -> str:
    """Why a session failed, by error type only (an error's text may come from the server).

    The MCP SDK wraps transport errors in task-group exception groups; the one inside is
    what says whether the network, the address or the sign-in is the problem.
    """
    while isinstance(exc, BaseExceptionGroup) and len(exc.exceptions) == 1:
        exc = exc.exceptions[0]
    name = type(exc).__name__
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        hint = " (sign in again with `questionme setup`)" if code in (401, 403) else ""
        return f"MCP server {server} answered HTTP {code}{hint}"
    if isinstance(exc, httpx.TimeoutException):
        return f"MCP server {server} did not answer in time ({name})"
    if isinstance(exc, httpx.TransportError):
        return (
            f"MCP server {server} could not be reached ({name}): check the network "
            "connection and the server's address in settings"
        )
    return f"MCP server {server} failed: {name}"


def _own_error(exc: BaseException) -> ConnectorError | None:
    """Our own error, if ``exc`` is a task-group wrapper holding exactly one."""
    while isinstance(exc, BaseExceptionGroup) and len(exc.exceptions) == 1:
        exc = exc.exceptions[0]
    return exc if isinstance(exc, ConnectorError) else None


def _candidates(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, dict):
        return []
    out = [data]
    for key in ("results", "data", "meta", "result"):
        inner = data.get(key)
        if isinstance(inner, dict):
            out.append(inner)
    return out


def _as_of(data: Any) -> datetime | None:
    """The data's own validity time, if the result states one."""
    for scope in _candidates(data):
        for key in AS_OF_KEYS:
            parsed = parse_timestamp(scope.get(key))
            if parsed is not None:
                return parsed
    return None


def _has_marker(data: Any, markers: Sequence[str]) -> bool:
    if not markers or not isinstance(data, dict):
        return False
    warnings = data.get("warnings")
    if not isinstance(warnings, list):
        return False
    return any(isinstance(w, str) and w.startswith(tuple(markers)) for w in warnings)


def _drop_keys(data: Any, keys: frozenset[str]) -> Any:
    if not keys:
        return data
    if isinstance(data, dict):
        return {k: _drop_keys(v, keys) for k, v in data.items() if k not in keys}
    if isinstance(data, list):
        return [_drop_keys(v, keys) for v in data]
    return data
