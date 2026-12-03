"""Read-only web pages from domains the user allowed.

Locators are ``https://`` URLs. A host is readable only if it is on the allowlist: an entry
``example.com`` allows exactly that host, ``*.example.com`` allows its subdomains (not the
bare domain). Redirects are followed by hand, at most five, and each hop must pass the same
check. Only GET is ever sent. HTML is reduced to its text; scripts, styles, comments and
templates are dropped, so text hidden from a person never reaches a model.
"""

from __future__ import annotations

import hashlib
import ipaddress
from collections.abc import Sequence
from datetime import datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import ClassVar

import httpx

from questionme.connectors._common import DEFAULT_MAX_BYTES, make_item
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.schemas import SourceKind, TargetKind, content_hash

MAX_REDIRECTS = 5
#: Most of a body ever downloaded and hashed; only ``max_bytes`` of it is kept as text.
HASH_CEILING_BYTES = 50_000_000
TIMEOUT_SECONDS = 30.0
_TEXT_TYPES = ("text/", "application/json", "application/xml", "application/xhtml+xml")


def _host_allowed(host: str, allowlist: frozenset[str]) -> bool:
    host = host.lower().rstrip(".")
    if host in allowlist:
        return True
    return any(
        entry.startswith("*.") and host.endswith(entry[1:]) and host != entry[2:]
        for entry in allowlist
    )


class WebConnector:
    """GET-only reader for allowlisted HTTPS hosts."""

    name = "web"

    def __init__(
        self,
        allowed_domains: Sequence[str],
        *,
        max_bytes: int = DEFAULT_MAX_BYTES,
        user_agent: str = "questionme",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._allow = frozenset(d.strip().lower().rstrip(".") for d in allowed_domains if d)
        self._max_bytes = max_bytes
        self._ua = user_agent
        self._transport = transport

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description="Web pages on allowlisted domains (GET only).",
            target_kinds=[TargetKind.DOCUMENT],
            sends_content_to=sorted(self._allow),
        )

    def check_url(self, locator: str) -> httpx.URL:
        try:
            url = httpx.URL(locator)
        except (httpx.InvalidURL, TypeError) as exc:
            raise AccessDeniedError(f"not a URL: {locator!r}") from exc
        if url.scheme != "https":
            raise AccessDeniedError("only https URLs are read")
        if url.userinfo:
            raise AccessDeniedError("URLs with a user name or password are refused")
        host = url.host
        try:
            ipaddress.ip_address(host.strip("[]"))
        except ValueError:
            pass
        else:
            raise AccessDeniedError("IP-address URLs are refused; allow a domain name instead")
        if not host or not _host_allowed(host, self._allow):
            raise AccessDeniedError(f"{host or locator} is not an allowed domain")
        return url

    def can_read(self, locator: str) -> bool:
        try:
            self.check_url(locator)
        except AccessDeniedError:
            return False
        return True

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        url = self.check_url(locator)
        return [ItemRef(locator=str(url), title=url.host)]

    async def fetch(self, locator: str) -> FetchedItem:
        url = self.check_url(locator)
        async with httpx.AsyncClient(
            timeout=TIMEOUT_SECONDS,
            follow_redirects=False,
            headers={"User-Agent": self._ua, "Accept": "text/html,text/plain,application/json"},
            transport=self._transport,
        ) as client:
            for _ in range(MAX_REDIRECTS + 1):
                raw, response = await self._get(client, url)
                if response.is_redirect:
                    target = response.headers.get("location")
                    if not target:
                        raise ConnectorError(f"redirect from {url} has no location")
                    url = self.check_url(str(url.join(target)))
                    continue
                break
            else:
                raise ConnectorError(f"too many redirects from {locator}")
        if response.status_code >= 400:
            raise ConnectorError(f"{url} answered {response.status_code}")
        media = _media(response)
        body, truncated, digest = raw
        text = body.decode(response.encoding or "utf-8", errors="replace")
        title = None
        if media in ("text/html", "application/xhtml+xml"):
            parser = _TextExtractor()
            parser.feed(text)
            parser.close()
            text, title = parser.text(), parser.title
            media = "text/plain"
        return make_item(
            kind=SourceKind.URL,
            locator=str(url),
            raw=text,
            title=title or url.host,
            as_of=_last_modified(response),
            media_type=media,
            truncated=truncated,
            digest=digest,
        )

    async def _get(
        self, client: httpx.AsyncClient, url: httpx.URL
    ) -> tuple[tuple[bytes, bool, str], httpx.Response]:
        """GET ``url``: ((first ``max_bytes`` of the body, cut or not, hash), response).

        The hash covers the body up to :data:`HASH_CEILING_BYTES` (a fixed length), so it
        does not depend on how the network split the body. A non-text body is refused from
        its headers, before any of it is read.
        """
        try:
            async with client.stream("GET", url) as response:
                if response.is_redirect or response.status_code >= 400:
                    return (b"", False, content_hash(b"")), response
                media = _media(response)
                if not media.startswith(_TEXT_TYPES):
                    raise ConnectorError(f"{url} is {media or 'an unknown type'}, not text")
                kept = bytearray()
                hasher = hashlib.sha256()
                hashed = 0
                cut = False
                async for chunk in response.aiter_bytes():
                    room = self._max_bytes - len(kept)
                    if room > 0:
                        kept.extend(chunk[:room])
                    if len(chunk) > room:
                        cut = True
                    take = chunk[: HASH_CEILING_BYTES - hashed]
                    hasher.update(take)
                    hashed += len(take)
                    if len(chunk) > len(take):
                        cut = True
                        break  # stop downloading; the hash covers the fixed-length prefix
                return (bytes(kept), cut, "sha256:" + hasher.hexdigest()), response
        except httpx.HTTPError as exc:
            raise ConnectorError(f"request to {url.host} failed: {type(exc).__name__}") from exc


def _media(response: httpx.Response) -> str:
    return response.headers.get("content-type", "").split(";")[0].strip().lower()


def _last_modified(response: httpx.Response) -> datetime | None:
    value = response.headers.get("last-modified")
    if not value:
        return None
    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None


class _TextExtractor(HTMLParser):
    _SKIP = frozenset({"script", "style", "noscript", "template", "svg", "head", "iframe"})
    _BLOCK = frozenset(
        {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article",
         "pre", "table", "ul", "ol", "header", "footer", "blockquote"}
    )  # fmt: skip

    _VOID = frozenset(
        {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
         "track", "wbr"}
    )  # fmt: skip

    #: Elements whose end tag may be left out, and the start tags that close them (as a
    #: browser does), so ``<p hidden>x<p>Real`` hides only ``x``.
    _P_CLOSERS = frozenset(
        {"address", "article", "aside", "blockquote", "details", "dialog", "div", "dl",
         "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5",
         "h6", "header", "hgroup", "hr", "main", "menu", "nav", "ol", "p", "pre", "section",
         "table", "ul"}
    )  # fmt: skip
    _IMPLIED_CLOSE: ClassVar[dict[str, frozenset[str]]] = {
        "p": _P_CLOSERS,
        "li": frozenset({"li"}),
        "dt": frozenset({"dt", "dd"}),
        "dd": frozenset({"dt", "dd"}),
        "tr": frozenset({"tr", "tbody", "thead", "tfoot"}),
        "td": frozenset({"td", "th", "tr", "tbody", "thead", "tfoot"}),
        "th": frozenset({"td", "th", "tr", "tbody", "thead", "tfoot"}),
        "thead": frozenset({"tbody", "tfoot"}),
        "tbody": frozenset({"tbody", "tfoot"}),
        "option": frozenset({"option", "optgroup"}),
        "optgroup": frozenset({"optgroup"}),
        "rt": frozenset({"rt", "rp"}),
        "rp": frozenset({"rt", "rp"}),
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._open: list[str] = []
        """Elements open outside any skipped one."""
        self._skip: list[str] | None = None
        """Elements open inside the skipped (hidden) element, that element first."""
        self._in_title = False
        self.title: str | None = None

    #: Inline elements a browser looks past when a start tag implicitly closes, say, a ``p``.
    _INLINE = frozenset(
        {"a", "abbr", "b", "bdi", "bdo", "big", "cite", "code", "data", "dfn", "em", "font",
         "i", "kbd", "label", "mark", "nobr", "q", "s", "samp", "small", "span", "strike",
         "strong", "sub", "sup", "time", "tt", "u", "var"}
    )  # fmt: skip

    def _close_implied(self, stack: list[str], tag: str) -> None:
        """Pop what ``tag`` implicitly closes, looking past open inline elements."""
        while stack:
            for i in range(len(stack) - 1, -1, -1):
                if tag in self._IMPLIED_CLOSE.get(stack[i], ()):
                    del stack[i:]
                    break
                if stack[i] not in self._INLINE:
                    return
            else:
                return

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "title":
            self._in_title = True
        if tag in self._VOID:
            if tag == "br" and self._skip is None:
                self._parts.append("\n")
            return
        if self._skip is not None:
            self._close_implied(self._skip, tag)
            if self._skip:
                self._skip.append(tag)
                return
            self._skip = None  # the hidden element ended here; this tag is visible
        self._close_implied(self._open, tag)
        if tag in self._SKIP or _hidden(attrs):
            self._skip = [tag]
            return
        self._open.append(tag)
        if tag in self._BLOCK:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if self._skip is not None:
            if tag in self._skip:
                while self._skip.pop() != tag:
                    pass
                if not self._skip:
                    self._skip = None
                return
            if tag not in self._open:
                return  # a stray end tag inside the hidden element
            self._skip = None  # a parent closed, so the hidden element ended too
        if tag in self._open:
            while self._open.pop() != tag:
                pass
        if tag in self._BLOCK:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title and self.title is None:
            self.title = data.strip()[:300] or None
        if self._skip is None:
            self._parts.append(data)

    def text(self) -> str:
        lines = (" ".join(line.split()) for line in "".join(self._parts).splitlines())
        out: list[str] = []
        for line in lines:
            if line or (out and out[-1]):
                out.append(line)
        return "\n".join(out).strip()


def _hidden(attrs: list[tuple[str, str | None]]) -> bool:
    for name, value in attrs:
        if name == "hidden" or (name == "aria-hidden" and value == "true"):
            return True
        if name == "style" and value:
            style = value.replace(" ", "").lower()
            if "display:none" in style or "visibility:hidden" in style or "font-size:0" in style:
                return True
    return False
