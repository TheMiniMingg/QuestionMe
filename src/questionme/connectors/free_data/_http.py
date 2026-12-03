"""Shared HTTP plumbing for the free-data connectors.

* GET, to an allowlist of hosts (checked before every request, redirects included). A
  read-only POST (:meth:`HttpGetter.query_post`) exists for the one API that takes its query
  filters and token request that way (FINRA); it never follows redirects.
* A per-host rate limiter shared by every connector instance in the process.
* Retries on 429 and 5xx, honouring ``Retry-After``.
* A cap on response size, read as a stream so a huge reply never sits in memory.
* Secrets (the FRED key) are scrubbed from every error and from httpx's own request log.
  Errors name the connector locator, never the request URL.
"""

from __future__ import annotations

import asyncio
import email.utils
import logging
import threading
import time
from collections.abc import Awaitable, Callable, Iterable, Mapping
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

import httpx

from questionme.connectors.base import AccessDeniedError, ConnectorError

#: Values scrubbed from httpx's log records and from connector errors.
_SECRETS: set[str] = set()
_SECRETS_LOCK = threading.Lock()


def register_secret(value: str) -> None:
    """Scrub ``value`` from every log line httpx writes and every error raised here."""
    if value:
        with _SECRETS_LOCK:
            _SECRETS.add(value)


def scrub(text: str) -> str:
    with _SECRETS_LOCK:
        secrets = list(_SECRETS)
    for s in secrets:
        text = text.replace(s, "***")
    return text


class _ScrubFilter(logging.Filter):
    """httpx logs each request URL at INFO; FRED keys travel in the query string."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # a malformed record: drop it rather than risk a leak
            return False
        clean = scrub(msg)
        if clean != msg:
            record.msg, record.args = clean, None
        return True


_FILTER = _ScrubFilter()
for _name in ("httpx", "httpcore"):
    _logger = logging.getLogger(_name)
    if _FILTER not in _logger.filters:
        _logger.addFilter(_FILTER)


class RateLimiter:
    """Spaces requests at least ``1 / per_second`` apart. Thread- and event-loop-safe.

    Each call reserves the next free slot under a plain lock, then sleeps until it, so the
    limiter works across event loops (and threads) without binding to any of them.
    """

    def __init__(
        self,
        per_second: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if per_second <= 0:
            raise ValueError("per_second must be positive")
        self.interval = 1.0 / per_second
        self._clock = clock
        self._sleep = sleep
        self._next = 0.0
        self._lock = threading.Lock()

    def reserve(self) -> float:
        """Claim the next slot; returns how long to wait for it."""
        with self._lock:
            now = self._clock()
            slot = max(now, self._next)
            self._next = slot + self.interval
            return slot - now

    async def wait(self) -> None:
        delay = self.reserve()
        if delay > 0:
            await self._sleep(delay)


_LIMITERS: dict[str, RateLimiter] = {}
_LIMITERS_LOCK = threading.Lock()


def shared_limiter(key: str, per_second: float) -> RateLimiter:
    """One limiter per service per process, so two connector instances share the budget."""
    with _LIMITERS_LOCK:
        lim = _LIMITERS.get(key)
        if lim is None or abs(lim.interval - 1.0 / per_second) > 1e-12:
            lim = RateLimiter(per_second)
            _LIMITERS[key] = lim
        return lim


def _retry_after(value: str | None, default: float) -> float:
    if not value:
        return default
    value = value.strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return default
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - datetime.now(UTC)).total_seconds())


class HttpGetter:
    """Rate-limited, allowlisted GET with retries and a size cap."""

    RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})

    def __init__(
        self,
        *,
        service: str,
        allowed_hosts: Iterable[str],
        user_agent: str,
        limiter: RateLimiter,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout_s: float = 30.0,
        max_bytes: int = 64 * 1024 * 1024,
        retries: int = 3,
        backoff_s: float = 1.0,
        max_wait_s: float = 60.0,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.service = service
        self.allowed_hosts = frozenset(h.lower() for h in allowed_hosts)
        self.limiter = limiter
        self.max_bytes = max_bytes
        self.retries = retries
        self.backoff_s = backoff_s
        self.max_wait_s = max_wait_s
        self._sleep = sleep
        self._client = httpx.AsyncClient(
            transport=transport,
            timeout=timeout_s,
            follow_redirects=False,
            headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
        )
        self.requests_made = 0

    async def aclose(self) -> None:
        await self._client.aclose()

    def _check_host(self, url: str, locator: str) -> None:
        parts = urlsplit(url)
        if parts.scheme != "https" or (parts.hostname or "").lower() not in self.allowed_hosts:
            raise AccessDeniedError(f"{self.service}: {locator}: host is not allowed")

    async def get(
        self,
        url: str,
        *,
        locator: str,
        params: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> tuple[httpx.Response, bytes, bool]:
        """GET ``url``; returns (response, body, truncated). Raises ConnectorError on failure.

        ``truncated`` is True when the body hit ``max_bytes`` and was cut there.
        """
        return await self._send("GET", url, locator=locator, params=params, headers=headers)

    async def query_post(
        self,
        url: str,
        *,
        locator: str,
        json_body: Mapping[str, Any] | None = None,
        params: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
        auth: tuple[str, str] | None = None,
    ) -> tuple[httpx.Response, bytes, bool]:
        """POST a read-only query (FINRA takes its filters, and its token request, this way).

        Same allowlist, limiter, retries and size cap as :meth:`get`. Redirects are never
        followed for a POST. Nothing here changes anything at the source: the APIs that
        need it use POST only to carry a query or to fetch an access token.
        """
        return await self._send(
            "POST",
            url,
            locator=locator,
            params=params,
            headers=headers,
            json_body=json_body,
            auth=auth,
        )

    async def _send(
        self,
        method: str,
        url: str,
        *,
        locator: str,
        params: Any = None,
        headers: Mapping[str, str] | None = None,
        json_body: Mapping[str, Any] | None = None,
        auth: tuple[str, str] | None = None,
    ) -> tuple[httpx.Response, bytes, bool]:
        attempt = 0
        redirects = 0
        current = url
        while True:
            self._check_host(current, locator)
            await self.limiter.wait()
            self.requests_made += 1
            try:
                async with self._client.stream(
                    method,
                    current,
                    params=params,
                    headers=headers,
                    json=json_body,
                    auth=auth,
                ) as resp:
                    if resp.status_code in self.RETRY_STATUSES and attempt < self.retries:
                        wait = _retry_after(
                            resp.headers.get("Retry-After"), self.backoff_s * 2**attempt
                        )
                        attempt += 1
                        await self._sleep(min(wait, self.max_wait_s))
                        continue
                    if (
                        method == "GET"
                        and resp.status_code in (301, 302, 303, 307, 308)
                        and redirects < 3
                    ):
                        loc = resp.headers.get("Location")
                        if loc:
                            current = str(resp.url.join(loc))
                            params = None  # already part of the redirected URL
                            redirects += 1
                            continue
                    body = bytearray()
                    truncated = False
                    async for chunk in resp.aiter_bytes():
                        room = self.max_bytes - len(body)
                        if len(chunk) > room:
                            body += chunk[:room]
                            truncated = True
                            break
                        body += chunk
                    return resp, bytes(body), truncated
            except httpx.HTTPError as exc:
                if attempt < self.retries and isinstance(exc, httpx.TransportError):
                    attempt += 1
                    await self._sleep(min(self.backoff_s * 2**attempt, self.max_wait_s))
                    continue
                # Never chain the httpx error: its text and context carry the request URL.
                raise ConnectorError(
                    f"{self.service}: {locator}: request failed ({type(exc).__name__})"
                ) from None
