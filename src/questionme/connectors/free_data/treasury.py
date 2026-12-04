"""US Treasury: daily interest rates (yield curves, bill rates, real yields) and the Fiscal
Data API (debt, interest rates on Treasury securities, auctions and more). No key needed.

Locators:

* ``treasury:yield_curve/2024`` or ``treasury:yield_curve/2024-11``: the daily par yield
  curve for a year or a month, one row per day. Other rate sets: ``real_yield_curve``,
  ``bill_rates``, ``long_term_rate``, ``real_long_term``. Optional ``?start=`` and ``?end=``
  (YYYY-MM-DD) narrow the rows.
* ``treasury:fiscal/<endpoint>``: any Fiscal Data dataset, for example
  ``treasury:fiscal/v2/accounting/od/avg_interest_rates?filter=record_date:gte:2024-01-01``.
  Optional ``fields``, ``filter``, ``sort`` (passed as Fiscal Data documents them) and
  ``limit``.

Rates come from the daily XML feed on home.treasury.gov; the XML's element names
(``BC_10YEAR``, ``ROUND_B1_CLOSE_4WK_2``...) are kept as field names, with the date as
``date``. Values Treasury left out (a maturity not quoted that day) are absent, not zero.

Revisions: Treasury corrects a published rate only rarely and the feed shows the current
value, so a point-in-time check should treat a row as known at the end of its own day.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from typing import Any

from questionme.connectors.base import ConnectorError, ConnectorInfo, FetchedItem, ItemRef
from questionme.connectors.free_data._common import (
    FreeDataBase,
    canonical,
    check_date,
    check_limit,
    check_params,
    clean_text,
    decode_json,
    end_of_day,
    split_locator,
    to_float,
)
from questionme.schemas import TargetKind

RATES_HOST = "home.treasury.gov"
FISCAL_HOST = "api.fiscaldata.treasury.gov"
RATES_URL = f"https://{RATES_HOST}/resource-center/data-chart-center/interest-rates/pages/xml"
FISCAL_BASE = f"https://{FISCAL_HOST}/services/api/fiscal_service"

#: Locator name -> the feed's ``data`` value.
RATE_SETS = {
    "yield_curve": "daily_treasury_yield_curve",
    "real_yield_curve": "daily_treasury_real_yield_curve",
    "bill_rates": "daily_treasury_bill_rates",
    "long_term_rate": "daily_treasury_long_term_rate",
    "real_long_term": "daily_treasury_real_long_term",
}
#: The feed pages a year 300 rows at a time; a year has about 250 trading days.
MAX_PAGES = 20
MAX_FISCAL_ROWS = 50_000
FISCAL_PAGE = 10_000

_YEAR = re.compile(r"^(19[9]\d|20\d\d)$")
_MONTH = re.compile(r"^(19[9]\d|20\d\d)-(0[1-9]|1[0-2])$")
_FISCAL_PATH = re.compile(r"^v[12](/[a-z0-9_]{1,60}){1,6}$")
_FISCAL_FIELDS = re.compile(r"^[a-z0-9_]{1,60}(,[a-z0-9_]{1,60}){0,60}$")
_FISCAL_FILTER = re.compile(
    r"^[a-z0-9_]{1,60}:(eq|lt|lte|gt|gte|in):[A-Za-z0-9_.\-() ,]{1,200}"
    r"(,[a-z0-9_]{1,60}:(eq|lt|lte|gt|gte|in):[A-Za-z0-9_.\-() ,]{1,200}){0,9}$"
)
_FISCAL_SORT = re.compile(r"^-?[a-z0-9_]{1,60}(,-?[a-z0-9_]{1,60}){0,9}$")
_DATE_FIELDS = ("NEW_DATE", "INDEX_DATE", "QUOTE_DATE", "DATE")
_NS_META = "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
_NS_DATA = "http://schemas.microsoft.com/ado/2007/08/dataservices"


@dataclass(frozen=True)
class TreasuryLocator:
    view: str  # "rates" or "fiscal"
    rate_set: str | None = None
    period: str | None = None  # "2024" or "2024-11"
    endpoint: str | None = None
    params: tuple[tuple[str, str], ...] = ()

    def canonical(self) -> str:
        if self.view == "rates":
            return canonical(f"treasury:{self.rate_set}/{self.period}", dict(self.params))
        return canonical(f"treasury:fiscal/{self.endpoint}", dict(self.params))


def parse_locator(locator: str) -> TreasuryLocator:
    _, path, params = split_locator(locator, ("treasury",))
    head, _, rest = path.partition("/")
    if head in RATE_SETS:
        if not (_YEAR.match(rest) or _MONTH.match(rest)):
            raise ConnectorError("treasury: rates need a year (2024) or a month (2024-11)")
        check_params("treasury", params, ("start", "end"))
        for k, v in params.items():
            check_date("treasury", v, k)
        return TreasuryLocator("rates", head, rest, params=tuple(sorted(params.items())))
    if head == "fiscal":
        if not _FISCAL_PATH.match(rest):
            raise ConnectorError(f"treasury: bad Fiscal Data endpoint {rest!r}")
        check_params("treasury", params, ("fields", "filter", "sort", "limit"))
        if "fields" in params and not _FISCAL_FIELDS.match(params["fields"]):
            raise ConnectorError("treasury: fields must be comma-separated field names")
        if "filter" in params and not _FISCAL_FILTER.match(params["filter"]):
            raise ConnectorError("treasury: filter must look like field:op:value[,...]")
        if "sort" in params and not _FISCAL_SORT.match(params["sort"]):
            raise ConnectorError("treasury: sort must be comma-separated field names")
        check_limit("treasury", params.get("limit"), MAX_FISCAL_ROWS, MAX_FISCAL_ROWS)
        return TreasuryLocator("fiscal", endpoint=rest, params=tuple(sorted(params.items())))
    raise ConnectorError(
        f"treasury: unknown view {head!r} ({', '.join(RATE_SETS)} or fiscal/<endpoint>)"
    )


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_rates_xml(body: bytes) -> list[dict[str, Any]]:
    """Rows from the Treasury rates feed (an Atom feed of OData ``properties``)."""
    head = body[:4096].upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in body.upper():
        raise ConnectorError("treasury: refusing XML with a DTD or entities")
    try:
        root = ET.fromstring(body)  # noqa: S314 - no DTD or entities, checked above
    except ET.ParseError:
        raise ConnectorError("treasury: the rates feed was not valid XML") from None
    rows: list[dict[str, Any]] = []
    for props in root.iter(f"{{{_NS_META}}}properties"):
        row: dict[str, Any] = {}
        for child in props:
            name = _local(child.tag)
            if not re.match(r"^[A-Za-z][A-Za-z0-9_]{0,60}$", name):
                continue
            nulls = child.get(f"{{{_NS_META}}}null") == "true"
            text = (child.text or "").strip()
            if nulls or not text:
                continue
            if name.upper() in _DATE_FIELDS:
                row["date"] = text[:10]
            elif name.upper() == "ID":
                continue
            else:
                num = to_float(text)
                row[name] = num if num is not None else clean_text(text, 100)
        if "date" in row:
            rows.append(row)
    rows.sort(key=lambda r: r["date"])
    return rows


class TreasuryConnector(FreeDataBase):
    """Read-only Treasury rates and Fiscal Data. Use ``async with TreasuryConnector() as t:``."""

    service = "treasury"
    hosts = (RATES_HOST, FISCAL_HOST)
    per_second = 4.0
    description = (
        "US Treasury daily rates (par and real yield curves, bill rates, long-term rates) and "
        "the Fiscal Data API, read-only. No key."
    )

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DATASET],
            sends_content_to=list(self.hosts),
        )

    def parse(self, locator: str) -> TreasuryLocator:
        return parse_locator(locator)

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        if loc.view == "rates":
            return await self._rates(loc)
        return await self._fiscal(loc)

    async def _rates(self, loc: TreasuryLocator) -> FetchedItem:
        canon = loc.canonical()
        assert loc.rate_set is not None
        assert loc.period is not None
        data_name = RATE_SETS[loc.rate_set]
        if "-" in loc.period:
            base = {"data": data_name, "field_tdr_date_value_month": loc.period.replace("-", "")}
            pages = [None]
        else:
            base = {"data": data_name, "field_tdr_date_value": loc.period}
            pages = list(range(MAX_PAGES))
        rows: list[dict[str, Any]] = []
        truncated = False
        for page in pages:
            query = dict(base)
            if page is not None:
                query["page"] = str(page)
            resp, body, cut = await self._http.get(RATES_URL, locator=canon, params=query)
            if cut:
                raise ConnectorError(f"treasury: {canon}: response too large")
            if resp.status_code != 200:
                raise ConnectorError(f"treasury: {canon}: HTTP {resp.status_code}")
            got = parse_rates_xml(body)
            rows += got
            if page is None or not got:
                break
        else:
            truncated = True
        seen: dict[str, dict[str, Any]] = {r["date"]: r for r in rows}
        rows = [seen[d] for d in sorted(seen)]
        p = dict(loc.params)
        if "start" in p:
            rows = [r for r in rows if r["date"] >= p["start"]]
        if "end" in p:
            rows = [r for r in rows if r["date"] <= p["end"]]
        fields = sorted({k for r in rows for k in r if k != "date"})
        data = {"rate_set": loc.rate_set, "period": loc.period, "fields": fields, "rows": rows}
        as_of = end_of_day(rows[-1]["date"]) if rows else None
        excerpt = None
        if rows:
            last = rows[-1]
            excerpt = f"{last['date']}: " + ", ".join(
                f"{k}={last[k]}" for k in fields[:12] if k in last
            )
        title = f"Treasury {loc.rate_set.replace('_', ' ')} {loc.period}"
        return self._item(canon, title, data, as_of=as_of, truncated=truncated, excerpt=excerpt)

    async def _fiscal(self, loc: TreasuryLocator) -> FetchedItem:
        canon = loc.canonical()
        p = dict(loc.params)
        want = int(p.pop("limit", MAX_FISCAL_ROWS))
        query = {k: v for k, v in p.items()}
        rows: list[dict[str, Any]] = []
        total = 0
        labels: dict[str, Any] = {}
        page = 1
        while len(rows) < want:
            size = min(FISCAL_PAGE, want - len(rows))
            q = {**query, "format": "json", "page[number]": str(page), "page[size]": str(size)}
            resp, body, cut = await self._http.get(
                f"{FISCAL_BASE}/{loc.endpoint}", locator=canon, params=q
            )
            if cut:
                raise ConnectorError(f"treasury: {canon}: response too large")
            data = decode_json("treasury", canon, resp, body)
            if resp.status_code != 200 or not isinstance(data, dict):
                detail = ""
                if isinstance(data, dict) and isinstance(data.get("message"), str):
                    detail = ": " + clean_text(data["message"], 300)
                raise ConnectorError(f"treasury: {canon}: HTTP {resp.status_code}{detail}")
            # A partial or reshaped reply must not crash the read: take what is well formed.
            raw_rows = data.get("data")
            batch = (
                [r for r in raw_rows if isinstance(r, dict)] if isinstance(raw_rows, list) else []
            )
            raw_meta = data.get("meta")
            meta: dict[str, Any] = raw_meta if isinstance(raw_meta, dict) else {}
            total = _whole(meta.get("total-count"), len(batch))
            raw_labels = meta.get("labels")
            labels = raw_labels if isinstance(raw_labels, dict) and raw_labels else labels
            raw_types = meta.get("dataTypes")
            types: dict[str, Any] = raw_types if isinstance(raw_types, dict) else {}
            for r in batch:
                rows.append({str(k): _fiscal_value(v, types.get(k)) for k, v in r.items()})
            pages = _whole(meta.get("total-pages"), 1)
            if not batch or page >= pages:
                break
            page += 1
        dates = sorted(str(r["record_date"]) for r in rows if isinstance(r.get("record_date"), str))
        out = {
            "endpoint": loc.endpoint,
            "query": dict(loc.params),
            "count": total,
            "labels": {str(k): clean_text(v, 200) for k, v in labels.items()},
            "rows": rows[:want],
        }
        excerpt = f"{len(rows)} of {total} rows" + (f", latest {dates[-1]}" if dates else "")
        return self._item(
            canon,
            f"Treasury Fiscal Data {loc.endpoint}",
            out,
            as_of=end_of_day(dates[-1]) if dates else None,
            truncated=total > len(rows),
            excerpt=excerpt,
        )

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = parse_locator(locator)
        if loc.view != "rates" or loc.period is None or "-" in loc.period:
            return []
        year = int(loc.period)
        last = 12 if year < date.today().year else date.today().month
        return [
            ItemRef(
                locator=f"treasury:{loc.rate_set}/{year}-{m:02d}",
                title=f"{loc.rate_set} {year}-{m:02d}",
                media_type="application/json",
            )
            for m in range(1, last + 1)
        ][: max(1, limit)]


def _whole(value: Any, default: int) -> int:
    """A count from the reply's metadata, or ``default`` when it is missing or not a number."""
    if isinstance(value, bool):
        return default
    try:
        return int(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


#: Fiscal Data ``meta.dataTypes`` values that hold quantities (converted to numbers).
_NUMERIC_TYPES = ("NUMBER", "CURRENCY", "PERCENTAGE", "RATE")


def _fiscal_value(value: Any, data_type: Any = None) -> Any:
    """Fiscal Data sends every value as a string and declares each field's type in
    ``meta.dataTypes``. Quantities (numbers, currency, percentages) become floats and
    ``null`` None; everything else, identifiers and integer codes included, stays text."""
    if value is None or value == "null":
        return None
    if isinstance(value, str):
        kind = str(data_type or "").upper()
        if kind.startswith(_NUMERIC_TYPES):
            num = to_float(value)
            if num is not None:
                return num
        return clean_text(value, 500)
    return value
