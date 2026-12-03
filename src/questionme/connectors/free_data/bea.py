"""US Bureau of Economic Analysis: GDP, personal income and outlays (PCE), corporate
profits, international transactions, regional and industry accounts, read-only.

Locators:

* ``bea:datasets``: the datasets BEA serves.
* ``bea:NIPA/parameters``: the parameters a dataset takes.
* ``bea:NIPA/values/TableName``: the allowed values of one parameter (here, every NIPA table).
* ``bea:NIPA?TableName=T10101&Frequency=Q&Year=2023,2024``: data. Parameters are passed to
  BEA as given (``Frequency`` ``A``, ``Q`` or ``M``; ``Year`` a list, ``X`` or ``ALL``).

Needs BEA's free 36-character UserID (``BEA_API_KEY`` or ``questionme setup``). It travels
only in the query string BEA asks for; BEA echoes request parameters back, so that block is
dropped before anything is kept. BEA allows 100 requests, 100 MB and 30 errors a minute and
locks a client out for a while past that; the limiter keeps well under the request limit and
a refusal (HTTP 429 or error code 7) is retried after the wait BEA gives.

Rows keep BEA's fields (``TableName``, ``SeriesCode``, ``LineNumber``, ``LineDescription``,
``TimePeriod``, ``CL_UNIT``, ``UNIT_MULT``, ``DataValue``...) and add ``value``: the number in
``DataValue`` (commas dropped), *not* scaled by ``UNIT_MULT`` (a power of ten). NIPA figures
are revised in annual and comprehensive updates and the API serves only the latest vintage.
"""

from __future__ import annotations

import re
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
    clean_text,
    decode_json,
    end_of_day,
    split_locator,
    to_float,
)
from questionme.connectors.free_data._http import RateLimiter, register_secret, scrub
from questionme.schemas import TargetKind

BEA_HOST = "apps.bea.gov"
BEA_URL = f"https://{BEA_HOST}/api/data"
#: BEA allows 100 requests a minute; one a second leaves room for retries.
BEA_PER_SECOND = 1.0
MAX_ROWS = 200_000

DATASETS = frozenset(
    {
        "NIPA",
        "NIUnderlyingDetail",
        "MNE",
        "FixedAssets",
        "ITA",
        "IIP",
        "InputOutput",
        "IntlServTrade",
        "IntlServSTA",
        "GDPbyIndustry",
        "Regional",
        "UnderlyingGDPbyIndustry",
        "APIDatasetMetaData",
    }
)
_DATASETS_LOWER = {d.lower(): d for d in DATASETS}
_PARAM = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,39}$")
_VALUE = re.compile(r"^[A-Za-z0-9,_.\- ]{1,300}$")
_RESERVED = frozenset({"userid", "method", "datasetname", "resultformat", "parametername"})


@dataclass(frozen=True)
class BeaLocator:
    view: str  # datasets, parameters, values, data
    dataset: str | None = None
    parameter: str | None = None
    params: tuple[tuple[str, str], ...] = ()

    def canonical(self) -> str:
        if self.view == "datasets":
            return "bea:datasets"
        if self.view == "parameters":
            return f"bea:{self.dataset}/parameters"
        if self.view == "values":
            return f"bea:{self.dataset}/values/{self.parameter}"
        return canonical(f"bea:{self.dataset}", dict(self.params))


def parse_locator(locator: str) -> BeaLocator:
    _, path, params = split_locator(locator, ("bea",))
    if path == "datasets":
        if params:
            raise ConnectorError("bea: datasets takes no parameters")
        return BeaLocator("datasets")
    segs = path.split("/")
    dataset = _DATASETS_LOWER.get(segs[0].lower())
    if dataset is None:
        raise ConnectorError(f"bea: unknown dataset {segs[0]!r}")
    if len(segs) == 2 and segs[1] == "parameters" and not params:
        return BeaLocator("parameters", dataset)
    if len(segs) == 3 and segs[1] == "values" and not params:
        if not _PARAM.match(segs[2]):
            raise ConnectorError(f"bea: bad parameter name {segs[2]!r}")
        return BeaLocator("values", dataset, segs[2])
    if len(segs) != 1:
        raise ConnectorError("bea: use <dataset>, <dataset>/parameters or <dataset>/values/<p>")
    if not params:
        raise ConnectorError("bea: data needs parameters, for example ?TableName=T10101")
    for k, v in params.items():
        if not _PARAM.match(k) or k.lower() in _RESERVED:
            raise ConnectorError(f"bea: parameter {k!r} is not allowed")
        if not _VALUE.match(v):
            raise ConnectorError(f"bea: bad value for {k}")
    return BeaLocator("data", dataset, params=tuple(sorted(params.items())))


def _error(data: Any) -> dict[str, Any] | None:
    if not isinstance(data, dict):
        return None
    root = data.get("BEAAPI") or {}
    for holder in (root, root.get("Results") or {}):
        err = holder.get("Error") if isinstance(holder, dict) else None
        if isinstance(err, list) and err:
            err = err[0]
        if isinstance(err, dict):
            return err
    return None


class BeaConnector(FreeDataBase):
    """Read-only BEA client. Use ``async with BeaConnector(...) as bea:``."""

    service = "bea"
    hosts = (BEA_HOST,)
    per_second = BEA_PER_SECOND
    description = (
        "US Bureau of Economic Analysis national, industry, regional and international "
        "accounts (GDP, PCE, profits), read-only. Needs the free BEA UserID."
    )

    def __init__(
        self,
        api_key: str | SecretStr | None = None,
        *,
        secrets: SecretStore | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        limiter: RateLimiter | None = None,
        retry_sleep: Any = None,
    ) -> None:
        super().__init__(transport=transport, limiter=limiter, retry_sleep=retry_sleep)
        if api_key is None:
            found = (secrets or SecretStore()).get(SecretName.BEA_API_KEY)
            api_key = found.value if found is not None else None
        key = api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        self._key = (key or "").strip()
        if self._key:
            register_secret(self._key)
            self._secret_values.append(self._key)

    @property
    def configured(self) -> bool:
        return bool(self._key)

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DATASET],
            sends_content_to=list(self.hosts),
        )

    def parse(self, locator: str) -> BeaLocator:
        return parse_locator(locator)

    async def _call(self, canon: str, **params: str) -> dict[str, Any]:
        if not self._key:
            raise AccessDeniedError(
                "bea: no UserID (set BEA_API_KEY or run `questionme setup`; it is free)"
            )
        query = {"UserID": self._key, "ResultFormat": "JSON", **params}
        for attempt in range(2):
            resp, body, cut = await self._http.get(BEA_URL, locator=canon, params=query)
            if cut:
                raise ConnectorError(f"bea: {canon}: response too large")
            data = decode_json("bea", canon, resp, body)
            err = _error(data)
            if err is not None and str(err.get("APIErrorCode")) == "7" and attempt == 0:
                await self._http._sleep(min(60.0, self._http.max_wait_s))
                continue
            if err is not None:
                code = clean_text(err.get("APIErrorCode") or "?", 10)
                desc = clean_text(err.get("APIErrorDescription") or "error", 300)
                raise ConnectorError(scrub(f"bea: {canon}: error {code}: {desc}"))
            if resp.status_code != 200 or not isinstance(data, dict):
                raise ConnectorError(f"bea: {canon}: HTTP {resp.status_code}")
            root = data.get("BEAAPI")
            if not isinstance(root, dict):
                raise ConnectorError(f"bea: {canon}: unexpected response")
            results = root.get("Results")
            if isinstance(results, list):
                results = results[0] if results else {}
            # Drop root["Request"]: it echoes every parameter, the UserID included.
            return results if isinstance(results, dict) else {}
        raise ConnectorError(
            f"bea: {canon}: BEA is still throttling this client; try again in a few minutes"
        )

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        canon = loc.canonical()
        if loc.view == "datasets":
            res = await self._call(canon, method="GetDataSetList")
            sets = [
                {
                    "name": clean_text(d.get("DatasetName") or "", 60),
                    "description": clean_text(d.get("DatasetDescription") or "", 300),
                }
                for d in _list(res.get("Dataset"))
            ]
            return self._item(canon, "BEA datasets", {"datasets": sets}, as_of=None)
        if loc.view == "parameters":
            res = await self._call(canon, method="GetParameterList", DatasetName=loc.dataset or "")
            params = [
                {str(k): clean_text(v, 500) for k, v in p.items()}
                for p in _list(res.get("Parameter"))
            ]
            return self._item(
                canon, f"BEA {loc.dataset} parameters", {"parameters": params}, as_of=None
            )
        if loc.view == "values":
            res = await self._call(
                canon,
                method="GetParameterValues",
                DatasetName=loc.dataset or "",
                ParameterName=loc.parameter or "",
            )
            values = [
                {str(k): clean_text(v, 500) for k, v in p.items()}
                for p in _list(res.get("ParamValue"))
            ]
            return self._item(
                canon,
                f"BEA {loc.dataset} values of {loc.parameter}",
                {"values": values},
                as_of=None,
            )
        res = await self._call(
            canon, method="GetData", DatasetName=loc.dataset or "", **dict(loc.params)
        )
        raw = _list(res.get("Data"))
        rows: list[dict[str, Any]] = []
        for r in raw[:MAX_ROWS]:
            row: dict[str, Any] = {
                str(k): clean_text(v, 300) for k, v in r.items() if v is not None
            }
            row["value"] = to_float(r.get("DataValue"))
            rows.append(row)
        notes = [
            {
                "ref": clean_text(n.get("NoteRef") or "", 40),
                "text": clean_text(n.get("NoteText") or "", 1000),
            }
            for n in _list(res.get("Notes"))
        ]
        out: dict[str, Any] = {
            "dataset": loc.dataset,
            "query": dict(loc.params),
            "statistic": clean_text(res.get("Statistic") or "", 300),
            "unit": clean_text(res.get("UnitOfMeasure") or "", 300),
            "table": clean_text(res.get("PublicTable") or "", 300),
            "produced_at": clean_text(res.get("UTCProductionTime") or "", 40),
            "rows": rows,
            "notes": notes[:50],
            "revisions": "latest vintage only; BEA revises in annual and comprehensive updates",
        }
        periods = sorted({str(r.get("TimePeriod")) for r in rows if r.get("TimePeriod")})
        excerpt = f"{len(rows)} rows" + (
            f", periods {periods[0]} to {periods[-1]}" if periods else ""
        )
        produced = out["produced_at"]
        return self._item(
            canon,
            out["table"] or f"BEA {loc.dataset}",
            out,
            as_of=end_of_day(produced) if produced else None,
            truncated=len(raw) > MAX_ROWS,
            excerpt=excerpt,
        )

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = parse_locator(locator)
        if loc.view == "datasets":
            item = await self.fetch(locator)
            sets = (item.data or {}).get("datasets") if isinstance(item.data, dict) else None
            return [
                ItemRef(locator=f"bea:{d['name']}/parameters", title=d["description"] or d["name"])
                for d in sets or []
                if isinstance(d, dict) and d.get("name") in DATASETS
            ][: max(1, limit)]
        return []


def _list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [v for v in value if isinstance(v, dict)]
    return []
