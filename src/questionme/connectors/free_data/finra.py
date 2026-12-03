"""FINRA equity data: short interest, Reg SHO daily short-sale volume and OTC (ATS and
non-ATS) weekly volume, read-only.

Locators (``<dataset>`` is one of :data:`DATASETS`):

* ``finra:otcMarket/consolidatedShortInterest?symbol=DEMO&start=2024-01-01``: short interest
  for one symbol by settlement date.
* ``finra:otcMarket/regShoDaily?symbol=DEMO&start=...&end=...``: daily short-sale volume.
* ``finra:otcMarket/weeklySummary?symbol=DEMO``: weekly OTC volume by venue.
* Any dataset also takes ``eq.<field>=<value>`` (an exact match on a field FINRA names),
  ``fields=a,b,c`` and ``limit``.
* ``finra:metadata/otcMarket/consolidatedShortInterest``: the dataset's field list.

FINRA requires an API credential for every dataset, public ones included (since June 2022).
Create a free "public" credential in the FINRA API Console and give QuestionMe its client id
and secret (``FINRA_API_CLIENT_ID`` and ``FINRA_API_CLIENT_SECRET``, or ``questionme
setup``). The connector exchanges them for a short-lived token at FINRA's OAuth endpoint and
sends that token only to ``api.finra.org``; none of the three ever appears in a locator,
citation, error or log line.

FINRA's query API takes its filters in a POST body. That POST is a read: it asks for rows
and changes nothing. Nothing else is ever sent.

Timing: short interest is as of a settlement date and published about a week later on
FINRA's dissemination schedule; Reg SHO daily files appear the evening of the trade date.
Short-interest rows can be revised (``revisionFlag``).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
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
    split_locator,
)
from questionme.connectors.free_data._http import RateLimiter, register_secret, scrub
from questionme.schemas import TargetKind, utcnow

API_HOST = "api.finra.org"
TOKEN_HOST = "ews.fip.finra.org"  # noqa: S105 - a host name, not a password
TOKEN_URL = f"https://{TOKEN_HOST}/fip/rest/ews/oauth2/access_token"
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


def parse_locator(locator: str) -> FinraLocator:
    _, path, params = split_locator(locator, ("finra",))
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
    hosts = (API_HOST, TOKEN_HOST)
    per_second = FINRA_PER_SECOND
    description = (
        "FINRA equity data (short interest, Reg SHO daily short-sale volume, OTC weekly "
        "volume), read-only. Needs a free FINRA API credential."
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
        return bool(self._id and self._secret)

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DATASET],
            sends_content_to=list(self.hosts),
        )

    def parse(self, locator: str) -> FinraLocator:
        return parse_locator(locator)

    async def _bearer(self, canon: str) -> str:
        if not self.configured:
            raise AccessDeniedError(
                "finra: no API credential (set FINRA_API_CLIENT_ID and FINRA_API_CLIENT_SECRET "
                "or run `questionme setup`; a public credential is free)"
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

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        parse_locator(locator)
        return [ItemRef(locator=f"finra:metadata/{d}", title=i.title) for d, i in DATASETS.items()][
            : max(1, limit)
        ]


def _plain(value: str | SecretStr | None) -> str:
    if isinstance(value, SecretStr):
        value = value.get_secret_value()
    return (value or "").strip()
