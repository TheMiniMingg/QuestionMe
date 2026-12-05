"""FINRA equity data: short interest, Reg SHO daily short-sale volume and OTC (ATS and
non-ATS) weekly volume, read-only.

No credential needed (FINRA's public files on ``cdn.finra.org``):

* ``finra:regsho/daily/2024-01-02?symbol=DEMO``: that day's short-sale volume file (one row
  per symbol; ``symbol`` filters it). ``market`` picks the file: ``CNMS`` (consolidated NMS,
  the default, from 2018-08-01), ``FNQC``, ``FNRA``, ``FNSQ``, ``FNYX`` or ``FORF``.
* ``finra:regsho/daily?symbol=DEMO&start=2024-01-01&end=2024-03-31``: one symbol across
  days (92 days at most; weekends, holidays and days with no file are skipped).
* ``finra:shortinterest/2024-01-12?symbol=DEMO``: the twice-monthly short-interest file for
  that settlement date. Its columns are read from the file's header.

With a free FINRA API credential (optional), the query API as well
(``<dataset>`` is one of :data:`DATASETS`):

* ``finra:otcMarket/consolidatedShortInterest?symbol=DEMO&start=2024-01-01``: short interest
  for one symbol by settlement date.
* ``finra:otcMarket/regShoDaily?symbol=DEMO&start=...&end=...``: daily short-sale volume.
* ``finra:otcMarket/weeklySummary?symbol=DEMO``: weekly OTC volume by venue.
* Any dataset also takes ``eq.<field>=<value>`` (an exact match on a field FINRA names),
  ``fields=a,b,c`` and ``limit``.
* ``finra:metadata/otcMarket/consolidatedShortInterest``: the dataset's field list.

FINRA's query API requires a credential for every dataset, public ones included (since June
2022); the public files above do not. For the API, create a free "public" credential in
the FINRA API Console and give QuestionMe its client id and secret
(``FINRA_API_CLIENT_ID`` and ``FINRA_API_CLIENT_SECRET``, or ``questionme setup
--more-keys``). The connector exchanges them for a short-lived token at FINRA's OAuth endpoint and
sends that token only to ``api.finra.org``; none of the three ever appears in a locator,
citation, error or log line.

FINRA's query API takes its filters in a POST body. That POST is a read: it asks for rows
and changes nothing. Nothing else is ever sent.

Timing: short interest is as of a settlement date and published about a week later on
FINRA's dissemination schedule; Reg SHO daily files appear the evening of the trade date.
Short-interest rows can be revised (``revisionFlag``).
"""

from __future__ import annotations

import csv
import io
import json
import re
import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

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
from questionme.connectors.free_data._common import (
    FreeDataBase,
    canonical,
    check_date,
    check_limit,
    clean_text,
    decode_json,
    end_of_day,
    split_locator,
    to_float,
)
from questionme.connectors.free_data._http import RateLimiter, register_secret, scrub
from questionme.schemas import TargetKind, utcnow

API_HOST = "api.finra.org"
TOKEN_HOST = "ews.fip.finra.org"  # noqa: S105 - a host name, not a password
TOKEN_URL = f"https://{TOKEN_HOST}/fip/rest/ews/oauth2/access_token"
FILES_HOST = "cdn.finra.org"
REGSHO_URL = f"https://{FILES_HOST}/equity/regsho/daily/{{market}}shvol{{day}}.txt"
SHORT_INTEREST_URL = f"https://{FILES_HOST}/equity/otcmarket/biweekly/shrt{{day}}.csv"
#: Reg SHO daily file prefixes: consolidated NMS, then one per FINRA trade reporting facility.
REGSHO_MARKETS = ("CNMS", "FNQC", "FNRA", "FNSQ", "FNYX", "FORF")
MAX_RANGE_DAYS = 92
#: FINRA allows 1200 synchronous requests a minute per IP; stay far below.
FINRA_PER_SECOND = 5.0
PAGE = 5000
MAX_ROWS = 100_000


@dataclass(frozen=True)
class DatasetInfo:
    symbol_field: str | None
    date_field: str | None
    title: str


#: ``group/name`` -> how its symbol and date filters map onto FINRA's fields.
DATASETS: dict[str, DatasetInfo] = {
    "otcMarket/consolidatedShortInterest": DatasetInfo(
        "symbolCode", "settlementDate", "Consolidated short interest"
    ),
    "otcMarket/regShoDaily": DatasetInfo(
        "securitiesInformationProcessorSymbolIdentifier",
        "tradeReportDate",
        "Reg SHO daily short-sale volume",
    ),
    "otcMarket/weeklySummary": DatasetInfo(
        "issueSymbolIdentifier", "weekStartDate", "OTC weekly summary (ATS and non-ATS)"
    ),
    "otcMarket/monthlySummary": DatasetInfo(None, None, "OTC monthly summary"),
    "otcMarket/thresholdList": DatasetInfo(None, None, "Reg SHO threshold list"),
    "otcMarket/blocksSummary": DatasetInfo(None, None, "ATS block summary"),
    "otcMarket/otcBlocksSummary": DatasetInfo(None, None, "OTC block summary"),
}
_LOWER = {k.lower(): k for k in DATASETS}
_FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,79}$")
_VALUE = re.compile(r"^[A-Za-z0-9 .\-_/]{1,100}$")
_SYMBOL = re.compile(r"^[A-Za-z][A-Za-z0-9.\-]{0,13}$")


@dataclass(frozen=True)
class FinraLocator:
    dataset: str
    metadata: bool = False
    params: tuple[tuple[str, str], ...] = ()

    @property
    def group(self) -> str:
        return self.dataset.split("/")[0]

    @property
    def dname(self) -> str:
        return self.dataset.split("/")[1]

    def canonical(self) -> str:
        if self.metadata:
            return f"finra:metadata/{self.dataset}"
        return canonical(f"finra:{self.dataset}", dict(self.params))


@dataclass(frozen=True)
class FinraFileLocator:
    """A public FINRA file (no credential): ``regsho`` daily volume or ``shortinterest``."""

    kind: str  # "regsho" or "shortinterest"
    day: str | None = None
    params: tuple[tuple[str, str], ...] = ()

    def canonical(self) -> str:
        path = "regsho/daily" if self.kind == "regsho" else "shortinterest"
        if self.day:
            path += f"/{self.day}"
        return canonical(f"finra:{path}", dict(self.params))


def _parse_file_locator(path: str, params: dict[str, str]) -> FinraFileLocator:
    low = path.lower()
    kind = "regsho" if low.startswith("regsho/daily") else "shortinterest"
    rest = path[len("regsho/daily") if kind == "regsho" else len("shortinterest") :]
    day = None
    if rest:
        if not rest.startswith("/"):
            raise ConnectorError(f"finra: unknown path {path!r}")
        day = check_date("finra", rest[1:], "file date")
    allowed = {"symbol", "limit"} | ({"market"} if kind == "regsho" else set())
    if kind == "regsho" and day is None:
        allowed |= {"start", "end"}
    for k, v in params.items():
        if k not in allowed:
            ok = ", ".join(sorted(allowed))
            raise ConnectorError(f"finra: {k!r} not allowed on {kind} ({ok})")
        if k == "symbol":
            if not _SYMBOL.match(v):
                raise ConnectorError("finra: bad symbol")
            params[k] = v.upper()
        elif k == "market":
            if v.upper() not in REGSHO_MARKETS:
                raise ConnectorError(f"finra: market must be one of {', '.join(REGSHO_MARKETS)}")
            params[k] = v.upper()
        elif k in ("start", "end"):
            check_date("finra", v, k)
        elif k == "limit":
            check_limit("finra", v, MAX_ROWS, MAX_ROWS)
    if day is None:
        if kind == "shortinterest":
            raise ConnectorError("finra: shortinterest needs a date: finra:shortinterest/<date>")
        if not {"symbol", "start", "end"} <= set(params):
            raise ConnectorError(
                "finra: regsho/daily needs a date (regsho/daily/<date>) or symbol, start and end"
            )
        start, end = date.fromisoformat(params["start"]), date.fromisoformat(params["end"])
        if start > end:
            raise ConnectorError("finra: start is after end")
        if (end - start).days >= MAX_RANGE_DAYS:
            raise ConnectorError(f"finra: a regsho range covers {MAX_RANGE_DAYS} days at most")
    return FinraFileLocator(kind, day, tuple(sorted(params.items())))


def parse_locator(locator: str) -> FinraLocator | FinraFileLocator:
    _, path, params = split_locator(locator, ("finra",))
    if path.lower().startswith(("regsho/daily", "shortinterest")):
        return _parse_file_locator(path, params)
    metadata = path.startswith("metadata/")
    if metadata:
        path = path.removeprefix("metadata/")
    dataset = _LOWER.get(path.lower())
    if dataset is None:
        raise ConnectorError(f"finra: unknown dataset {path!r} ({', '.join(DATASETS)})")
    if metadata:
        if params:
            raise ConnectorError("finra: metadata takes no parameters")
        return FinraLocator(dataset, metadata=True)
    info = DATASETS[dataset]
    for k, v in params.items():
        if k == "symbol":
            if info.symbol_field is None:
                raise ConnectorError(f"finra: {dataset} has no symbol filter; use eq.<field>")
            if not _SYMBOL.match(v):
                raise ConnectorError("finra: bad symbol")
            params[k] = v.upper()
        elif k in ("start", "end"):
            if info.date_field is None:
                raise ConnectorError(f"finra: {dataset} has no date filter; use eq.<field>")
            check_date("finra", v, k)
        elif k == "fields":
            if not all(_FIELD.match(f) for f in v.split(",")):
                raise ConnectorError("finra: fields must be comma-separated field names")
        elif k == "limit":
            check_limit("finra", v, MAX_ROWS, MAX_ROWS)
        elif k.startswith("eq."):
            if not _FIELD.match(k[3:]) or not _VALUE.match(v):
                raise ConnectorError(f"finra: bad filter {k!r}")
        else:
            raise ConnectorError(f"finra: {k!r} not allowed (symbol, start, end, eq.<field>...)")
    if "start" in params and "end" in params and params["start"] > params["end"]:
        raise ConnectorError("finra: start is after end")
    return FinraLocator(dataset, params=tuple(sorted(params.items())))


def query_body(loc: FinraLocator, *, limit: int, offset: int) -> dict[str, Any]:
    """The JSON body FINRA's query API takes."""
    info = DATASETS[loc.dataset]
    p = dict(loc.params)
    compare: list[dict[str, str]] = []
    if "symbol" in p and info.symbol_field:
        compare.append(
            {"compareType": "EQUAL", "fieldName": info.symbol_field, "fieldValue": p["symbol"]}
        )
    for k, v in sorted(p.items()):
        if k.startswith("eq."):
            compare.append({"compareType": "EQUAL", "fieldName": k[3:], "fieldValue": v})
    body: dict[str, Any] = {"limit": limit, "offset": offset}
    if compare:
        body["compareFilters"] = compare
    if info.date_field and ("start" in p or "end" in p):
        body["dateRangeFilters"] = [
            {
                "fieldName": info.date_field,
                "startDate": p.get("start", "1900-01-01"),
                "endDate": p.get("end", "2999-12-31"),
            }
        ]
    if "fields" in p:
        body["fields"] = p["fields"].split(",")
    return body


class FinraConnector(FreeDataBase):
    """Read-only FINRA query API client. Use ``async with FinraConnector(...) as f:``."""

    service = "finra"
    hosts = (FILES_HOST, API_HOST, TOKEN_HOST)
    per_second = FINRA_PER_SECOND
    description = (
        "FINRA equity data, read-only: Reg SHO daily short-sale volume and twice-monthly "
        "short interest from FINRA's public files (no key); OTC weekly volume and the "
        "query API with an optional free credential."
    )

    def __init__(
        self,
        client_id: str | SecretStr | None = None,
        client_secret: str | SecretStr | None = None,
        *,
        secrets: SecretStore | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        limiter: RateLimiter | None = None,
        retry_sleep: Any = None,
        clock: Any = time.monotonic,
    ) -> None:
        super().__init__(transport=transport, limiter=limiter, retry_sleep=retry_sleep)
        store = None
        if client_id is None or client_secret is None:
            store = secrets if secrets is not None else SecretStore()
        if client_id is None and store is not None:
            found = store.get(SecretName.FINRA_CLIENT_ID)
            client_id = found.value if found is not None else None
        if client_secret is None and store is not None:
            found = store.get(SecretName.FINRA_CLIENT_SECRET)
            client_secret = found.value if found is not None else None
        self._id = _plain(client_id)
        self._secret = _plain(client_secret)
        for v in (self._id, self._secret):
            if v:
                register_secret(v)
                self._secret_values.append(v)
        self._token: str | None = None
        self._token_expires = 0.0
        self._clock = clock

    @property
    def configured(self) -> bool:
        """True when an API credential is set (only the query API needs one)."""
        return bool(self._id and self._secret)

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DATASET],
            sends_content_to=list(self.hosts) if self.configured else [FILES_HOST],
        )

    def parse(self, locator: str) -> FinraLocator | FinraFileLocator:
        return parse_locator(locator)

    async def _bearer(self, canon: str) -> str:
        if not self.configured:
            raise AccessDeniedError(
                f"finra: {canon} uses FINRA's query API, which needs a credential (free; set "
                "FINRA_API_CLIENT_ID and FINRA_API_CLIENT_SECRET or run `questionme setup "
                "--more-keys`). Without one, use finra:regsho/daily/<date> or "
                "finra:shortinterest/<date>."
            )
        if self._token and self._clock() < self._token_expires:
            return self._token
        resp, body, _ = await self._http.query_post(
            TOKEN_URL,
            locator=canon,
            params={"grant_type": "client_credentials"},
            auth=(self._id, self._secret),
        )
        data = decode_json("finra", canon, resp, body) if body else None
        token = data.get("access_token") if isinstance(data, dict) else None
        if resp.status_code != 200 or not isinstance(token, str) or not token:
            raise AccessDeniedError(
                f"finra: {canon}: FINRA refused the credential (HTTP {resp.status_code})"
            )
        register_secret(token)
        self._secret_values.append(token)
        try:
            ttl = float(data.get("expires_in") or 600) if isinstance(data, dict) else 600.0
        except (TypeError, ValueError):
            ttl = 600.0
        self._token = token
        self._token_expires = self._clock() + max(30.0, ttl - 60.0)
        return token

    async def _headers(self, canon: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {await self._bearer(canon)}",
            "Accept": "application/json",
        }

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        if isinstance(loc, FinraFileLocator):
            return await self._fetch_file(loc)
        canon = loc.canonical()
        kind = "metadata" if loc.metadata else "data"
        url = f"https://{API_HOST}/{kind}/group/{loc.group}/name/{loc.dname}"
        if loc.metadata:
            resp, body, cut = await self._http.get(
                url, locator=canon, headers=await self._headers(canon)
            )
            self._check(resp, body, canon, cut)
            data = decode_json("finra", canon, resp, body)
            fields = [
                {
                    str(k): clean_text(v, 300)
                    for k, v in f.items()
                    if isinstance(v, str | int | bool)
                }
                for f in (data.get("fields") if isinstance(data, dict) else None) or []
                if isinstance(f, dict)
            ]
            out = {"dataset": loc.dataset, "fields": fields}
            if isinstance(data, dict) and isinstance(data.get("partitionFields"), list):
                out["partition_fields"] = [clean_text(x, 80) for x in data["partitionFields"]]
            return self._item(canon, f"FINRA {loc.dataset} fields", out, as_of=None)
        want = int(dict(loc.params).get("limit", MAX_ROWS))
        rows: list[dict[str, Any]] = []
        total: int | None = None
        offset = 0
        while len(rows) < want:
            page = min(PAGE, want - len(rows))
            resp, body, cut = await self._http.query_post(
                url,
                locator=canon,
                json_body=query_body(loc, limit=page, offset=offset),
                headers=await self._headers(canon),
            )
            if resp.status_code == 204 or (resp.status_code == 200 and not body.strip()):
                break
            self._check(resp, body, canon, cut)
            data = decode_json("finra", canon, resp, body)
            if not isinstance(data, list):
                raise ConnectorError(f"finra: {canon}: unexpected response")
            batch = [r for r in data if isinstance(r, dict)]
            header = resp.headers.get("Record-Total")
            if header and header.isdigit():
                total = int(header)
            for r in batch:
                rows.append(
                    {
                        str(k): clean_text(v, 300) if isinstance(v, str) else v
                        for k, v in r.items()
                        if isinstance(v, str | int | float | bool) or v is None
                    }
                )
            offset += len(batch)
            if len(batch) < page:
                break
        info = DATASETS[loc.dataset]
        dates = sorted(
            str(r[info.date_field])[:10]
            for r in rows
            if info.date_field and isinstance(r.get(info.date_field), str)
        )
        out = {
            "dataset": loc.dataset,
            "query": dict(loc.params),
            "count": total if total is not None else len(rows),
            "rows": rows,
        }
        excerpt = f"{len(rows)} rows" + (f", {dates[0]} to {dates[-1]}" if dates else "")
        return self._item(
            canon,
            f"FINRA {info.title}"
            + (f": {dict(loc.params)['symbol']}" if "symbol" in dict(loc.params) else ""),
            out,
            # Rows are FINRA's current values as of this read: short interest is published
            # about a week after its settlement date and can be revised (revisionFlag).
            as_of=utcnow(),
            truncated=(total or 0) > len(rows),
            excerpt=excerpt,
            newest=dates[-1] if dates else None,
        )

    def _check(self, resp: httpx.Response, body: bytes, canon: str, cut: bool) -> None:
        """Status first, before the body is decoded (an error may have no JSON body)."""
        if cut:
            raise ConnectorError(f"finra: {canon}: response too large")
        if resp.status_code in (401, 403):
            self._token = None
            raise AccessDeniedError(f"finra: {canon}: not authorised (HTTP {resp.status_code})")
        if resp.status_code != 200:
            detail = ""
            try:
                data = json.loads(body) if body.strip() else None
            except ValueError:
                data = None
            if isinstance(data, dict):
                msg = data.get("message") or data.get("error")
                if isinstance(msg, str):
                    detail = ": " + clean_text(msg, 300)
            raise ConnectorError(scrub(f"finra: {canon}: HTTP {resp.status_code}{detail}"))

    # -- public files (no credential) -----------------------------------------------------

    async def _file(self, url: str, canon: str) -> bytes | None:
        """A public file's bytes, or None when FINRA has no file for that date."""
        resp, body, cut = await self._http.get(url, locator=canon)
        if resp.status_code in (403, 404):
            return None  # the CDN answers a missing file with 403 or 404
        if cut:
            raise ConnectorError(f"finra: {canon}: file too large")
        if resp.status_code != 200:
            raise ConnectorError(scrub(f"finra: {canon}: HTTP {resp.status_code}"))
        return body

    async def _fetch_file(self, loc: FinraFileLocator) -> FetchedItem:
        canon = loc.canonical()
        p = dict(loc.params)
        want = int(p.get("limit", MAX_ROWS))
        symbol = p.get("symbol")
        if loc.kind == "shortinterest":
            assert loc.day is not None
            url = SHORT_INTEREST_URL.format(day=loc.day.replace("-", ""))
            body = await self._file(url, canon)
            if body is None:
                raise ConnectorError(
                    f"finra: {canon}: no short-interest file for {loc.day} (files exist only "
                    "for settlement dates, about two a month, published about a week later)"
                )
            rows = parse_short_interest(body, canon, symbol)
            title = "FINRA short interest" + (f": {symbol}" if symbol else "") + f", {loc.day}"
            note = "Settlement-date file; rows can be revised later."
        else:
            market = p.get("market", "CNMS")
            days = (
                [date.fromisoformat(loc.day)]
                if loc.day
                else _weekdays(date.fromisoformat(p["start"]), date.fromisoformat(p["end"]))
            )
            rows = []
            missing: list[str] = []
            # Newest day first, so `limit` keeps the newest rows (put back in date order below).
            for d in reversed(days):
                url = REGSHO_URL.format(market=market, day=d.strftime("%Y%m%d"))
                body = await self._file(url, canon)
                if body is None:
                    missing.append(d.isoformat())
                    continue
                rows += parse_regsho(body, canon, symbol)
                if len(rows) > want:
                    break
            if loc.day and missing:
                raise ConnectorError(
                    f"finra: {canon}: no {market} short-volume file for {loc.day} (weekend, "
                    "holiday, or not yet posted; files appear by 6 pm ET on the trade date)"
                )
            span = loc.day or f"{p['start']} to {p['end']}"
            title = (
                f"FINRA Reg SHO daily short-sale volume ({market})"
                + (f": {symbol}" if symbol else "")
                + f", {span}"
            )
            note = "Short-sale volume reported to FINRA facilities, not short interest."
            if missing:
                days_missing = ", ".join(sorted(missing))
                note += f" No file for {len(missing)} weekday(s) (holidays): {days_missing}."
        total = len(rows)
        rows.sort(key=lambda r: str(r.get("date") or ""))  # stable: a day's rows keep their order
        rows = rows[-want:] if total > want else rows
        out = {"source": "public file", "query": p, "count": total, "rows": rows, "note": note}
        dates = sorted(str(r.get("date")) for r in rows if r.get("date"))
        excerpt = f"{len(rows)} rows" + (f", {dates[0]} to {dates[-1]}" if dates else "")
        if loc.kind == "regsho":
            # Posted by 6 pm ET on the trade date and not revised: known by the end of that day.
            last = loc.day or (dates[-1] if dates else p["end"])
            as_of = end_of_day(last)
        else:
            as_of = utcnow()  # published about a week after settlement; can be revised
        return self._item(
            canon,
            title,
            out,
            as_of=as_of,
            truncated=total > len(rows),
            excerpt=excerpt,
            newest=dates[-1] if dates else None,
        )

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        parse_locator(locator)
        out = [
            ItemRef(
                locator=f"finra:regsho/daily/{_last_weekday(date.today()).isoformat()}",
                title="Reg SHO daily short-sale volume, latest weekday (public file, no key)",
            )
        ]
        if self.configured:
            out += [
                ItemRef(locator=f"finra:metadata/{d}", title=i.title) for d, i in DATASETS.items()
            ]
        return out[: max(1, limit)]


_SI_NUMERIC = ("quantity", "volume", "qty", "days", "change", "percent", "pct", "average", "shares")
_SI_SYMBOL = ("symbolcode", "symbol", "issuesymbolidentifier", "ticker")
#: Column names as the file gives them (camelCase today; spaces or underscores tolerated).
_SI_HEADER = re.compile(r"^[A-Za-z][A-Za-z0-9 _\-]{0,79}$")


def _squash(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _weekdays(start: date, end: date) -> list[date]:
    out = []
    d = start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def _last_weekday(today: date) -> date:
    d = today - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _text(body: bytes) -> str:
    return body.decode("utf-8-sig", errors="replace")


def parse_regsho(body: bytes, canon: str, symbol: str | None) -> list[dict[str, Any]]:
    """Rows of a Reg SHO daily file: ``Date|Symbol|ShortVolume|ShortExemptVolume|
    TotalVolume|Market``. Lines that are not data (a trailer, blanks) are skipped."""
    lines = _text(body).splitlines()
    header = [h.strip() for h in lines[0].split("|")] if lines else []
    need = {"Date", "Symbol", "ShortVolume", "TotalVolume"}
    if not need <= set(header):
        raise ConnectorError(f"finra: {canon}: not a Reg SHO short-volume file")
    idx = {h: i for i, h in enumerate(header)}
    rows: list[dict[str, Any]] = []
    for line in lines[1:]:
        cells = [c.strip() for c in line.split("|")]
        if len(cells) != len(header):
            continue
        raw_day = cells[idx["Date"]]
        if not re.fullmatch(r"\d{8}", raw_day):
            continue
        sym = cells[idx["Symbol"]].upper()
        if symbol and sym != symbol:
            continue
        row: dict[str, Any] = {
            "date": f"{raw_day[:4]}-{raw_day[4:6]}-{raw_day[6:]}",
            "symbol": clean_text(sym, 20),
        }
        for name in ("ShortVolume", "ShortExemptVolume", "TotalVolume"):
            if name in idx:
                row[_snake(name)] = to_float(cells[idx[name]])
        if "Market" in idx:
            row["market"] = clean_text(cells[idx["Market"]], 40)
        rows.append(row)
    return rows


def parse_short_interest(body: bytes, canon: str, symbol: str | None) -> list[dict[str, Any]]:
    """Rows of a short-interest file, columns taken from its header (``|`` or ``,``)."""
    text = _text(body)
    first = text.split("\n", 1)[0]
    if "<" in first[:200]:
        raise ConnectorError(f"finra: {canon}: not a short-interest file")
    delim = "|" if first.count("|") > first.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    header = [h.strip() for h in next(reader, [])]
    if len(header) < 3 or not all(_SI_HEADER.match(h) for h in header if h):
        raise ConnectorError(f"finra: {canon}: not a short-interest file")
    sym_col = next((i for i, h in enumerate(header) if _squash(h) in _SI_SYMBOL), None)
    if symbol and sym_col is None:
        raise ConnectorError(
            f"finra: {canon}: no symbol column in this file ({', '.join(header[:20])})"
        )
    numeric = {i for i, h in enumerate(header) if any(w in h.lower() for w in _SI_NUMERIC)}
    rows: list[dict[str, Any]] = []
    for rec in reader:
        if len(rec) != len(header):
            continue
        if symbol and sym_col is not None and rec[sym_col].strip().upper() != symbol:
            continue
        row: dict[str, Any] = {}
        for i, (h, v) in enumerate(zip(header, rec, strict=True)):
            if not h:
                continue
            v = v.strip()
            row[h] = to_float(v) if i in numeric else clean_text(v, 300)
        rows.append(row)
        if len(rows) > MAX_ROWS:
            break
    return rows


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _plain(value: str | SecretStr | None) -> str:
    if isinstance(value, SecretStr):
        value = value.get_secret_value()
    return (value or "").strip()
