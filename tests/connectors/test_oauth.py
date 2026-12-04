"""OAuth sign-in for MCP servers: once in the browser, then refreshed in the background.

Everything runs against an in-process fake authorization server (httpx MockTransport); no
real server is contacted.
"""

from __future__ import annotations

import contextlib
import json
import socket
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlsplit

import anyio
import httpx
import pytest

from questionme.connectors.mcp_client import McpServerConfig
from questionme.connectors.oauth import (
    CallbackServer,
    SignInNeededError,
    TokenStore,
    build_auth,
)

URL = "https://fake-mcp.example/mcp"


class DictKV:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def get(self, account: str) -> str | None:
        return self.data.get(account)

    def set(self, account: str, value: str) -> None:
        self.data[account] = value

    def delete(self, account: str) -> None:
        self.data.pop(account, None)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeAuthServer:
    """Protected resource + authorization server, enough for the MCP SDK's flow."""

    def __init__(
        self, *, auth_base: str = "https://fake-mcp.example", token_path: str = "/token",
        refresh_returns_refresh_token: bool = True,
    ) -> None:  # fmt: skip
        self.valid = {"access-1"}
        self.requests: list[str] = []
        self.refreshes = 0
        self.registrations = 0
        self.auth_base = auth_base
        self.token_path = token_path
        self.rotate = refresh_returns_refresh_token

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.requests.append(f"{request.method} {request.url.host}{path}")
        base = self.auth_base
        if path.startswith("/.well-known/oauth-protected-resource"):
            return httpx.Response(200, json={"resource": URL, "authorization_servers": [base]})
        if path.startswith("/.well-known/oauth-authorization-server") or path.startswith(
            "/.well-known/openid-configuration"
        ):
            return httpx.Response(
                200,
                json={
                    "issuer": base,
                    "authorization_endpoint": f"{base}/authorize",
                    "token_endpoint": f"{base}{self.token_path}",
                    "registration_endpoint": f"{base}/register",
                    "response_types_supported": ["code"],
                    "code_challenge_methods_supported": ["S256"],
                },
            )
        if path == "/register":
            self.registrations += 1
            body = json.loads(request.content)
            return httpx.Response(201, json={**body, "client_id": "client-1"})
        if path == self.token_path and f"https://{request.url.host}" == self.auth_base:
            form = parse_qs(request.content.decode())
            grant = form["grant_type"][0]
            if grant == "refresh_token":
                self.refreshes += 1
                assert form["refresh_token"][0] == "refresh-1"
                self.valid.add("access-2")
                answer = {"access_token": "access-2", "token_type": "bearer", "expires_in": 3600}
                if self.rotate:
                    answer["refresh_token"] = "refresh-1"
                return httpx.Response(200, json=answer)
            assert form["code"][0] == "code-1"
            return httpx.Response(
                200,
                json={"access_token": "access-1", "token_type": "bearer", "expires_in": 3600,
                      "refresh_token": "refresh-1"},
            )  # fmt: skip
        if path == "/mcp":
            auth = request.headers.get("Authorization", "")
            if auth.removeprefix("Bearer ") in self.valid:
                return httpx.Response(200, json={"ok": True})
            return httpx.Response(
                401,
                headers={
                    "WWW-Authenticate": 'Bearer resource_metadata="'
                    f'{base}/.well-known/oauth-protected-resource"'
                },
            )
        return httpx.Response(404)


def config() -> McpServerConfig:
    return McpServerConfig(name="fake", transport="http", url=URL, auth="oauth")


async def get(auth: httpx.Auth, server: FakeAuthServer) -> httpx.Response:
    async with httpx.AsyncClient(auth=auth, transport=httpx.MockTransport(server)) as http:
        return await http.get(URL)


def test_the_one_browser_sign_in_stores_tokens_in_the_keychain() -> None:
    server = FakeAuthServer()
    kv = DictKV()
    store = TokenStore("fake", kv)
    port = free_port()
    opened: list[str] = []

    with CallbackServer(port) as callback:

        async def browser(url: str) -> None:
            opened.append(url)
            query = parse_qs(urlsplit(url).query)
            assert query["redirect_uri"] == [f"http://127.0.0.1:{port}/callback"]
            back = f"http://127.0.0.1:{port}/callback?code=code-1&state={query['state'][0]}"

            def visit() -> None:
                urllib.request.urlopen(back, timeout=5).read()

            threading.Thread(target=visit, daemon=True).start()

        auth = build_auth(config(), store, redirect=browser, callback=callback.wait, port=port)
        response = anyio.run(get, auth, server)

    assert response.status_code == 200
    assert len(opened) == 1
    assert store.signed_in()
    saved = json.loads(kv.data["oauth:fake:tokens"])
    assert saved["token"]["refresh_token"] == "refresh-1"
    assert saved["expires_at"] > time.time()
    assert "oauth:fake:client" in kv.data


def _signed_in_kv(*, expired: bool) -> DictKV:
    kv = DictKV()
    kv.set(
        "oauth:fake:tokens",
        json.dumps(
            {
                "token": {"access_token": "access-1", "token_type": "Bearer",
                          "expires_in": 3600, "refresh_token": "refresh-1"},
                "expires_at": time.time() + (-60 if expired else 3600),
            }
        ),
    )  # fmt: skip
    kv.set(
        "oauth:fake:client",
        json.dumps(
            {"client_id": "client-1", "redirect_uris": ["http://127.0.0.1:33418/callback"],
             "issuer": "https://fake-mcp.example"}
        ),
    )  # fmt: skip
    return kv


def test_background_reads_use_the_stored_token_without_a_browser() -> None:
    server = FakeAuthServer()
    auth = build_auth(config(), TokenStore("fake", _signed_in_kv(expired=False)))
    assert anyio.run(get, auth, server).status_code == 200
    assert server.refreshes == 0
    assert server.registrations == 0


def test_an_expired_token_is_refreshed_quietly_not_sent_and_refused() -> None:
    server = FakeAuthServer()
    server.valid = set()  # access-1 is no longer accepted
    kv = _signed_in_kv(expired=True)
    auth = build_auth(config(), TokenStore("fake", kv))
    assert anyio.run(get, auth, server).status_code == 200
    assert server.refreshes == 1
    assert server.registrations == 0  # no new sign-in, so no browser
    assert json.loads(kv.data["oauth:fake:tokens"])["token"]["access_token"] == "access-2"


def test_a_needed_sign_in_fails_clearly_in_the_background() -> None:
    server = FakeAuthServer()
    auth = build_auth(config(), TokenStore("fake", DictKV()))
    with pytest.raises(SignInNeededError, match="questionme setup"):
        anyio.run(get, auth, server)


def test_the_callback_server_only_listens_on_this_computer_and_reports_refusals() -> None:
    port = free_port()
    with CallbackServer(port) as callback:
        assert callback._server is not None  # pyright: ignore[reportPrivateUsage]
        assert callback._server.server_address[0] == "127.0.0.1"  # pyright: ignore[reportPrivateUsage]
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(
                f"http://127.0.0.1:{port}/callback?error=access_denied", timeout=5
            )
        assert refused.value.code == 400
        with pytest.raises(Exception, match="refused"):
            callback.wait_blocking(timeout=5)


def test_oauth_is_only_for_http_servers() -> None:
    with pytest.raises(ValueError, match="http"):
        McpServerConfig(name="x", transport="stdio", command="x", auth="oauth")


def test_tokens_that_do_not_parse_read_as_signed_out() -> None:
    kv = DictKV()
    kv.set("oauth:fake:tokens", "{not json")
    store = TokenStore("fake", kv)
    assert not store.signed_in()
    assert anyio.run(store.get_tokens) is None
    store.forget()
    assert kv.data == {}


def _expire(kv: DictKV) -> None:
    data = json.loads(kv.data["oauth:fake:tokens"])
    data["expires_at"] = time.time() - 60
    kv.data["oauth:fake:tokens"] = json.dumps(data)


def test_later_refreshes_reach_a_separate_sign_in_server_and_keep_the_refresh_token() -> None:
    # Sign-in lives on another host with its own token path, and refresh answers leave the
    # refresh token out. Each background run is a new process with a fresh provider.
    server = FakeAuthServer(
        auth_base="https://fake-auth.example",
        token_path="/oauth/token",
        refresh_returns_refresh_token=False,
    )
    kv = DictKV()
    port = free_port()
    with CallbackServer(port) as callback:

        async def browser(url: str) -> None:
            state = parse_qs(urlsplit(url).query)["state"][0]
            back = f"http://127.0.0.1:{port}/callback?code=code-1&state={state}"
            threading.Thread(
                target=lambda: urllib.request.urlopen(back, timeout=5).read(), daemon=True
            ).start()

        auth = build_auth(
            config(), TokenStore("fake", kv), redirect=browser, callback=callback.wait, port=port
        )
        assert anyio.run(get, auth, server).status_code == 200

    for run in (1, 2):
        _expire(kv)
        server.valid = {"access-2"}
        fresh = build_auth(config(), TokenStore("fake", kv))  # a new process: no browser
        assert anyio.run(get, fresh, server).status_code == 200
        assert server.refreshes == run
        saved = json.loads(kv.data["oauth:fake:tokens"])
        assert saved["token"]["refresh_token"] == "refresh-1"
    assert not any(r.endswith("fake-mcp.example/token") for r in server.requests)


# -- tokens belong to one server address (focused audit, data and privacy) -------------------


def _record_auth_headers(seen: list[tuple[str, str | None]]):
    def answer(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.host, request.headers.get("Authorization")))
        return httpx.Response(200, json={"ok": True})

    return answer


def test_a_token_saved_for_one_address_is_never_sent_to_another() -> None:
    kv = _signed_in_kv(expired=False)
    kv.data["oauth:fake:tokens"] = json.dumps(
        {**json.loads(kv.data["oauth:fake:tokens"]), "url": URL}
    )
    moved = McpServerConfig(
        name="fake", transport="http", url="https://other-host.example/mcp", auth="oauth"
    )
    store = TokenStore("fake", kv, url=moved.url)
    assert not store.signed_in()
    assert store.for_another_server()
    seen: list[tuple[str, str | None]] = []

    async def call() -> None:
        auth = build_auth(moved, store)
        async with httpx.AsyncClient(
            auth=auth, transport=httpx.MockTransport(_record_auth_headers(seen))
        ) as http:
            await http.get(moved.url or "")

    anyio.run(call)
    assert seen == [("other-host.example", None)]  # no bearer token for the new host


def test_the_same_address_keeps_its_sign_in_and_saves_the_address_on_refresh() -> None:
    server = FakeAuthServer()
    server.valid = set()
    kv = _signed_in_kv(expired=True)  # saved before addresses were kept: no "url"
    store = TokenStore("fake", kv, url=URL + "/")  # a trailing slash is the same address
    assert store.signed_in()
    assert anyio.run(get, build_auth(config(), store), server).status_code == 200
    saved = json.loads(kv.data["oauth:fake:tokens"])
    assert saved["url"] == URL + "/"
    assert TokenStore("fake", kv, url=URL).signed_in()
    assert not TokenStore("fake", kv, url="https://fake-mcp.example/other").signed_in()


def test_a_token_saved_before_addresses_were_kept_stays_on_the_host_it_signed_in_to() -> None:
    kv = _signed_in_kv(expired=False)
    legacy = json.loads(kv.data["oauth:fake:tokens"])
    legacy["server"] = {"resource": {"resource": URL, "authorization_servers": [URL]}}
    kv.data["oauth:fake:tokens"] = json.dumps(legacy)
    assert TokenStore("fake", kv, url=URL).signed_in()
    assert TokenStore("fake", kv, url="https://FAKE-mcp.example/mcp/v2").signed_in()
    assert TokenStore("fake", kv, url="https://api.fake-mcp.example/mcp").signed_in()
    for other in ("https://other-host.example/mcp", "https://fake-mcp.example.evil.example/"):
        elsewhere = TokenStore("fake", kv, url=other)
        assert not elsewhere.signed_in()
        assert elsewhere.for_another_server()


def test_a_client_registration_is_tied_to_its_address() -> None:
    from mcp.shared.auth import OAuthClientInformationFull
    from pydantic import AnyUrl

    kv = DictKV()
    info = OAuthClientInformationFull(
        client_id="client-1", redirect_uris=[AnyUrl("http://127.0.0.1:33418/callback")]
    )
    anyio.run(TokenStore("fake", kv, url=URL).set_client_info, info)
    assert anyio.run(TokenStore("fake", kv, url=URL).get_client_info) is not None
    assert anyio.run(TokenStore("fake", kv).get_client_info) is not None
    other = TokenStore("fake", kv, url="https://other-host.example/mcp")
    assert anyio.run(other.get_client_info) is None


def test_a_refused_sign_in_shows_the_callback_text_without_control_characters() -> None:
    port = free_port()
    with CallbackServer(port) as callback:
        bad = "access_denied%1b%5d52%3bc%3bZXZpbA%07"
        with contextlib.suppress(urllib.error.HTTPError):
            urllib.request.urlopen(f"http://127.0.0.1:{port}/callback?error={bad}", timeout=5)
        with pytest.raises(Exception, match="sign-in was refused") as info:
            callback.wait_blocking(5)
    assert "\x1b" not in str(info.value)
    assert "\x07" not in str(info.value)
