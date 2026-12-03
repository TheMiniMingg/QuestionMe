"""CFTC Commitments of Traders (COT): weekly futures and options positions by trader type,
from the CFTC's public reporting site, read-only. No key.

Locators (``<report>`` is one of :data:`REPORTS`):

* ``cftc:<report>?code=067651``: one market by its CFTC contract market code, oldest first.
  ``?start=`` and ``?end=`` (YYYY-MM-DD, on the report date) and ``?limit=`` narrow it.
* ``cftc:<report>?market=crude``: markets whose name contains the words (case-insensitive).
* ``list_items("cftc:<report>?market=gold")``: the matching markets and their codes.

Rows keep the CFTC's column names (``market_and_exchange_names``,
``report_date_as_yyyy_mm_dd``, ``open_interest_all``, ``noncomm_positions_long_all``...),
with numbers as numbers.

Timing matters for any backtest: a report holds positions as of a **Tuesday** and is
released the following **Friday at 3:30 pm Eastern** (later after a federal holiday). Each
row carries ``position_date`` and ``released_estimate``, that Friday, so a check can see
whether a model used the data before it was public. The estimate ignores holiday delays;
treat it as the earliest possible release.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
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

CFTC_HOST = "publicreporting.cftc.gov"
CFTC_BASE = f"https://{CFTC_HOST}/resource"

#: Locator name -> Socrata dataset id on publicreporting.cftc.gov.
REPORTS = {
    "legacy_futures": "6dca-aqww",
    "legacy_combined": "jun7-fc8e",
    "disaggregated_futures": "72hh-3qpy",
    "disaggregated_combined": "kh3c-gbw2",
    "tff_futures": "gpe5-46if",
    "tff_combined": "yw9f-hn96",
    "cit_supplemental": "4zgm-a668",
}
DATE_COLUMN = "report_date_as_yyyy_mm_dd"
CODE_COLUMN = "cftc_contract_market_code"
NAME_COLUMN = "market_and_exchange_names"
PAGE = 5000
MAX_ROWS = 50_000

_CODE = re.compile(r"^[A-Za-z0-9]{1,12}$")
_WORDS = re.compile(r"^[A-Za-z0-9 .&/\-]{2,60}$")
#: Columns kept as text even when they look numeric (codes and identifiers).
_TEXT_COLUMNS = frozenset(
    {
        CODE_COLUMN,
        "cftc_market_code",
        "cftc_region_code",
        "cftc_commodity_code",
        "cftc_subgroup_code",
        "commodity_subgroup_name",
        "id",
        "yyyy_report_week_ww",
        "as_of_date_in_form_yymmdd",
        "contract_units",
        "futonly_or_combined",
    }
)


@dataclass(frozen=True)
class CftcLocator:
    report: str
    params: tuple[tuple[str, str], ...]

    @property
    def dataset(self) -> str:
        return REPORTS[self.report]

    def canonical(self) -> str:
        return canonical(f"cftc:{self.report}", dict(self.params))


def parse_locator(locator: str) -> CftcLocator:
    _, path, params = split_locator(locator, ("cftc",))
    if path not in REPORTS:
        raise ConnectorError(f"cftc: unknown report {path!r} ({', '.join(REPORTS)})")
    check_params("cftc", params, ("code", "market", "start", "end", "limit"))
    if "code" not in params and "market" not in params:
        raise ConnectorError("cftc: give ?code=<contract market code> or ?market=<words>")
    if "code" in params:
        if not _CODE.match(params["code"]):
            raise ConnectorError("cftc: a contract market code is letters and digits")
        params["code"] = params["code"].upper()
    if "market" in params and not _WORDS.match(params["market"]):
        raise ConnectorError("cftc: market words may hold letters, digits, spaces and .&/-")
    for k in ("start", "end"):
        if k in params:
            check_date("cftc", params[k], k)
    check_limit("cftc", params.get("limit"), MAX_ROWS, MAX_ROWS)
    return CftcLocator(path, tuple(sorted(params.items())))


def _soql_string(value: str) -> str:
    """A SoQL string literal. Inputs are already restricted to safe characters."""
    return "'" + value.replace("'", "''") + "'"


def where_clause(loc: CftcLocator) -> str:
    p = dict(loc.params)
    parts: list[str] = []
    if "code" in p:
        parts.append(f"{CODE_COLUMN}={_soql_string(p['code'])}")
    if "market" in p:
        parts.append(f"upper({NAME_COLUMN}) like {_soql_string('%' + p['market'].upper() + '%')}")
    if "start" in p:
        parts.append(f"{DATE_COLUMN}>={_soql_string(p['start'] + 'T00:00:00.000')}")
    if "end" in p:
        parts.append(f"{DATE_COLUMN}<={_soql_string(p['end'] + 'T23:59:59.999')}")
    return " AND ".join(parts)


def release_estimate(position_date: str) -> str | None:
    """The Friday after a Tuesday position date (the usual release day)."""
    try:
        d = date.fromisoformat(position_date[:10])
    except ValueError:
        return None
    days = (4 - d.weekday()) % 7 or 7
    return (d + timedelta(days=days)).isoformat()


def _cell(column: str, value: Any) -> Any:
    if value is None:
        return None
    if column in _TEXT_COLUMNS or not isinstance(value, str):
        return clean_text(value, 300) if isinstance(value, str) else value
    num = to_float(value) if re.match(r"^-?\d+(\.\d+)?$", value.strip()) else None
    return num if num is not None else clean_text(value, 300)


class CftcConnector(FreeDataBase):
    """Read-only Commitments of Traders client. Use ``async with CftcConnector() as c:``."""

    service = "cftc"
    hosts = (CFTC_HOST,)
    per_second = 2.0
    description = (
        "CFTC Commitments of Traders: weekly futures and options positions by trader type "
        "(legacy, disaggregated, traders in financial futures), read-only. No key."
    )

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DATASET],
            sends_content_to=list(self.hosts),
        )

    def parse(self, locator: str) -> CftcLocator:
        return parse_locator(locator)

    async def _query(self, loc: CftcLocator, canon: str, **soql: str) -> list[dict[str, Any]]:
        resp, body, cut = await self._http.get(
            f"{CFTC_BASE}/{loc.dataset}.json", locator=canon, params=soql
        )
        if cut:
            raise ConnectorError(f"cftc: {canon}: response too large")
        data = decode_json("cftc", canon, resp, body)
        if resp.status_code != 200 or not isinstance(data, list):
            detail = ""
            if isinstance(data, dict) and isinstance(data.get("message"), str):
                detail = ": " + clean_text(data["message"], 300)
            raise ConnectorError(f"cftc: {canon}: HTTP {resp.status_code}{detail}")
        return [r for r in data if isinstance(r, dict)]

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        canon = loc.canonical()
        want = int(dict(loc.params).get("limit", MAX_ROWS))
        where = where_clause(loc)
        rows: list[dict[str, Any]] = []
        offset = 0
        more = False
        while len(rows) < want:
            page = min(PAGE, want - len(rows))
            batch = await self._query(
                loc,
                canon,
                **{
                    "$where": where,
                    "$order": f"{DATE_COLUMN} ASC, {CODE_COLUMN} ASC",
                    "$limit": str(page),
                    "$offset": str(offset),
                },
            )
            for r in batch:
                row = {str(k): _cell(str(k), v) for k, v in r.items() if not str(k).startswith(":")}
                pos = str(r.get(DATE_COLUMN) or "")[:10]
                if pos:
                    row["position_date"] = pos
                    row["released_estimate"] = release_estimate(pos)
                rows.append(row)
            offset += len(batch)
            more = len(batch) == page
            if not more:
                break
        if more:  # stopped at the limit: is anything left beyond it?
            probe = await self._query(
                loc,
                canon,
                **{
                    "$where": where,
                    "$order": f"{DATE_COLUMN} ASC, {CODE_COLUMN} ASC",
                    "$limit": "1",
                    "$offset": str(offset),
                },
            )
            more = bool(probe)
        markets = sorted({str(r.get(NAME_COLUMN)) for r in rows if r.get(NAME_COLUMN)})
        released = [r["released_estimate"] for r in rows if r.get("released_estimate")]
        data = {
            "report": loc.report,
            "query": dict(loc.params),
            "markets": markets[:50],
            "rows": rows,
            "timing": "positions as of Tuesday; released_estimate is the following Friday, "
            "3:30 pm ET (later after federal holidays)",
        }
        last = rows[-1] if rows else None
        excerpt = None
        if last:
            excerpt = (
                f"{last.get('position_date')} {last.get(NAME_COLUMN)}: open interest "
                f"{last.get('open_interest_all')}"
            )
        title = f"CFTC COT {loc.report}" + (f": {markets[0]}" if len(markets) == 1 else "")
        return self._item(
            canon,
            title,
            data,
            as_of=end_of_day(max(released)) if released else None,
            truncated=more,
            excerpt=excerpt,
        )

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = parse_locator(locator)
        canon = loc.canonical()
        rows = await self._query(
            loc,
            canon,
            **{
                "$select": f"{NAME_COLUMN}, {CODE_COLUMN}, max({DATE_COLUMN}) AS latest",
                "$where": where_clause(loc),
                "$group": f"{NAME_COLUMN}, {CODE_COLUMN}",
                "$order": f"{NAME_COLUMN} ASC",
                "$limit": str(max(1, min(limit, 1000))),
            },
        )
        out: list[ItemRef] = []
        for r in rows:
            code = str(r.get(CODE_COLUMN) or "")
            if not _CODE.match(code):
                continue
            name = clean_text(r.get(NAME_COLUMN) or code, 300)
            latest = str(r.get("latest") or "")[:10]
            out.append(
                ItemRef(
                    locator=f"cftc:{loc.report}?code={code.upper()}",
                    title=f"{name} (latest {latest})" if latest else name,
                    media_type="application/json",
                )
            )
        return out
