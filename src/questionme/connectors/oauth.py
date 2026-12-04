"""Signing in to an MCP server with OAuth, once, and staying signed in.

Some MCP servers (Mingstreet is one) take no API key: you sign in in the browser and the
client keeps a token. ``questionme setup`` does the sign-in once (a browser window, then a
local callback on ``127.0.0.1``); the tokens go to the system keychain, never to a file.
Background reads (the scheduler, reviews) use the stored token and refresh it on their own.
When a fresh sign-in is needed, a background read never opens a browser: it fails with
:class:`SignInNeededError`, which tells you to run ``questionme setup`` again.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Awaitable, Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import TYPE_CHECKING, Any, Protocol
from urllib.parse import parse_qs, urlsplit

from questionme.connectors.base import ConnectorError
from questionme.i18n import tr

if TYPE_CHECKING:
    import httpx
    from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

    from questionme.connectors.mcp_client import McpServerConfig

#: The local port the browser returns to after sign-in. Fixed, so the client registration
#: the server keeps stays valid from one sign-in to the next.
CALLBACK_PORT = 33418
CALLBACK_PATH = "/callback"
SIGN_IN_TIMEOUT_S = 300.0
#: OAuth tokens are longer than API keys.
MAX_TOKEN_JSON = 32_000


class SignInNeededError(ConnectorError):
    """The server needs a fresh browser sign-in, which only ``questionme setup`` does."""


class KeyValue(Protocol):
    """Where tokens live: the system keychain in real use, a dict in tests."""

    def get(self, account: str) -> str | None: ...

    def set(self, account: str, value: str) -> None: ...

    def delete(self, account: str) -> None: ...


class KeychainKeyValue:
    """The system keychain (service ``questionme``), through :mod:`keyring`."""

    def __init__(self, secrets: Any | None = None) -> None:
        from questionme.config.secrets import SecretStore

        self._store = secrets or SecretStore()

    def get(self, account: str) -> str | None:
        return self._store.get_raw(account)

    def set(self, account: str, value: str) -> None:
        self._store.set_raw(account, value, max_length=MAX_TOKEN_JSON)

    def delete(self, account: str) -> None:
        self._store.delete_raw(account)


def same_server(a: str, b: str) -> bool:
    """Whether two MCP server addresses are the same (case of the host and a trailing
    slash aside)."""
    pa, pb = urlsplit(a.strip()), urlsplit(b.strip())
    return (
        pa.scheme.lower() == pb.scheme.lower()
        and (pa.hostname or "").lower() == (pb.hostname or "").lower()
        and pa.port == pb.port
        and pa.path.rstrip("/") == pb.path.rstrip("/")
        and pa.query == pb.query
    )


def same_site(a: str, b: str) -> bool:
    """Whether two addresses are on the same site: same scheme, and the same host or one a
    subdomain of the other (``api.example.com`` and ``example.com``)."""
    pa, pb = urlsplit(a.strip()), urlsplit(b.strip())
    ha, hb = (pa.hostname or "").lower(), (pb.hostname or "").lower()
    return (
        bool(ha and hb)
        and pa.scheme.lower() == pb.scheme.lower()
        and (ha == hb or ha.endswith("." + hb) or hb.endswith("." + ha))
    )


class TokenStore:
    """The MCP SDK's token storage, kept in a :class:`KeyValue` under the server's name.

    It also keeps when the access token expires, so a token loaded later is refreshed before
    it is used instead of being sent, refused, and answered with a new browser sign-in.

    With ``url``, tokens and the client registration are tied to that server address: ones
    saved for another address read as signed out, so changing a server's address never sends
    the old server's token to the new one. (Tokens saved before this was kept carry no
    address: they are used only on the site they signed in to, and the next refresh saves
    the address with them.)
    """

    def __init__(self, server: str, kv: KeyValue, *, url: str | None = None) -> None:
        self.server = server
        self.url = url
        self._kv = kv
        self.discovered: Callable[[], dict[str, Any]] | None = None
        """Set by :func:`build_auth`: the authorization server details found during sign-in,
        saved with the tokens so a later process refreshes at the right token endpoint."""

    @property
    def _tokens_key(self) -> str:
        return f"oauth:{self.server}:tokens"

    @property
    def _client_key(self) -> str:
        return f"oauth:{self.server}:client"

    def _load(self, key: str) -> dict[str, Any] | None:
        raw = self._kv.get(key)
        if not raw:
            return None
        try:
            data = json.loads(raw)
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    def _bound(self, data: dict[str, Any] | None, key: str = "url") -> dict[str, Any] | None:
        """``data`` if it was saved for this store's server address (or carries none)."""
        if data is None or self.url is None:
            return data
        saved = data.get(key)
        if isinstance(saved, str):
            return data if same_server(saved, self.url) else None
        # Saved before the address was kept: the server it signed in to still names itself
        # in the details found at sign-in. Another site is another server.
        server = data.get("server")
        resource = server.get("resource") if isinstance(server, dict) else None
        named = resource.get("resource") if isinstance(resource, dict) else None
        if isinstance(named, str) and not same_site(named, self.url):
            return None
        return data

    def _tokens(self) -> dict[str, Any] | None:
        return self._bound(self._load(self._tokens_key))

    def for_another_server(self) -> bool:
        """True when tokens are kept for a different address than this store's ``url``."""
        data = self._load(self._tokens_key)
        return data is not None and self._bound(data) is None

    async def get_tokens(self) -> OAuthToken | None:
        from mcp.shared.auth import OAuthToken

        data = self._tokens()
        if data is None or not isinstance(data.get("token"), dict):
            return None
        try:
            token = OAuthToken.model_validate(data["token"])
        except ValueError:
            return None
        _redact(token.access_token, token.refresh_token)
        return token

    def expires_at(self) -> float | None:
        data = self._tokens()
        value = data.get("expires_at") if data else None
        return float(value) if isinstance(value, int | float) else None

    def server_details(self) -> dict[str, Any]:
        """The authorization server details saved at sign-in (empty if none)."""
        data = self._tokens()
        found = data.get("server") if data else None
        return found if isinstance(found, dict) else {}

    async def set_tokens(self, tokens: OAuthToken) -> None:
        previous = self._tokens() or {}
        if not tokens.refresh_token:
            # Many servers leave the refresh token out of a refresh answer: the old one
            # still works, and dropping it would force a new browser sign-in.
            old = previous.get("token")
            old_refresh = old.get("refresh_token") if isinstance(old, dict) else None
            if isinstance(old_refresh, str) and old_refresh:
                tokens = tokens.model_copy(update={"refresh_token": old_refresh})
        expires = time.time() + tokens.expires_in if tokens.expires_in else None
        server = (self.discovered() if self.discovered else {}) or previous.get("server") or {}
        payload: dict[str, Any] = {
            "token": tokens.model_dump(mode="json"),
            "expires_at": expires,
            "server": server,
        }
        if self.url is not None:
            payload["url"] = self.url
        _redact(tokens.access_token, tokens.refresh_token)
        self._kv.set(self._tokens_key, json.dumps(payload))

    async def get_client_info(self) -> OAuthClientInformationFull | None:
        from mcp.shared.auth import OAuthClientInformationFull

        data = self._bound(self._load(self._client_key), "questionme_url")
        if data is None:
            return None
        try:
            return OAuthClientInformationFull.model_validate(data)
        except ValueError:
            return None

    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        data = client_info.model_dump(mode="json", exclude_none=True)
        if self.url is not None:
            data["questionme_url"] = self.url  # ignored by the SDK; read by _bound
        self._kv.set(self._client_key, json.dumps(data))

    def signed_in(self) -> bool:
        data = self._tokens()
        token = data.get("token") if data else None
        return isinstance(token, dict) and bool(token.get("access_token"))

    def forget(self) -> None:
        self._kv.delete(self._tokens_key)
        self._kv.delete(self._client_key)


def _redact(*values: str | None) -> None:
    try:
        from questionme.privacy import register_secret  # type: ignore[attr-defined]
    except ImportError:  # pragma: no cover - depends on whether the privacy module is in
        return
    for value in values:
        if value:
            try:
                register_secret(value)
            except Exception:  # noqa: S112  # pragma: no cover - redaction never breaks sign-in
                continue


def redirect_uri(port: int = CALLBACK_PORT) -> str:
    return f"http://127.0.0.1:{port}{CALLBACK_PATH}"


def build_auth(
    config: McpServerConfig,
    store: TokenStore,
    *,
    redirect: Callable[[str], Awaitable[None]] | None = None,
    callback: Callable[[], Awaitable[tuple[str, str | None]]] | None = None,
    port: int = CALLBACK_PORT,
) -> httpx.Auth:
    """An ``httpx.Auth`` for ``config``. Without ``redirect``/``callback`` it never opens
    a browser: a needed sign-in raises :class:`SignInNeededError`."""
    from mcp.client.auth import OAuthClientProvider
    from mcp.shared.auth import OAuthClientMetadata
    from pydantic import AnyUrl

    assert config.url is not None

    async def no_browser(_url: str) -> None:
        raise SignInNeededError(
            tr(
                "MCP server {name} needs you to sign in again: run `questionme setup`",
                name=config.name,
            )
        )

    async def no_callback() -> tuple[str, str | None]:
        raise SignInNeededError(
            tr(
                "MCP server {name} needs you to sign in again: run `questionme setup`",
                name=config.name,
            )
        )

    class Provider(OAuthClientProvider):
        async def _initialize(self) -> None:  # pyright: ignore[reportImplicitOverride]
            await super()._initialize()
            # The SDK does not keep expiry with stored tokens; without it a stale token is
            # sent first and a refusal starts a full browser sign-in instead of a refresh.
            expires = store.expires_at()
            if expires is not None:
                self.context.token_expiry_time = expires
            # Nor the authorization server it found: without it a refresh in a new process
            # goes to <server origin>/token, which is wrong when sign-in lives elsewhere.
            _restore_server(self.context, store.server_details())

        async def _handle_refresh_response(  # pyright: ignore[reportImplicitOverride]
            self, response: httpx.Response
        ) -> bool:
            ok = await super()._handle_refresh_response(response)
            if ok:  # pick up the refresh token kept from before
                self.context.current_tokens = await store.get_tokens()
            return ok

    metadata = OAuthClientMetadata(
        client_name="QuestionMe",
        redirect_uris=[AnyUrl(redirect_uri(port))],
        grant_types=["authorization_code", "refresh_token"],
        response_types=["code"],
        token_endpoint_auth_method="none",  # noqa: S106 - a public client, not a password
    )
    provider = Provider(
        server_url=config.url,
        client_metadata=metadata,
        storage=store,
        redirect_handler=redirect or no_browser,
        callback_handler=callback or no_callback,
        timeout=SIGN_IN_TIMEOUT_S,
    )
    store.discovered = lambda: _server_details(provider.context)
    return provider


def _server_details(context: Any) -> dict[str, Any]:
    details: dict[str, Any] = {}
    if context.oauth_metadata is not None:
        details["metadata"] = context.oauth_metadata.model_dump(mode="json", exclude_none=True)
    if context.protected_resource_metadata is not None:
        details["resource"] = context.protected_resource_metadata.model_dump(
            mode="json", exclude_none=True
        )
    if context.auth_server_url:
        details["auth_server_url"] = context.auth_server_url
    return details


def _restore_server(context: Any, details: dict[str, Any]) -> None:
    from mcp.shared.auth import OAuthMetadata, ProtectedResourceMetadata

    try:
        if context.oauth_metadata is None and isinstance(details.get("metadata"), dict):
            context.oauth_metadata = OAuthMetadata.model_validate(details["metadata"])
        if context.protected_resource_metadata is None and isinstance(
            details.get("resource"), dict
        ):
            context.protected_resource_metadata = ProtectedResourceMetadata.model_validate(
                details["resource"]
            )
    except ValueError:  # saved by another version: discover again on the next refusal
        return
    if not context.auth_server_url and isinstance(details.get("auth_server_url"), str):
        context.auth_server_url = details["auth_server_url"]


def background_auth(config: McpServerConfig) -> httpx.Auth:
    """The auth background reads use: keychain tokens, refreshed as needed, no browser."""
    return build_auth(config, TokenStore(config.name, KeychainKeyValue(), url=config.url))


# --------------------------------------------------------------------------------------
# The one browser sign-in
# --------------------------------------------------------------------------------------


class CallbackServer:
    """A one-shot HTTP server on 127.0.0.1 that catches the browser's return from sign-in."""

    def __init__(self, port: int = CALLBACK_PORT) -> None:
        self.port = port
        self._done = threading.Event()
        self._result: tuple[str | None, str | None, str | None] = (None, None, None)
        self._server: HTTPServer | None = None

    def __enter__(self) -> CallbackServer:
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                url = urlsplit(self.path)
                if url.path != CALLBACK_PATH:
                    self.send_response(404)
                    self.end_headers()
                    return
                query = parse_qs(url.query)
                code = query.get("code", [None])[0]
                state = query.get("state", [None])[0]
                error = query.get("error", [None])[0]
                ok = bool(code) and not error
                body = (
                    "QuestionMe is signed in. You can close this tab."
                    if ok
                    else "Sign-in did not finish. Go back to the terminal."
                ).encode()
                self.send_response(200 if ok else 400)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                if not outer._done.is_set():
                    outer._result = (code, state, error)
                    outer._done.set()

        try:
            self._server = HTTPServer(("127.0.0.1", self.port), Handler)
        except OSError as exc:
            raise ConnectorError(
                tr(
                    "port {port} on this computer is busy, so the sign-in cannot return here "
                    "({error}); close what uses it and run setup again",
                    port=self.port,
                    error=exc.strerror or exc,
                )
            ) from None
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc: object) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()

    def wait_blocking(self, timeout: float = SIGN_IN_TIMEOUT_S) -> tuple[str, str | None]:
        if not self._done.wait(timeout):
            raise ConnectorError(tr("sign-in timed out: nothing came back from the browser"))
        code, state, error = self._result
        if error or not code:
            # Whatever opened the callback URL wrote ``error``: show it as plain text only.
            shown = "".join(c for c in (error or "") if c.isprintable())[:200]
            raise ConnectorError(tr("sign-in was refused: {error}", error=shown or tr("no code")))
        return code, state

    async def wait(self) -> tuple[str, str | None]:
        import anyio

        return await anyio.to_thread.run_sync(self.wait_blocking)


async def sign_in(
    config: McpServerConfig,
    *,
    open_browser: Callable[[str], object],
    kv: KeyValue | None = None,
    port: int = CALLBACK_PORT,
    secrets: Callable[[str], str | None] | None = None,
) -> list[str]:
    """Sign in to ``config`` in the browser and store the tokens. Returns the tools the
    server offers that QuestionMe may call (a check that the session works)."""
    from questionme.connectors.mcp_client import McpConnector

    store = TokenStore(config.name, kv or KeychainKeyValue(), url=config.url)
    if store.for_another_server():
        store.forget()  # a sign-in for another address: never sent to this one
    with CallbackServer(port) as callback:

        async def redirect(url: str) -> None:
            open_browser(url)

        def auth(cfg: McpServerConfig) -> httpx.Auth:
            return build_auth(cfg, store, redirect=redirect, callback=callback.wait, port=port)

        kwargs: dict[str, Any] = {"oauth": auth}
        if secrets is not None:
            kwargs["secrets"] = secrets
        connector = McpConnector(config, **kwargs)
        items = await connector.list_items(f"mcp:{config.name}")
    return [i.locator for i in items]
