"""US Bureau of Labor Statistics: CPI, payrolls, unemployment, wages, PPI and every other
BLS time series, read-only.

Locators:

* ``bls:CUUR0000SA0``: a series (CPI-U, all items, not seasonally adjusted here), the last
  ten years by default. ``?start=2015&end=2024`` picks the years; ``?catalog=true`` adds the
  series' catalog details (registered key only).
* ``bls:CUUR0000SA0/latest``: the latest value only.

A key is optional. Without one the connector uses the BLS v1 API (25 queries a day, no
catalog); with one (``BLS_API_KEY`` or ``questionme setup``) it uses v2 (500 a day). Long
ranges are split into ten-year requests. The key travels only in the query string BLS asks
for and never appears in a locator, a citation or an error.

Each row keeps BLS's ``year``, ``period`` (``M01``..``M12``, ``M13`` for an annual average,
``Q01``..``Q05``, ``S01``..``S03``, ``A01``) and footnotes (``P`` marks preliminary values),
plus a ``date`` for the start of the period. BLS revises some series (payrolls above all) and
the API serves only the current values, so a point-in-time check cannot rely on it alone:
use the matching ALFRED series where one exists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx
from pydantic import SecretStr

from questionme.config.secrets import SecretName, SecretStore
from questionme.connectors.base import ConnectorError, ConnectorInfo, FetchedItem
from questionme.connectors.free_data._common import (
    FreeDataBase,
    canonical,
    check_params,
    clean_text,
    decode_json,
    split_locator,
    to_float,
)
from questionme.connectors.free_data._http import RateLimiter, register_secret, scrub
from questionme.schemas import TargetKind, utcnow

BLS_HOST = "api.bls.gov"
#: BLS allows 50 requests per 10 seconds; stay under it.
BLS_PER_SECOND = 4.0
YEARS_PER_REQUEST = 10
MAX_YEARS = 40

_SERIES = re.compile(r"^[A-Z0-9]{3,40}$")
_YEARS = re.compile(r"^(19|20)\d\d$")


@dataclass(frozen=True)
class BlsLocator:
    series_id: str
    latest: bool = False
    params: tuple[tuple[str, str], ...] = ()

    def canonical(self) -> str:
        base = f"bls:{self.series_id}" + ("/latest" if self.latest else "")
        return canonical(base, dict(self.params))


def parse_locator(locator: str) -> BlsLocator:
    _, path, params = split_locator(locator, ("bls",))
    series, _, view = path.partition("/")
    series = series.upper()
    if not _SERIES.match(series):
        raise ConnectorError(f"bls: bad series id {series!r}")
    if view not in ("", "latest"):
        raise ConnectorError(f"bls: unknown view {view!r} (only /latest)")
    latest = view == "latest"
    check_params("bls", params, () if latest else ("start", "end", "catalog"))
    for k in ("start", "end"):
        if k in params and not _YEARS.match(params[k]):
            raise ConnectorError(f"bls: {k} must be a year such as 2015")
    if "start" in params and "end" in params and int(params["start"]) > int(params["end"]):
        raise ConnectorError("bls: start is after end")
    last = int(params.get("end", date.today().year))
    if "start" in params and last - int(params["start"]) + 1 > MAX_YEARS:
        raise ConnectorError(f"bls: at most {MAX_YEARS} years per locator")
    if "catalog" in params and params["catalog"] not in ("true", "false"):
        raise ConnectorError("bls: catalog must be true or false")
    return BlsLocator(series, latest, tuple(sorted(params.items())))


def period_date(year: str, period: str) -> str | None:
    """The first day of a BLS period, or None for codes without one."""
    try:
        y = int(year)
    except ValueError:
        return None
    m = re.match(r"^([MQSA])(\d\d)$", period)
    if not m:
        return None
    kind, n = m.group(1), int(m.group(2))
    if kind == "M" and 1 <= n <= 12:
        return date(y, n, 1).isoformat()
    if kind == "M" and n == 13:
        return date(y, 1, 1).isoformat()
    if kind == "Q" and 1 <= n <= 4:
        return date(y, 3 * (n - 1) + 1, 1).isoformat()
    if kind == "S" and n in (1, 2):
        return date(y, 1 if n == 1 else 7, 1).isoformat()
    if kind in ("A", "Q", "S"):
        return date(y, 1, 1).isoformat()
    return None


class BlsConnector(FreeDataBase):
    """Read-only BLS client. Use ``async with BlsConnector(...) as bls:``."""

    service = "bls"
    hosts = (BLS_HOST,)
    per_second = BLS_PER_SECOND
    description = (
        "US Bureau of Labor Statistics time series (CPI, payrolls, unemployment, wages, PPI), "
        "read-only. Key optional."
    )

    def __init__(
        self,
        api_key: str | SecretStr | None = None,
        *,
        secrets: SecretStore | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        limiter: RateLimiter | None = None,
        retry_sleep: Any = None,
        today: date | None = None,
    ) -> None:
        super().__init__(transport=transport, limiter=limiter, retry_sleep=retry_sleep)
        if api_key is None:
            found = (secrets or SecretStore()).get(SecretName.BLS_API_KEY)
            api_key = found.value if found is not None else None
        key = api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        self._key = (key or "").strip()
        if self._key:
            register_secret(self._key)
            self._secret_values.append(self._key)
        self._today = today

    @property
    def has_key(self) -> bool:
        return bool(self._key)

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DATASET],
            sends_content_to=list(self.hosts),
        )

    def parse(self, locator: str) -> BlsLocator:
        return parse_locator(locator)

    def _url(self, series: str) -> str:
        version = "v2" if self._key else "v1"
        return f"https://{BLS_HOST}/publicAPI/{version}/timeseries/data/{series}"

    async def _get(self, loc: BlsLocator, canon: str, query: dict[str, str]) -> dict[str, Any]:
        if self._key:
            query = {**query, "registrationkey": self._key}
        resp, body, cut = await self._http.get(
            self._url(loc.series_id), locator=canon, params=query
        )
        if cut:
            raise ConnectorError(f"bls: {canon}: response too large")
        data = decode_json("bls", canon, resp, body)
        if resp.status_code != 200 or not isinstance(data, dict):
            raise ConnectorError(f"bls: {canon}: HTTP {resp.status_code}")
        messages = [clean_text(m, 300) for m in data.get("message") or [] if isinstance(m, str)]
        if data.get("status") != "REQUEST_SUCCEEDED":
            detail = "; ".join(messages) or str(data.get("status"))
            raise ConnectorError(scrub(f"bls: {canon}: {detail}"))
        for m in messages:
            low = m.lower()
            if "does not exist" in low or "locked" in low:
                raise ConnectorError(scrub(f"bls: {canon}: {m}"))
        # "No Data Available for Series X Year: 2026" comes per year beside real rows; it is
        # kept as a note, and only a fetch with no rows at all fails (see fetch).
        data["_messages"] = messages
        return data

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        canon = loc.canonical()
        p = dict(loc.params)
        today = self._today or date.today()
        if loc.latest:
            chunks: list[dict[str, str]] = [{"latest": "true"}]
        else:
            end = int(p.get("end", today.year))
            start = int(p.get("start", end - YEARS_PER_REQUEST + 1))
            if end - start + 1 > MAX_YEARS:
                raise ConnectorError(f"bls: at most {MAX_YEARS} years per locator")
            chunks = []
            y = start
            while y <= end:
                chunk_end = min(end, y + YEARS_PER_REQUEST - 1)
                chunks.append({"startyear": str(y), "endyear": str(chunk_end)})
                y = chunk_end + 1
            if p.get("catalog") == "true":
                if not self._key:
                    raise ConnectorError("bls: catalog needs a BLS key (BLS_API_KEY)")
                chunks[0]["catalog"] = "true"
        rows: list[dict[str, Any]] = []
        catalog: dict[str, Any] | None = None
        notes: list[str] = []
        for q in chunks:
            data = await self._get(loc, canon, q)
            notes += data.get("_messages") or []
            series = ((data.get("Results") or {}).get("series")) or []
            for s in series:
                if not isinstance(s, dict):
                    continue
                if isinstance(s.get("catalog"), dict):
                    catalog = {
                        str(k): clean_text(v, 300)
                        for k, v in s["catalog"].items()
                        if isinstance(v, str | int | float)
                    }
                for d in s.get("data") or []:
                    if isinstance(d, dict):
                        rows.append(_row(d))
        if not rows and any("no data available" in n.lower() for n in notes):
            raise ConnectorError(scrub(f"bls: {canon}: {notes[0]}"))
        rows.sort(key=lambda r: (r["year"], r["period"]))
        dedup = {(r["year"], r["period"]): r for r in rows}
        rows = list(dedup.values())
        out: dict[str, Any] = {
            "series_id": loc.series_id,
            "query": p,
            "api": "v2" if self._key else "v1",
            "rows": rows,
            "revisions": "current values only; BLS does not serve past vintages here",
        }
        if catalog:
            out["catalog"] = catalog
        if notes:
            out["notes"] = notes[:10]
        title = (catalog or {}).get("series_title") or f"BLS {loc.series_id}"
        excerpt = ", ".join(f"{r['year']} {r['period']}={r['value']}" for r in rows[-5:])
        return self._item(
            canon,
            str(title) + (" (latest)" if loc.latest else ""),
            out,
            # The values are BLS's current ones as of this read, not as of their period:
            # January's figure is public only in February and may be revised later. The
            # newest period is what shows a series that stopped updating.
            as_of=utcnow(),
            excerpt=excerpt or None,
            newest=max(
                (r["date"] for r in rows if r["date"] and r["value"] is not None), default=None
            ),
        )


def _row(d: dict[str, Any]) -> dict[str, Any]:
    year = str(d.get("year", ""))
    period = str(d.get("period", ""))
    footnotes = [
        {"code": clean_text(f.get("code") or "", 10), "text": clean_text(f.get("text") or "", 200)}
        for f in d.get("footnotes") or []
        if isinstance(f, dict) and (f.get("code") or f.get("text"))
    ]
    row: dict[str, Any] = {
        "year": year,
        "period": period,
        "period_name": clean_text(d.get("periodName") or "", 40),
        "date": period_date(year, period),
        "value": to_float(d.get("value")),
        "preliminary": any(f["code"] == "P" for f in footnotes),
    }
    if d.get("latest") == "true":
        row["latest"] = True
    if footnotes:
        row["footnotes"] = footnotes
    return row
