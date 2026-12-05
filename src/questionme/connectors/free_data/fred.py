"""FRED and ALFRED: economic data series, current and as first published (vintages).

Locators (series ids are case-insensitive; FRED's own ids are upper case):

* ``fred:GDP``: the series as it stands today, with its metadata.
* ``fred:GDP@2020-04-29`` (or ``alfred:GDP@2020-04-29``): the series exactly as it was
  published on that date. Use this to check a backtest only used what was known then.
* ``fred:GDP/vintages``: the dates the series was revised.
* ``fred:GDP/revisions?start=2020-01-01``: every vintage of every observation in the window
  (ALFRED's full revision history), one row per (date, vintage).
* ``fred:GDP/info``: metadata only.
* Optional query on observation locators: ``start``, ``end`` (observation dates),
  ``units`` (``lin``, ``chg``, ``ch1``, ``pch``, ``pc1``, ``pca``, ``cch``, ``cca``, ``log``),
  ``frequency`` (``d``, ``w``, ``m``, ``q``, ``sa``, ``a``...), ``aggregation``
  (``avg``, ``sum``, ``eop``), ``limit``.

``list_items("fred:search?text=unemployment")`` searches series; ``list_items("fred:GDP")``
lists its vintages as ``fred:GDP@<date>`` locators.

No key needed for current data. Without a key, ``fred:<SERIES>`` (with ``start``, ``end``
and ``limit``) reads FRED's public CSV download (``fred.stlouisfed.org/graph/fredgraph.csv``,
the file behind every graph's Download button). That gives the values only, today's vintage,
with no title or units. A free API key adds metadata, ``units``/``frequency``/``aggregation``,
search and everything ALFRED (vintages and revisions); without one those raise
``AccessDeniedError`` saying a key is needed.

The API key comes from the constructor or the secret store (``QUESTIONME_FRED_API_KEY``,
``FRED_API_KEY`` or the keychain). It travels only in the query string FRED requires, and
never appears in a locator, a citation, an error or httpx's request log. FRED allows 120
requests a minute; the limiter keeps under that across every instance in the process.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Any
from urllib.parse import parse_qsl, urlencode

import httpx
from pydantic import SecretStr

from questionme.config.secrets import SecretName, SecretStore
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.free_data._http import (
    HttpGetter,
    RateLimiter,
    register_secret,
    scrub,
    shared_limiter,
)
from questionme.connectors.untrusted import sanitize_text
from questionme.schemas import SourceKind, SourceRef, TargetKind, utcnow

FRED_HOST = "api.stlouisfed.org"
FRED_BASE = f"https://{FRED_HOST}/fred"
#: The keyless route: the CSV behind every FRED graph's Download button.
GRAPH_HOST = "fred.stlouisfed.org"
GRAPH_CSV = f"https://{GRAPH_HOST}/graph/fredgraph.csv"
_KEYLESS_PARAMS = frozenset({"start", "end", "limit"})
#: What to do when the keyless route fails (it is a public download, not FRED's API).
KEY_HINT = (
    "A free FRED key uses FRED's API instead, which is steadier: `questionme setup --more-keys`."
)
#: FRED's published limit is 120 requests per minute; stay a little under it.
FRED_REQUESTS_PER_SECOND = 1.8
MAX_PAGE = 100_000
DEFAULT_MAX_OBSERVATIONS = 200_000

_SERIES = re.compile(r"^[A-Za-z0-9_]{1,64}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_UNITS = frozenset({"lin", "chg", "ch1", "pch", "pc1", "pca", "cch", "cca", "log"})
_FREQ = frozenset(
    {"d", "w", "bw", "m", "q", "sa", "a", "wef", "weth", "wew", "wetu", "wem", "wesu", "wesa"}
    | {"bwew", "bwem"}
)
_AGG = frozenset({"avg", "sum", "eop"})
_OBS_PARAMS = frozenset({"start", "end", "units", "frequency", "aggregation", "limit"})


@dataclass(frozen=True)
class FredLocator:
    series_id: str
    view: str  # "observations", "vintage", "vintages", "revisions", "info", "search"
    vintage: str | None = None
    params: tuple[tuple[str, str], ...] = ()
    text: str | None = None

    def canonical(self) -> str:
        if self.view == "search":
            return "fred:search?" + urlencode({"text": self.text or ""})
        base = f"fred:{self.series_id}"
        if self.view == "vintage":
            base += f"@{self.vintage}"
        elif self.view in ("vintages", "revisions", "info"):
            base += f"/{self.view}"
        if self.params:
            base += "?" + "&".join(f"{k}={v}" for k, v in self.params)
        return base


def _check_date(value: str, what: str) -> str:
    if not _DATE.match(value):
        raise ConnectorError(f"fred: {what} must be YYYY-MM-DD, got {value!r}")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ConnectorError(f"fred: {what} {value!r} is not a real date") from None
    return value


def parse_locator(locator: str) -> FredLocator:
    """Parse and validate a ``fred:`` / ``alfred:`` locator."""
    scheme, sep, rest = locator.partition(":")
    if not sep or scheme not in ("fred", "alfred") or not rest:
        raise ConnectorError(f"not a FRED locator: {locator!r}")
    path, _, query = rest.partition("?")
    try:
        pairs = parse_qsl(query, keep_blank_values=False, strict_parsing=bool(query))
    except ValueError:
        raise ConnectorError(f"fred: bad query in {locator!r}") from None
    if path == "search":
        text = dict(pairs).get("text", "").strip()
        if not text or len(text) > 200 or {k for k, _ in pairs} != {"text"}:
            raise ConnectorError("fred: search needs ?text=<words> (200 characters at most)")
        return FredLocator(series_id="", view="search", text=text)
    vintage = None
    view = "observations"
    if "/" in path:
        path, _, sub = path.partition("/")
        if sub not in ("vintages", "revisions", "info"):
            raise ConnectorError(f"fred: unknown view {sub!r} (vintages, revisions or info)")
        view = sub
    if "@" in path:
        path, _, vintage = path.partition("@")
        if view != "observations":
            raise ConnectorError("fred: a vintage date only goes on observations")
        view = "vintage"
        _check_date(vintage, "vintage date")
    if not _SERIES.match(path):
        raise ConnectorError(f"fred: bad series id {path!r}")
    allowed = _OBS_PARAMS if view in ("observations", "vintage", "revisions") else frozenset()
    seen: dict[str, str] = {}
    for k, v in pairs:
        if k not in allowed:
            raise ConnectorError(f"fred: {k!r} is not allowed on {view}")
        if k in seen:
            raise ConnectorError(f"fred: {k!r} given twice")
        if k in ("start", "end"):
            _check_date(v, k)
        elif k == "units" and v not in _UNITS:
            raise ConnectorError(f"fred: unknown units {v!r}")
        elif k == "frequency" and v not in _FREQ:
            raise ConnectorError(f"fred: unknown frequency {v!r}")
        elif k == "aggregation" and v not in _AGG:
            raise ConnectorError(f"fred: unknown aggregation {v!r}")
        elif k == "limit" and not (v.isdigit() and 1 <= int(v) <= DEFAULT_MAX_OBSERVATIONS):
            raise ConnectorError(f"fred: limit must be 1..{DEFAULT_MAX_OBSERVATIONS}")
        seen[k] = v
    params = tuple(sorted(seen.items()))
    return FredLocator(series_id=path.upper(), view=view, vintage=vintage, params=params)


def _parse_fred_time(value: str | None) -> datetime | None:
    """FRED's ``last_updated`` looks like ``2024-07-25 07:51:02-05``."""
    if not value:
        return None
    v = value.strip()
    if re.search(r"[+-]\d{2}$", v):
        v += ":00"
    try:
        dt = datetime.fromisoformat(v)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _to_float(value: Any) -> float | None:
    if value in (None, "", "."):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out and abs(out) != float("inf") else None


def _hash(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


class FredConnector:
    """Read-only FRED/ALFRED client. Use ``async with FredConnector(...) as fred:``."""

    def __init__(
        self,
        api_key: str | SecretStr | None = None,
        *,
        secrets: SecretStore | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        limiter: RateLimiter | None = None,
        max_observations: int = DEFAULT_MAX_OBSERVATIONS,
        retry_sleep: Any = None,
    ) -> None:
        if api_key is None:
            found = (secrets or SecretStore()).get(SecretName.FRED_API_KEY)
            api_key = found.value if found is not None else None
        key = api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        self._key = (key or "").strip()
        if self._key:
            register_secret(self._key)
        self.max_observations = max_observations
        kw: dict[str, Any] = {}
        if retry_sleep is not None:
            kw["sleep"] = retry_sleep
        self._http = HttpGetter(
            service="fred",
            allowed_hosts=[FRED_HOST, GRAPH_HOST],
            user_agent="questionme (+https://github.com/TheMiniMingg/QuestionMe)",
            limiter=limiter or shared_limiter("fred", FRED_REQUESTS_PER_SECOND),
            transport=transport,
            **kw,
        )

    # -- protocol -------------------------------------------------------------------------

    @property
    def name(self) -> str:
        return "fred"

    @property
    def configured(self) -> bool:
        """True when an API key is set (metadata, search and ALFRED need one)."""
        return bool(self._key)

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=(
                "FRED and ALFRED economic data from the St. Louis Fed, read-only: current "
                "values with no key; metadata, search and every past vintage with a free key."
            ),
            target_kinds=[TargetKind.DATASET],
            sends_content_to=[FRED_HOST] if self._key else [GRAPH_HOST],
        )

    def can_read(self, locator: str) -> bool:
        try:
            parse_locator(locator)
        except ConnectorError:
            return False
        return True

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> FredConnector:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    # -- requests -------------------------------------------------------------------------

    def _require_key(self, what: str = "this") -> None:
        if not self._key:
            raise AccessDeniedError(
                f"fred: {what} needs a FRED API key (free; set FRED_API_KEY or run "
                "`questionme setup --more-keys`). Without one, fred:<SERIES> with start, end "
                "and limit reads current values."
            )

    async def _keyless(self, loc: FredLocator, canon: str) -> FetchedItem:
        """Current values from the public graph CSV (no key, no metadata)."""
        p = dict(loc.params)
        extra = sorted(set(p) - _KEYLESS_PARAMS)
        if extra:
            self._require_key(f"{', '.join(extra)} on {canon}")
        query = {"id": loc.series_id}
        if "start" in p:
            query["cosd"] = p["start"]
        if "end" in p:
            query["coed"] = p["end"]
        resp, body, cut = await self._http.get(GRAPH_CSV, locator=canon, params=query)
        if cut:
            raise ConnectorError(f"fred: {canon}: response too large")
        if resp.status_code == 404:
            raise ConnectorError(f"fred: {canon}: series not found")
        if resp.status_code in (401, 403):
            # Since about mid-2026 FRED refuses keyless downloads of some series.
            raise ConnectorError(
                f"fred: {canon}: FRED refused the download without a key (HTTP "
                f"{resp.status_code}). {KEY_HINT}"
            )
        if resp.status_code != 200:
            raise ConnectorError(scrub(f"fred: {canon}: HTTP {resp.status_code}"))
        media = resp.headers.get("content-type", "").split(";")[0].strip().lower()
        if media in ("text/html", "application/xhtml+xml") or body.lstrip()[:1] == b"<":
            raise ConnectorError(
                f"fred: {canon}: series not found, or FRED is down for maintenance or "
                f"refusing the download (it sent a web page, not the CSV). {KEY_HINT}"
            )
        rows = parse_graph_csv(body, loc.series_id, canon)
        if "start" in p:
            rows = [r for r in rows if r["date"] >= p["start"]]
        if "end" in p:
            rows = [r for r in rows if r["date"] <= p["end"]]
        total = len(rows)
        want = min(int(p.get("limit", self.max_observations)), self.max_observations)
        # The newest rows, as FRED's own `limit` reads them.
        rows = rows[-want:] if want < total else rows
        data = {
            "series": {"id": loc.series_id},
            "vintage": None,
            "query": p,
            "count": total,
            "observations": rows,
            "note": "Read from FRED's public CSV without a key: values only, current vintage.",
        }
        excerpt = ", ".join(f"{r['date']}={r['value']}" for r in rows[-5:])
        # Current-vintage values with no last-updated time: as of this read. The newest row's
        # date is what shows a series that stopped updating.
        return self._item(
            canon,
            loc.series_id,
            data,
            utcnow(),
            total > len(rows),
            excerpt,
            newest=_newest(rows),
        )

    async def _get(self, endpoint: str, locator: str, **params: str) -> dict[str, Any]:
        self._require_key()
        query = {**params, "api_key": self._key, "file_type": "json"}
        resp, body, truncated = await self._http.get(
            f"{FRED_BASE}/{endpoint}", locator=locator, params=query
        )
        if truncated:
            raise ConnectorError(f"fred: {locator}: response too large")
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        if resp.status_code != 200 or not isinstance(data, dict):
            detail = ""
            if isinstance(data, dict) and isinstance(data.get("error_message"), str):
                detail = ": " + data["error_message"][:300]
            raise ConnectorError(scrub(f"fred: {locator}: HTTP {resp.status_code}{detail}"))
        return data

    async def _series_info(self, loc: FredLocator, locator: str) -> dict[str, Any]:
        rt = {"realtime_start": loc.vintage, "realtime_end": loc.vintage} if loc.vintage else {}
        data = await self._get("series", locator, series_id=loc.series_id, **rt)
        rows = data.get("seriess") or []
        if not rows or not isinstance(rows[0], dict):
            raise ConnectorError(f"fred: {locator}: series not found")
        return rows[0]

    async def _observations(
        self, loc: FredLocator, locator: str, *, revisions: bool
    ) -> tuple[list[dict[str, Any]], int, bool]:
        p = dict(loc.params)
        want = min(int(p.pop("limit", self.max_observations)), self.max_observations)
        query: dict[str, str] = {"series_id": loc.series_id}
        if "start" in p:
            query["observation_start"] = p.pop("start")
        if "end" in p:
            query["observation_end"] = p.pop("end")
        query.update(p)
        if loc.vintage:
            query["realtime_start"] = query["realtime_end"] = loc.vintage
        elif revisions:
            query["realtime_start"] = "1776-07-04"
            query["realtime_end"] = "9999-12-31"
        rows: list[dict[str, Any]] = []
        total = 0
        offset = 0
        while len(rows) < want:
            page = min(MAX_PAGE, want - len(rows))
            data = await self._get(
                "series/observations",
                locator,
                **query,
                limit=str(page),
                offset=str(offset),
                # Newest first, so `limit` keeps the newest rows (put back in date order below).
                sort_order="desc",
            )
            obs = data.get("observations") or []
            total = int(data.get("count") or 0)
            for o in obs:
                if not isinstance(o, dict) or "date" not in o:
                    continue
                row: dict[str, Any] = {"date": str(o["date"]), "value": _to_float(o.get("value"))}
                if revisions or loc.vintage:
                    row["realtime_start"] = o.get("realtime_start")
                    row["realtime_end"] = o.get("realtime_end")
                rows.append(row)
            offset += len(obs)
            if not obs or offset >= total:
                break
        rows.sort(key=lambda r: (r["date"], str(r.get("realtime_start") or "")))
        return rows, total, total > len(rows)

    # -- reads ----------------------------------------------------------------------------

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        canon = loc.canonical()
        if not self._key:
            if loc.view != "observations":
                self._require_key(f"the {loc.view} view ({canon})")
            return await self._keyless(loc, canon)
        if loc.view == "search":
            items = await self.list_items(locator)
            data: dict[str, Any] = {"results": [i.model_dump(mode="json") for i in items]}
            return self._item(canon, f"FRED search: {loc.text}", data, None, False, None)
        info = await self._series_info(loc, canon)
        meta = {
            k: info.get(k)
            for k in (
                "id",
                "title",
                "frequency",
                "units",
                "seasonal_adjustment",
                "observation_start",
                "observation_end",
                "last_updated",
                "notes",
            )
            if info.get(k) is not None
        }
        notes = info.get("notes")
        if isinstance(notes, str):
            meta["notes"] = sanitize_text(notes).text[:2000]
        title = sanitize_text(str(info.get("title") or loc.series_id)).text[:400]
        last_updated = _parse_fred_time(info.get("last_updated"))
        if loc.view == "info":
            return self._item(canon, title, {"series": meta}, last_updated, False, None)
        if loc.view == "vintages":
            dates = await self._vintage_dates(loc.series_id, canon)
            data = {"series": meta, "vintage_dates": dates}
            as_of = _day(dates[-1]) if dates else last_updated
            return self._item(canon, f"{title}: vintages", data, as_of, False, None)
        rows, total, truncated = await self._observations(
            loc, canon, revisions=loc.view == "revisions"
        )
        data = {
            "series": meta,
            "vintage": loc.vintage,
            "query": dict(loc.params),
            "count": total,
            "observations": rows,
        }
        as_of = _day(loc.vintage) if loc.vintage else last_updated
        excerpt = ", ".join(f"{r['date']}={r['value']}" for r in rows[-5:])
        label = f"{title} (as published {loc.vintage})" if loc.vintage else title
        return self._item(canon, label, data, as_of, truncated, excerpt, newest=_newest(rows))

    async def _vintage_dates(self, series_id: str, locator: str) -> list[str]:
        out: list[str] = []
        offset = 0
        while True:
            data = await self._get(
                "series/vintagedates",
                locator,
                series_id=series_id,
                limit="10000",
                offset=str(offset),
            )
            page = [str(d) for d in data.get("vintage_dates") or []]
            out += page
            offset += len(page)
            if not page or offset >= int(data.get("count") or 0):
                return out

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = parse_locator(locator)
        limit = max(1, min(limit, 1000))
        if not self._key:
            if loc.view == "search":
                self._require_key("search")
            return []  # vintage listings need ALFRED, which needs a key
        if loc.view == "search":
            data = await self._get(
                "series/search",
                loc.canonical(),
                search_text=loc.text or "",
                limit=str(limit),
                order_by="popularity",
                sort_order="desc",
            )
            out = []
            for s in data.get("seriess") or []:
                sid = str(s.get("id", ""))
                if _SERIES.match(sid):
                    out.append(
                        ItemRef(
                            locator=f"fred:{sid}",
                            title=str(s.get("title") or sid)[:400],
                            media_type="application/json",
                        )
                    )
            return out[:limit]
        if loc.view not in ("observations", "vintages"):
            return []
        dates = await self._vintage_dates(loc.series_id, loc.canonical())
        return [
            ItemRef(locator=f"fred:{loc.series_id}@{d}", title=f"{loc.series_id} as of {d}")
            for d in reversed(dates[-limit:])
        ]

    def _item(
        self,
        locator: str,
        title: str,
        data: dict[str, Any],
        as_of: datetime | None,
        truncated: bool,
        excerpt: str | None,
        *,
        newest: date | None = None,
    ) -> FetchedItem:
        item = FetchedItem(
            source=SourceRef(
                kind=SourceKind.FREE_DATA,
                locator=locator[:2000],
                title=title[:500],
                excerpt=excerpt[:4000] if excerpt else None,
                content_hash=_hash(data),
                as_of=as_of,
                newest_observation=newest,
                untrusted=True,
            ),
            media_type="application/json",
            data=data,
            truncated=truncated,
        )
        if self._key and self._key in item.model_dump_json():
            raise ConnectorError(f"fred: {locator}: the response echoed the API key; dropped")
        return item


def _newest(rows: list[dict[str, Any]]) -> date | None:
    """The date of the newest row that has a value (a blank or ``.`` is not an observation)."""
    for row in reversed(rows):
        if row.get("value") is None:
            continue
        try:
            return date.fromisoformat(str(row.get("date"))[:10])
        except ValueError:
            continue
    return None


def parse_graph_csv(body: bytes, series_id: str, locator: str) -> list[dict[str, Any]]:
    """Rows of FRED's graph CSV: a date column (``observation_date``, or ``DATE`` in older
    files) then the series. Missing values are ``.`` or blank and become None."""
    text = body.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if (
        not header
        or len(header) < 2
        or header[0].strip().lower() not in ("observation_date", "date")
        or header[1].strip().upper() != series_id
    ):
        # FRED answers an unknown id with an HTML page, not a CSV.
        raise ConnectorError(f"fred: {locator}: series not found (no CSV for {series_id})")
    rows: list[dict[str, Any]] = []
    for rec in reader:
        if len(rec) < 2:
            continue
        day = rec[0].strip()
        if not _DATE.match(day):
            continue
        rows.append({"date": day, "value": _to_float(rec[1].strip())})
    return rows


def _day(value: str) -> datetime | None:
    try:
        return datetime.combine(date.fromisoformat(value), time(23, 59, 59), tzinfo=UTC)
    except ValueError:
        return None
