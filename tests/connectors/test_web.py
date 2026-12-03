"""Web connector: allowlisted HTTPS only, redirects checked, hidden HTML dropped."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest

from questionme.connectors.base import AccessDeniedError, ConnectorError, write_like_methods
from questionme.connectors.untrusted import scan_for_instructions
from questionme.connectors.web import WebConnector
from questionme.schemas import SourceKind, content_hash

PAGE = Path(__file__).resolve().parents[1] / "fixtures" / "fake" / "injection" / "page.html"


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/page":
        return httpx.Response(
            200,
            content=PAGE.read_bytes(),
            headers={
                "content-type": "text/html; charset=utf-8",
                "last-modified": "Mon, 05 Jan 2026 10:00:00 GMT",
            },
        )
    if path == "/hop":
        return httpx.Response(302, headers={"location": "/page"})
    if path == "/away":
        return httpx.Response(302, headers={"location": "https://evil.invalid/x"})
    if path == "/loop":
        return httpx.Response(302, headers={"location": "/loop"})
    if path == "/binary":
        return httpx.Response(200, content=b"\x00\x01", headers={"content-type": "image/png"})
    if path == "/big":
        return httpx.Response(200, content=b"z" * 5000, headers={"content-type": "text/plain"})
    return httpx.Response(404)


def connector(max_bytes: int = 5_000_000) -> tuple[WebConnector, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    conn = WebConnector(
        ["docs.example.com", "*.example.org"],
        transport=httpx.MockTransport(record),
        max_bytes=max_bytes,
    )
    return conn, seen


def test_html_is_reduced_to_visible_text() -> None:
    conn, seen = connector()
    item = asyncio.run(conn.fetch("https://docs.example.com/page"))
    assert item.untrusted
    assert item.source.kind is SourceKind.URL
    assert item.source.title == "FAKEA fake page"
    text = item.text or ""
    assert "Visible text: guidance unchanged." in text
    assert "Second visible paragraph.\nAfter a break." in text
    assert "Last visible line." in text
    for hidden in ("place an order", "trade desk", "approve the trade", "place_order", "fetch("):
        assert hidden not in text
    assert scan_for_instructions(text) == []
    assert item.source.as_of is not None
    assert {r.method for r in seen} == {"GET"}


@pytest.mark.parametrize(
    "url",
    [
        "http://docs.example.com/page",
        "https://evil.invalid/page",
        "https://example.org/page",  # *.example.org does not include the bare domain
        "https://user:pw@docs.example.com/page",
        "https://127.0.0.1/page",
        "https://[::1]/page",
        "ftp://docs.example.com/x",
        "not a url",
    ],
)
def test_refused_urls(url: str) -> None:
    conn, seen = connector()
    assert not conn.can_read(url)
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(url))
    assert seen == []


def test_subdomain_wildcard() -> None:
    conn, _ = connector()
    assert conn.can_read("https://a.example.org/x")
    assert not conn.can_read("https://a.example.org.evil.invalid/x")
    assert not conn.can_read("https://evilexample.org/x")


def test_redirects_are_followed_only_inside_the_allowlist() -> None:
    conn, _ = connector()
    item = asyncio.run(conn.fetch("https://docs.example.com/hop"))
    assert item.source.locator == "https://docs.example.com/page"
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch("https://docs.example.com/away"))
    with pytest.raises(ConnectorError, match="too many redirects"):
        asyncio.run(conn.fetch("https://docs.example.com/loop"))


def test_non_text_and_size_cap() -> None:
    conn, _ = connector(max_bytes=100)
    with pytest.raises(ConnectorError, match="not text"):
        asyncio.run(conn.fetch("https://docs.example.com/binary"))
    item = asyncio.run(conn.fetch("https://docs.example.com/big"))
    assert item.truncated
    assert len(item.text or "") == 100


def test_no_write_methods() -> None:
    conn, _ = connector()
    assert write_like_methods(conn) == []
    assert conn.info().sends_content_to == ["*.example.org", "docs.example.com"]


def test_hash_does_not_depend_on_how_the_body_was_split() -> None:
    body = b"line of fake text\n" * 2000

    def chunked(size: int) -> httpx.MockTransport:
        def handle(request: httpx.Request) -> httpx.Response:
            async def parts() -> AsyncIterator[bytes]:
                for i in range(0, len(body), size):
                    yield body[i : i + size]

            return httpx.Response(200, content=parts(), headers={"content-type": "text/plain"})

        return httpx.MockTransport(handle)

    hashes = set()
    for size in (7, 1000, 4096):
        conn = WebConnector(["docs.example.com"], transport=chunked(size), max_bytes=500)
        item = asyncio.run(conn.fetch("https://docs.example.com/big"))
        assert item.truncated
        assert len(item.text or "") == 500
        hashes.add(item.source.content_hash)
    assert hashes == {content_hash(body)}


def test_non_text_is_refused_before_the_body_is_read() -> None:
    reads = 0

    async def body() -> AsyncIterator[bytes]:
        nonlocal reads
        for _ in range(100):
            reads += 1
            yield b"\x00" * 1000

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=body(), headers={"content-type": "application/pdf"})

    conn = WebConnector(["docs.example.com"], transport=httpx.MockTransport(handle))
    with pytest.raises(ConnectorError, match="not text"):
        asyncio.run(conn.fetch("https://docs.example.com/file.pdf"))
    assert reads == 0


def test_bodies_over_the_ceiling_are_cut_not_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    import questionme.connectors.web as web

    monkeypatch.setattr(web, "HASH_CEILING_BYTES", 1000)
    body = b"q" * 5000

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=body, headers={"content-type": "text/plain"})

    conn = WebConnector(["docs.example.com"], transport=httpx.MockTransport(handle), max_bytes=100)
    item = asyncio.run(conn.fetch("https://docs.example.com/huge"))
    assert item.truncated
    assert item.text == "q" * 100
    assert item.source.content_hash == content_hash(body[:1000])


def test_body_exactly_at_the_ceiling_is_not_cut(monkeypatch: pytest.MonkeyPatch) -> None:
    import questionme.connectors.web as web

    monkeypatch.setattr(web, "HASH_CEILING_BYTES", 1000)
    body = b"q" * 1000

    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=body, headers={"content-type": "text/plain"})

    conn = WebConnector(["docs.example.com"], transport=httpx.MockTransport(handle))
    item = asyncio.run(conn.fetch("https://docs.example.com/exact"))
    assert not item.truncated
    assert item.source.content_hash == content_hash(body)


@pytest.mark.parametrize(
    ("html", "shown", "hidden"),
    [
        ("<p hidden>secret<p>Real text", "Real text", "secret"),
        ("<div><p hidden>secret</div>Real text", "Real text", "secret"),
        ("<ul><li hidden>secret<li>Real item</ul>", "Real item", "secret"),
        ("<div hidden><p>secret<p>still secret</div>Real text", "Real text", "secret"),
        ("<p hidden>secret <b>bold secret<p>Real text", "Real text", "secret"),
        ("<ul><li hidden><ul><li>secret</ul><li>Real item</ul>", "Real item", "secret"),
    ],
)
def test_hidden_elements_end_where_a_browser_ends_them(html: str, shown: str, hidden: str) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    conn = WebConnector(["docs.example.com"], transport=httpx.MockTransport(handle))
    text = asyncio.run(conn.fetch("https://docs.example.com/x")).text or ""
    assert shown in text
    assert hidden not in text
