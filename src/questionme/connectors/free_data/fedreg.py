"""The Federal Register: proposed and final rules, notices and presidential documents from
every US agency (SEC, CFTC, Treasury, the Fed...), read-only. No key.

Locators:

* ``fedreg:search?term=short+sale&agency=securities-and-exchange-commission&type=RULE``:
  documents matching the filters, newest first. Filters: ``term`` (full text), ``agency``
  (an agency slug; several separated by commas), ``type`` (``RULE``, ``PRORULE``,
  ``NOTICE``, ``PRESDOCU``; several separated by commas), ``start`` and ``end``
  (publication dates, YYYY-MM-DD), ``order`` (``newest``, ``oldest``, ``relevance``) and
  ``limit`` (at most 2000, the most the API pages through).
* ``fedreg:doc/2024-12345``: one document's details (dates, agencies, CFR parts, docket,
  comment deadline, effective date).
* ``fedreg:doc/2024-12345/text``: the document's full text, as plain text.
* ``fedreg:agencies``: every agency with its slug.

A rule's ``publication_date`` is when it became public; ``effective_on`` is when it takes
effect and ``comments_close_on`` when comments are due. Document text is untrusted: it is
quoted, never followed.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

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
)
from questionme.schemas import TargetKind

FR_HOST = "www.federalregister.gov"
FR_BASE = f"https://{FR_HOST}/api/v1"
MAX_RESULTS = 2000
PER_PAGE = 1000
MAX_TEXT_CHARS = 400_000

TYPES = frozenset({"RULE", "PRORULE", "NOTICE", "PRESDOCU"})
ORDERS = frozenset({"newest", "oldest", "relevance"})
SEARCH_FIELDS = (
    "document_number",
    "title",
    "type",
    "abstract",
    "publication_date",
    "effective_on",
    "comments_close_on",
    "agencies",
    "docket_ids",
    "regulation_id_numbers",
    "cfr_references",
    "html_url",
)
DOC_FIELDS = (
    *SEARCH_FIELDS,
    "action",
    "dates",
    "citation",
    "signing_date",
    "significant",
    "raw_text_url",
    "page_length",
)

_DOCNUM = re.compile(r"^[A-Z0-9]{1,4}-?[0-9]{1,8}$")
_SLUG = re.compile(r"^[a-z0-9][a-z0-9\-]{0,99}$")
_TERM = re.compile(r"^[^\x00-\x1f<>{}]{1,200}$")


@dataclass(frozen=True)
class FedRegLocator:
    view: str  # search, doc, text, agencies
    document: str | None = None
    params: tuple[tuple[str, str], ...] = ()

    def canonical(self) -> str:
        if self.view == "agencies":
            return "fedreg:agencies"
        if self.view in ("doc", "text"):
            return f"fedreg:doc/{self.document}" + ("/text" if self.view == "text" else "")
        return canonical("fedreg:search", dict(self.params))


def parse_locator(locator: str) -> FedRegLocator:
    _, path, params = split_locator(locator, ("fedreg",))
    if path == "agencies":
        check_params("fedreg", params, ())
        return FedRegLocator("agencies")
    if path.startswith("doc/"):
        check_params("fedreg", params, ())
        segs = path.split("/")
        if len(segs) not in (2, 3) or (len(segs) == 3 and segs[2] != "text"):
            raise ConnectorError("fedreg: use doc/<number> or doc/<number>/text")
        number = segs[1].upper()
        if not _DOCNUM.match(number):
            raise ConnectorError(f"fedreg: bad document number {segs[1]!r}")
        return FedRegLocator("text" if len(segs) == 3 else "doc", number)
    if path != "search":
        raise ConnectorError("fedreg: use search?..., doc/<number> or agencies")
    check_params("fedreg", params, ("term", "agency", "type", "start", "end", "order", "limit"))
    if not params.keys() & {"term", "agency", "type", "start", "end"}:
        raise ConnectorError("fedreg: search needs at least one filter")
    if "term" in params and not _TERM.match(params["term"]):
        raise ConnectorError("fedreg: bad search term")
    if "agency" in params:
        slugs = params["agency"].split(",")
        if len(slugs) > 10 or not all(_SLUG.match(s) for s in slugs):
            raise ConnectorError("fedreg: agency takes up to ten agency slugs")
    if "type" in params:
        types = params["type"].upper().split(",")
        if not set(types) <= TYPES:
            raise ConnectorError(f"fedreg: type is one or more of {', '.join(sorted(TYPES))}")
        params["type"] = ",".join(types)
    for k in ("start", "end"):
        if k in params:
            check_date("fedreg", params[k], k)
    if params.get("order", "newest") not in ORDERS:
        raise ConnectorError(f"fedreg: order is one of {', '.join(sorted(ORDERS))}")
    check_limit("fedreg", params.get("limit"), 200, MAX_RESULTS)
    return FedRegLocator("search", params=tuple(sorted(params.items())))


def search_query(loc: FedRegLocator, *, page: int, per_page: int) -> list[tuple[str, str]]:
    p = dict(loc.params)
    q: list[tuple[str, str]] = [
        ("per_page", str(per_page)),
        ("page", str(page)),
        ("order", p.get("order", "newest")),
    ]
    q += [("fields[]", f) for f in SEARCH_FIELDS]
    if "term" in p:
        q.append(("conditions[term]", p["term"]))
    for slug in p.get("agency", "").split(","):
        if slug:
            q.append(("conditions[agencies][]", slug))
    for t in p.get("type", "").split(","):
        if t:
            q.append(("conditions[type][]", t))
    if "start" in p:
        q.append(("conditions[publication_date][gte]", p["start"]))
    if "end" in p:
        q.append(("conditions[publication_date][lte]", p["end"]))
    return q


def _doc(d: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for f in fields:
        v = d.get(f)
        if v is None:
            continue
        if f == "agencies" and isinstance(v, list):
            out[f] = [
                {
                    "name": clean_text(a.get("name") or a.get("raw_name") or "", 200),
                    "slug": clean_text(a.get("slug") or "", 100),
                }
                for a in v
                if isinstance(a, dict)
            ]
        elif f == "cfr_references" and isinstance(v, list):
            out[f] = [
                {"title": r.get("title"), "part": r.get("part")} for r in v if isinstance(r, dict)
            ]
        elif isinstance(v, list):
            out[f] = [clean_text(x, 200) for x in v if isinstance(x, str | int)]
        elif isinstance(v, str):
            out[f] = clean_text(v, 4000 if f in ("abstract", "dates", "action") else 500)
        elif isinstance(v, int | float | bool):
            out[f] = v
    return out


class FederalRegisterConnector(FreeDataBase):
    """Read-only Federal Register client. Use ``async with FederalRegisterConnector() as fr:``."""

    service = "fedreg"
    hosts = (FR_HOST,)
    per_second = 2.0
    description = (
        "The Federal Register: proposed and final rules, notices and presidential documents "
        "from US agencies, read-only. No key."
    )

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=self.description,
            target_kinds=[TargetKind.DOCUMENT, TargetKind.DATASET],
            sends_content_to=list(self.hosts),
        )

    def parse(self, locator: str) -> FedRegLocator:
        return parse_locator(locator)

    async def _json(self, url: str, canon: str, params: Any = None) -> Any:
        resp, body, cut = await self._http.get(url, locator=canon, params=params)
        if cut:
            raise ConnectorError(f"fedreg: {canon}: response too large")
        if resp.status_code == 404:
            raise ConnectorError(f"fedreg: {canon}: not found")
        if resp.status_code != 200:
            detail = ""
            try:
                data = json.loads(body)
            except ValueError:
                data = None
            if isinstance(data, dict):
                errs = data.get("errors") or data.get("message")
                if errs:
                    detail = ": " + clean_text(errs, 300)
            raise ConnectorError(f"fedreg: {canon}: HTTP {resp.status_code}{detail}")
        return decode_json("fedreg", canon, resp, body)

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        canon = loc.canonical()
        if loc.view == "agencies":
            data = await self._json(f"{FR_BASE}/agencies", canon)
            agencies = [
                {
                    "name": clean_text(a.get("name") or "", 200),
                    "short_name": clean_text(a.get("short_name") or "", 40),
                    "slug": clean_text(a.get("slug") or "", 100),
                    "parent_id": a.get("parent_id"),
                    "id": a.get("id"),
                }
                for a in (data if isinstance(data, list) else [])
                if isinstance(a, dict)
            ]
            return self._item(
                canon, "Federal Register agencies", {"agencies": agencies}, as_of=None
            )
        if loc.view in ("doc", "text"):
            data = await self._json(
                f"{FR_BASE}/documents/{loc.document}.json",
                canon,
                [("fields[]", f) for f in DOC_FIELDS],
            )
            if not isinstance(data, dict):
                raise ConnectorError(f"fedreg: {canon}: unexpected response")
            doc = _doc(data, DOC_FIELDS)
            as_of = end_of_day(doc.get("publication_date"))
            title = str(doc.get("title") or loc.document)
            if loc.view == "doc":
                excerpt = str(doc.get("abstract") or doc.get("action") or "")[:1000] or None
                return self._item(canon, title, {"document": doc}, as_of=as_of, excerpt=excerpt)
            return await self._text(canon, title, doc, as_of)
        return await self._search(loc, canon)

    async def _text(self, canon: str, title: str, doc: dict[str, Any], as_of: Any) -> FetchedItem:
        url = doc.get("raw_text_url")
        if not isinstance(url, str) or (urlsplit(url).hostname or "").lower() != FR_HOST:
            raise ConnectorError(f"fedreg: {canon}: no full text on {FR_HOST}")
        resp, body, cut = await self._http.get(url, locator=canon)
        if resp.status_code != 200:
            raise ConnectorError(f"fedreg: {canon}: HTTP {resp.status_code}")
        text = clean_text(body.decode("utf-8", "replace"), MAX_TEXT_CHARS)
        meta = {k: v for k, v in doc.items() if k != "raw_text_url"}
        return self._item(
            canon,
            title,
            {"document": meta},
            as_of=as_of,
            truncated=cut or len(text) >= MAX_TEXT_CHARS,
            excerpt=text[:1000],
            text=text,
            media_type="text/plain",
        )

    async def _search(self, loc: FedRegLocator, canon: str) -> FetchedItem:
        want = int(dict(loc.params).get("limit", 200))
        per_page = min(PER_PAGE, want)
        results: list[dict[str, Any]] = []
        count = 0
        page = 1
        while len(results) < want:
            data = await self._json(
                f"{FR_BASE}/documents.json", canon, search_query(loc, page=page, per_page=per_page)
            )
            if not isinstance(data, dict):
                raise ConnectorError(f"fedreg: {canon}: unexpected response")
            count = int(data.get("count") or 0)
            batch = [r for r in data.get("results") or [] if isinstance(r, dict)]
            results += [_doc(r, SEARCH_FIELDS) for r in batch]
            pages = int(data.get("total_pages") or 1)
            if not batch or page >= pages or len(results) >= MAX_RESULTS:
                break
            page += 1
        results = results[:want]
        dates = sorted(str(r["publication_date"]) for r in results if r.get("publication_date"))
        out = {"query": dict(loc.params), "count": count, "results": results}
        excerpt = "; ".join(
            f"{r.get('publication_date')} {r.get('type')}: {r.get('title')}" for r in results[:5]
        )
        return self._item(
            canon,
            "Federal Register search",
            out,
            as_of=end_of_day(dates[-1]) if dates else None,
            truncated=count > len(results),
            excerpt=excerpt or None,
        )

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = parse_locator(locator)
        if loc.view != "search":
            return []
        capped = dict(loc.params) | {"limit": str(max(1, min(limit, MAX_RESULTS)))}
        item = await self._search(
            FedRegLocator("search", params=tuple(sorted(capped.items()))), loc.canonical()
        )
        rows = (item.data or {}).get("results") if isinstance(item.data, dict) else None
        out: list[ItemRef] = []
        for r in rows or []:
            num = str(r.get("document_number") or "")
            if _DOCNUM.match(num):
                out.append(
                    ItemRef(
                        locator=f"fedreg:doc/{num}",
                        title=f"{r.get('publication_date')} {r.get('title')}"[:400],
                    )
                )
        return out
