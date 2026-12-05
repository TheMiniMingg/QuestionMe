"""Shared pieces of the free-data connectors added in W14 (Treasury, BLS, BEA, CFTC, FINRA
and the Federal Register).

Each connector parses its own locators and talks to its own API; this module holds what
they share: locator query parsing with strict validation, the cited ``FetchedItem`` builder,
JSON decoding with clear errors, date helpers and a guard that drops any item whose content
echoes a secret back.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from datetime import UTC, date, datetime, time
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode

import httpx

from questionme.connectors.base import ConnectorError, FetchedItem, ItemRef
from questionme.connectors.free_data._http import HttpGetter, RateLimiter, scrub, shared_limiter
from questionme.connectors.untrusted import sanitize_text
from questionme.schemas import SourceKind, SourceRef

USER_AGENT = "questionme (+https://github.com/TheMiniMingg/QuestionMe)"

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def split_locator(locator: str, schemes: Iterable[str]) -> tuple[str, str, dict[str, str]]:
    """``scheme:path?query`` -> (scheme, path, params). Refuses repeated parameters."""
    scheme, sep, rest = locator.partition(":")
    if not sep or scheme not in set(schemes) or not rest:
        raise ConnectorError(f"not a {'/'.join(schemes)} locator: {locator!r}")
    path, _, query = rest.partition("?")
    try:
        pairs = parse_qsl(query, keep_blank_values=False, strict_parsing=bool(query))
    except ValueError:
        raise ConnectorError(f"{scheme}: bad query in {locator!r}") from None
    params = dict(pairs)
    if len(params) != len(pairs):
        raise ConnectorError(f"{scheme}: a query parameter is given twice")
    return scheme, path, params


def check_params(service: str, params: Mapping[str, str], allowed: Iterable[str]) -> None:
    extra = sorted(set(params) - set(allowed))
    if extra:
        raise ConnectorError(f"{service}: {', '.join(map(repr, extra))} not allowed here")


def check_date(service: str, value: str, what: str) -> str:
    if not _DATE.match(value):
        raise ConnectorError(f"{service}: {what} must be YYYY-MM-DD, got {value!r}")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ConnectorError(f"{service}: {what} {value!r} is not a real date") from None
    return value


def check_limit(service: str, value: str | None, default: int, maximum: int) -> int:
    if value is None:
        return default
    if not value.isdigit() or not 1 <= int(value) <= maximum:
        raise ConnectorError(f"{service}: limit must be 1..{maximum}")
    return int(value)


def canonical(prefix: str, params: Mapping[str, str]) -> str:
    if not params:
        return prefix
    # Percent-encoded, so a value holding & = + % or # reads back as the same query.
    return prefix + "?" + urlencode(sorted(params.items()), safe=",:-", quote_via=quote)


def to_float(value: Any) -> float | None:
    """A finite float, or None for blanks, footnote markers and junk."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        out = float(value)
    else:
        text = str(value).strip().replace(",", "")
        if text in ("", ".", "-", "--", "(NA)", "(D)", "NA", "N/A", "n/a"):
            return None
        try:
            out = float(text)
        except ValueError:
            return None
    return out if out == out and abs(out) != float("inf") else None


def end_of_day(value: str | date | None) -> datetime | None:
    """The last second of a day, UTC (an as-of time for daily data)."""
    if value is None:
        return None
    try:
        d = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    except ValueError:
        return None
    return datetime.combine(d, time(23, 59, 59), tzinfo=UTC)


def content_digest(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def clean_text(value: Any, limit: int) -> str:
    return sanitize_text(str(value)).text[:limit]


def decode_json(service: str, locator: str, resp: httpx.Response, body: bytes) -> Any:
    try:
        return json.loads(body)
    except ValueError:
        raise ConnectorError(
            scrub(f"{service}: {locator}: HTTP {resp.status_code}, not JSON")
        ) from None


class FreeDataBase:
    """Plumbing shared by the W14 connectors: HTTP client, lifecycle, cited items."""

    service: str = ""
    hosts: tuple[str, ...] = ()
    per_second: float = 1.0
    description: str = ""

    def __init__(
        self,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        limiter: RateLimiter | None = None,
        retry_sleep: Any = None,
        user_agent: str = USER_AGENT,
    ) -> None:
        kw: dict[str, Any] = {}
        if retry_sleep is not None:
            kw["sleep"] = retry_sleep
        self._secret_values: list[str] = []
        self._http = HttpGetter(
            service=self.service,
            allowed_hosts=self.hosts,
            user_agent=user_agent,
            limiter=limiter or shared_limiter(self.service, self.per_second),
            transport=transport,
            **kw,
        )

    # -- protocol -------------------------------------------------------------------------

    @property
    def name(self) -> str:
        return self.service

    def can_read(self, locator: str) -> bool:
        try:
            self.parse(locator)
        except ConnectorError:
            return False
        return True

    def parse(self, locator: str) -> Any:  # pragma: no cover - overridden
        raise NotImplementedError

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        self.parse(locator)
        return []

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> Any:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    # -- items ----------------------------------------------------------------------------

    def _item(
        self,
        locator: str,
        title: str,
        data: dict[str, Any],
        *,
        as_of: datetime | None,
        truncated: bool = False,
        excerpt: str | None = None,
        text: str | None = None,
        media_type: str = "application/json",
        newest: str | date | None = None,
    ) -> FetchedItem:
        """``newest``: the date of the newest row of a dated series (see
        :attr:`SourceRef.newest_observation`); an unreadable date is left out."""
        item = FetchedItem(
            source=SourceRef(
                kind=SourceKind.FREE_DATA,
                locator=locator[:2000],
                title=clean_text(title, 500),
                excerpt=clean_text(excerpt, 4000) if excerpt else None,
                content_hash=content_digest(text if text is not None else data),
                as_of=as_of,
                newest_observation=_as_date(newest),
                untrusted=True,
            ),
            media_type=media_type,
            text=text,
            data=data if text is None else (data or None),
            truncated=truncated,
        )
        dumped = item.model_dump_json()
        for secret in self._secret_values:
            if secret and secret in dumped:
                raise ConnectorError(
                    f"{self.service}: {locator}: the response echoed a credential; dropped"
                )
        return item


def _as_date(value: str | date | None) -> date | None:
    if value is None or isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None
