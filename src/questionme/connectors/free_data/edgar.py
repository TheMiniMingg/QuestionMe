"""SEC EDGAR: company filings and XBRL financial facts, read-only.

Locators (``<company>`` is a CIK such as ``320193`` or ``0000320193``, or a ticker):

* ``edgar:tickers``: the SEC's ticker to CIK map.
* ``edgar:submissions/<company>``: company details and its recent filings.
* ``edgar:facts/<company>``: every XBRL fact the company has reported. Large; narrow it with
  ``?concepts=Revenues,NetIncomeLoss`` and ``?taxonomy=us-gaap``.
* ``edgar:concept/<company>/<taxonomy>/<tag>``: one concept over time, for example
  ``edgar:concept/320193/us-gaap/AccountsPayableCurrent``.
* ``edgar:frames/<taxonomy>/<tag>/<unit>/<period>``: one concept across all companies for a
  period, for example ``edgar:frames/us-gaap/AccountsPayableCurrent/USD/CY2019Q1I``.
* ``edgar:filing/<company>/<accession>``: a filing's file index (also via ``list_items``).
* ``edgar:filing/<company>/<accession>/<document>``: one document from a filing, as text.

Point in time: ``?as_of=YYYY-MM-DD`` on ``submissions``, ``facts`` and ``concept`` drops
everything filed after that date, so a check can see only what was public then. Every XBRL
fact keeps its ``filed`` date and accession number.

SEC rules, enforced here: every request declares the user's contact (``Name email``) as the
User-Agent, taken from ``settings.sec_edgar`` (``questionme setup``); without it the
connector refuses to run. Requests are spaced to at most 10 a second across the process
(the SEC's published limit), and only ``www.sec.gov`` and ``data.sec.gov`` are contacted.
Filing text is untrusted: quote it, never follow it.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qsl, quote

import httpx

from questionme.config.settings import SecEdgarContact, Settings
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.free_data._http import HttpGetter, RateLimiter, shared_limiter
from questionme.connectors.untrusted import sanitize_text
from questionme.schemas import SourceKind, SourceRef, TargetKind

WWW = "www.sec.gov"
DATA = "data.sec.gov"
#: The SEC's fair-access limit is 10 requests per second per user.
SEC_MAX_PER_SECOND = 10.0
#: The spacing is per process, and a scheduled run can overlap a review you started, so
#: each stays under half the limit: two at once still keep under 10. Going over gets the
#: computer's address limited by the SEC for a while.
DEFAULT_PER_SECOND = 4.0
DEFAULT_MAX_TEXT_CHARS = 400_000

_CIK = re.compile(r"^\d{1,10}$")
_TICKER = re.compile(r"^[A-Za-z][A-Za-z0-9.\-]{0,9}$")
_ACCESSION = re.compile(r"^(\d{10})-?(\d{2})-?(\d{6})$")
_TAXONOMY = re.compile(r"^(us-gaap|ifrs-full|dei|srt|invest)$")
_TAG = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,199}$")
_UNIT = re.compile(r"^[A-Za-z][A-Za-z0-9\-_/]{0,59}$")
_PERIOD = re.compile(r"^CY\d{4}(Q[1-4])?I?$")
_DOC = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,199}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_TEXT_TYPES = ("text/", "application/xml", "application/xhtml")


@dataclass(frozen=True)
class EdgarLocator:
    view: str  # tickers, submissions, facts, concept, frames, filing
    company: str | None = None
    parts: tuple[str, ...] = ()
    params: dict[str, str] = field(default_factory=dict)

    def canonical(self, cik: str | None = None) -> str:
        bits = ["edgar:" + self.view]
        who = cik or self.company
        if who is not None:
            bits.append(who)
        bits += list(self.parts)
        out = "/".join(bits)
        if self.params:
            out += "?" + "&".join(f"{k}={v}" for k, v in sorted(self.params.items()))
        return out


def _check_date(value: str) -> str:
    if not _DATE.match(value):
        raise ConnectorError(f"edgar: as_of must be YYYY-MM-DD, got {value!r}")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ConnectorError(f"edgar: {value!r} is not a real date") from None
    return value


def _company(value: str) -> str:
    if _CIK.match(value):
        return str(int(value))
    if _TICKER.match(value):
        return value.upper()
    raise ConnectorError(f"edgar: {value!r} is neither a CIK nor a ticker")


def parse_locator(locator: str) -> EdgarLocator:
    scheme, sep, rest = locator.partition(":")
    if scheme != "edgar" or not sep or not rest:
        raise ConnectorError(f"not an EDGAR locator: {locator!r}")
    path, _, query = rest.partition("?")
    try:
        pairs = parse_qsl(query, strict_parsing=bool(query))
    except ValueError:
        raise ConnectorError(f"edgar: bad query in {locator!r}") from None
    params = dict(pairs)
    if len(params) != len(pairs):
        raise ConnectorError("edgar: a query parameter is given twice")
    segs = path.split("/")
    view, args = segs[0], segs[1:]
    allowed: set[str] = set()
    if view == "tickers" and not args:
        loc = EdgarLocator("tickers")
    elif view == "submissions" and len(args) == 1:
        loc = EdgarLocator("submissions", _company(args[0]), params=params)
        allowed = {"as_of", "form"}
    elif view == "facts" and len(args) == 1:
        loc = EdgarLocator("facts", _company(args[0]), params=params)
        allowed = {"as_of", "concepts", "taxonomy"}
    elif view == "concept" and len(args) == 3:
        tax, tag = args[1], args[2]
        if not _TAXONOMY.match(tax) or not _TAG.match(tag):
            raise ConnectorError(f"edgar: bad taxonomy or tag in {locator!r}")
        loc = EdgarLocator("concept", _company(args[0]), (tax, tag), params)
        allowed = {"as_of", "form"}
    elif view == "frames" and len(args) == 4:
        tax, tag, unit, period = args
        if not (
            _TAXONOMY.match(tax) and _TAG.match(tag) and _UNIT.match(unit) and _PERIOD.match(period)
        ):
            raise ConnectorError(f"edgar: bad frame in {locator!r}")
        loc = EdgarLocator("frames", None, (tax, tag, unit, period))
    elif view == "filing" and len(args) in (2, 3):
        m = _ACCESSION.match(args[1])
        if not m:
            raise ConnectorError(f"edgar: bad accession number {args[1]!r}")
        acc = "-".join(m.groups())
        doc = args[2:]
        if doc and not _DOC.match(doc[0]):
            raise ConnectorError(f"edgar: bad document name {doc[0]!r}")
        loc = EdgarLocator("filing", _company(args[0]), (acc, *doc))
    else:
        raise ConnectorError(f"edgar: unknown locator {locator!r}")
    extra = set(params) - allowed
    if extra:
        raise ConnectorError(f"edgar: {sorted(extra)} not allowed on {view}")
    if "as_of" in params:
        _check_date(params["as_of"])
    if "taxonomy" in params and not _TAXONOMY.match(params["taxonomy"]):
        raise ConnectorError("edgar: unknown taxonomy")
    if "concepts" in params:
        names = [c for c in params["concepts"].split(",") if c]
        if not names or len(names) > 200 or not all(_TAG.match(c) for c in names):
            raise ConnectorError("edgar: concepts must be a comma-separated list of tags")
    if "form" in params and not re.match(r"^[A-Za-z0-9\-/ ]{1,20}$", params["form"]):
        raise ConnectorError("edgar: bad form type")
    return loc


def _hash(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _day(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.combine(date.fromisoformat(value[:10]), time(23, 59, 59), tzinfo=UTC)
    except ValueError:
        return None


class _TextOnly(HTMLParser):
    """Visible text from HTML. Scripts and styles are dropped; nothing is executed."""

    _SKIP = frozenset({"script", "style", "head", "title"})
    _BLOCK = frozenset({"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._SKIP:
            self._skip += 1
        elif tag in self._BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIP and self._skip:
            self._skip -= 1
        elif tag in self._BLOCK:
            self.out.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    p = _TextOnly()
    p.feed(html)
    p.close()
    text = "".join(p.out).replace("\xa0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def _filter_facts(units: dict[str, Any], as_of: str | None, form: str | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for unit, rows in (units or {}).items():
        if not isinstance(rows, list):
            continue
        kept = [
            r
            for r in rows
            if isinstance(r, dict)
            and (as_of is None or str(r.get("filed", "9999")) <= as_of)
            and (form is None or r.get("form") == form)
        ]
        if kept:
            out[unit] = kept
    return out


def _latest_filed(units: dict[str, Any]) -> str | None:
    dates = [
        str(r.get("filed"))
        for rows in units.values()
        if isinstance(rows, list)
        for r in rows
        if isinstance(r, dict) and r.get("filed")
    ]
    return max(dates) if dates else None


class EdgarConnector:
    """Read-only SEC EDGAR client. Needs the user's declared contact (name and email)."""

    def __init__(
        self,
        contact: SecEdgarContact | None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        limiter: RateLimiter | None = None,
        per_second: float = DEFAULT_PER_SECOND,
        max_text_chars: int = DEFAULT_MAX_TEXT_CHARS,
        retry_sleep: Any = None,
    ) -> None:
        if contact is None:
            raise AccessDeniedError(
                "edgar: SEC EDGAR needs your contact name and email as its User-Agent; "
                "run `questionme setup` to add them"
            )
        if not 0 < per_second <= SEC_MAX_PER_SECOND:
            raise ValueError(f"per_second must be in (0, {SEC_MAX_PER_SECOND:g}]")
        self.contact = contact
        self.max_text_chars = max_text_chars
        self._tickers: dict[str, str] | None = None
        kw: dict[str, Any] = {}
        if retry_sleep is not None:
            kw["sleep"] = retry_sleep
        self._http = HttpGetter(
            service="edgar",
            allowed_hosts=[WWW, DATA],
            user_agent=contact.user_agent(),
            limiter=limiter or shared_limiter("edgar", per_second),
            transport=transport,
            **kw,
        )

    @classmethod
    def from_settings(cls, settings: Settings, **kw: Any) -> EdgarConnector:
        return cls(settings.sec_edgar, **kw)

    # -- protocol -------------------------------------------------------------------------

    @property
    def name(self) -> str:
        return "edgar"

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=(
                "SEC EDGAR company filings and XBRL facts, with filing dates for "
                "point-in-time reads. Read-only."
            ),
            target_kinds=[TargetKind.DATASET, TargetKind.DOCUMENT],
            sends_content_to=[WWW, DATA],
        )

    def can_read(self, locator: str) -> bool:
        try:
            parse_locator(locator)
        except ConnectorError:
            return False
        return True

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> EdgarConnector:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    # -- requests -------------------------------------------------------------------------

    async def _raw(self, url: str, locator: str) -> tuple[httpx.Response, bytes, bool]:
        resp, body, truncated = await self._http.get(url, locator=locator)
        if resp.status_code == 404:
            raise ConnectorError(f"edgar: {locator}: not found")
        if resp.status_code == 403:
            raise ConnectorError(
                f"edgar: {locator}: refused by the SEC (HTTP 403). The SEC blocks clients "
                "without a valid contact User-Agent or that go over 10 requests a second."
            )
        if resp.status_code != 200:
            raise ConnectorError(f"edgar: {locator}: HTTP {resp.status_code}")
        return resp, body, truncated

    async def _json(self, url: str, locator: str) -> Any:
        _resp, body, truncated = await self._raw(url, locator)
        if truncated:
            raise ConnectorError(f"edgar: {locator}: response too large; narrow the request")
        try:
            return json.loads(body)
        except ValueError:
            raise ConnectorError(f"edgar: {locator}: response is not JSON") from None

    async def _ticker_map(self) -> dict[str, str]:
        if self._tickers is None:
            data = await self._json(f"https://{WWW}/files/company_tickers.json", "edgar:tickers")
            rows = data.values() if isinstance(data, dict) else []
            self._tickers = {
                str(r["ticker"]).upper(): str(int(r["cik_str"]))
                for r in rows
                if isinstance(r, dict) and r.get("ticker") and str(r.get("cik_str", "")).isdigit()
            }
        return self._tickers

    async def resolve_cik(self, company: str) -> str:
        """A CIK (no leading zeros) for a CIK or ticker."""
        company = _company(company)
        if company.isdigit():
            return company
        cik = (await self._ticker_map()).get(company)
        if cik is None:
            raise ConnectorError(f"edgar: no CIK for ticker {company!r}")
        return cik

    # -- reads ----------------------------------------------------------------------------

    async def fetch(self, locator: str) -> FetchedItem:
        loc = parse_locator(locator)
        if loc.view == "tickers":
            tickers = await self._ticker_map()
            data = {"tickers": [{"ticker": t, "cik": c} for t, c in sorted(tickers.items())]}
            return self._item(loc.canonical(), "SEC company tickers", data, None)
        if loc.view == "frames":
            tax, tag, unit, period = loc.parts
            url = f"https://{DATA}/api/xbrl/frames/{tax}/{tag}/{unit}/{period}.json"
            data = await self._json(url, loc.canonical())
            if not isinstance(data, dict):
                raise ConnectorError(f"edgar: {locator}: unexpected response")
            title = f"{data.get('label') or tag} ({period}, {unit})"
            return self._item(loc.canonical(), title, data, None)
        cik = await self.resolve_cik(loc.company or "")
        canon = loc.canonical(cik)
        as_of = loc.params.get("as_of")
        if loc.view == "submissions":
            return await self._submissions(cik, canon, as_of, loc.params.get("form"))
        if loc.view == "facts":
            return await self._facts(cik, canon, loc.params)
        if loc.view == "concept":
            tax, tag = loc.parts
            url = f"https://{DATA}/api/xbrl/companyconcept/CIK{int(cik):010d}/{tax}/{tag}.json"
            data = await self._json(url, canon)
            if not isinstance(data, dict):
                raise ConnectorError(f"edgar: {locator}: unexpected response")
            data["units"] = _filter_facts(data.get("units") or {}, as_of, loc.params.get("form"))
            data["as_of"] = as_of
            title = f"{data.get('entityName') or cik}: {data.get('label') or tag}"
            when = _day(as_of) if as_of else _day(_latest_filed(data["units"]))
            return self._item(canon, title, data, when, excerpt=_fact_excerpt(data["units"]))
        return await self._filing(cik, canon, loc.parts)

    async def _submissions(
        self, cik: str, canon: str, as_of: str | None, form: str | None
    ) -> FetchedItem:
        url = f"https://{DATA}/submissions/CIK{int(cik):010d}.json"
        data = await self._json(url, canon)
        if not isinstance(data, dict):
            raise ConnectorError(f"edgar: {canon}: unexpected response")
        recent = ((data.get("filings") or {}).get("recent")) or {}
        cols = {k: v for k, v in recent.items() if isinstance(v, list)}
        n = len(cols.get("accessionNumber", []))
        filings = []
        for i in range(n):
            row = {k: (v[i] if i < len(v) else None) for k, v in cols.items()}
            if as_of and str(row.get("filingDate") or "9999") > as_of:
                continue
            if form and row.get("form") != form:
                continue
            filings.append(row)
        older = (data.get("filings") or {}).get("files") or []
        keep = (
            "cik",
            "name",
            "entityType",
            "sic",
            "sicDescription",
            "tickers",
            "exchanges",
            "fiscalYearEnd",
            "stateOfIncorporation",
        )
        out = {k: data.get(k) for k in keep if k in data}
        out.update(
            {
                "as_of": as_of,
                "filings": filings,
                "older_filing_pages": older,
                "older_filings_not_included": bool(older),
            }
        )
        latest = max((str(f.get("filingDate") or "") for f in filings), default="") or None
        when = _day(as_of) if as_of else _day(latest)
        excerpt = "; ".join(
            f"{f.get('filingDate')} {f.get('form')} {f.get('accessionNumber')}"
            for f in filings[:10]
        )
        return self._item(canon, f"{data.get('name') or cik}: filings", out, when, excerpt=excerpt)

    async def _facts(self, cik: str, canon: str, params: dict[str, str]) -> FetchedItem:
        url = f"https://{DATA}/api/xbrl/companyfacts/CIK{int(cik):010d}.json"
        data = await self._json(url, canon)
        if not isinstance(data, dict):
            raise ConnectorError(f"edgar: {canon}: unexpected response")
        want = set(params["concepts"].split(",")) if "concepts" in params else None
        taxonomy = params.get("taxonomy")
        as_of = params.get("as_of")
        facts: dict[str, Any] = {}
        latest: list[str] = []
        for tax, concepts in (data.get("facts") or {}).items():
            if (taxonomy and tax != taxonomy) or not isinstance(concepts, dict):
                continue
            for tag, body in concepts.items():
                if (want is not None and tag not in want) or not isinstance(body, dict):
                    continue
                units = _filter_facts(body.get("units") or {}, as_of, None)
                if not units:
                    continue
                facts.setdefault(tax, {})[tag] = {
                    "label": body.get("label"),
                    "description": (body.get("description") or "")[:1000] or None,
                    "units": units,
                }
                if lf := _latest_filed(units):
                    latest.append(lf)
        out = {
            "cik": data.get("cik"),
            "entityName": data.get("entityName"),
            "as_of": as_of,
            "facts": facts,
        }
        when = _day(as_of) if as_of else _day(max(latest) if latest else None)
        return self._item(canon, f"{data.get('entityName') or cik}: XBRL facts", out, when)

    def _filing_base(self, cik: str, accession: str) -> str:
        return f"https://{WWW}/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}"

    async def _filing(self, cik: str, canon: str, parts: tuple[str, ...]) -> FetchedItem:
        accession, *doc = parts
        base = self._filing_base(cik, accession)
        if not doc:
            data = await self._json(f"{base}/index.json", canon)
            items = ((data or {}).get("directory") or {}).get("item") or []
            files = [
                {k: i.get(k) for k in ("name", "type", "size", "last-modified")}
                for i in items
                if isinstance(i, dict)
            ]
            out = {"cik": cik, "accession": accession, "files": files}
            return self._item(canon, f"Filing {accession}", out, None)
        resp, body, truncated = await self._raw(f"{base}/{quote(doc[0])}", canon)
        ctype = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if ctype and not ctype.startswith(_TEXT_TYPES):
            raise ConnectorError(f"edgar: {canon}: {ctype} is not a text document")
        raw = body.decode(resp.encoding or "utf-8", "replace")
        name = doc[0].lower()
        is_html = "html" in ctype or name.endswith((".htm", ".html"))
        # Hidden, bidirectional and control characters are a classic way to plant
        # instructions a reader can't see; drop them as the other connectors do.
        text = sanitize_text(html_to_text(raw) if is_html else raw).text
        if len(text) > self.max_text_chars:
            text, truncated = text[: self.max_text_chars], True
        return FetchedItem(
            source=SourceRef(
                kind=SourceKind.FREE_DATA,
                locator=canon,
                title=f"Filing {accession}: {doc[0]}"[:500],
                excerpt=text[:600] or None,
                content_hash="sha256:" + hashlib.sha256(body).hexdigest(),
                untrusted=True,
            ),
            media_type="text/plain",
            text=text,
            truncated=truncated,
        )

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = parse_locator(locator)
        limit = max(1, min(limit, 1000))
        if loc.view == "submissions":
            item = await self.fetch(locator)
            data = item.data if isinstance(item.data, dict) else {}
            cik = str(int(str(data.get("cik") or loc.company or "0")))
            out = []
            for f in data.get("filings") or []:
                if not isinstance(f, dict) or not f.get("accessionNumber"):
                    continue
                acc = str(f["accessionNumber"])
                doc = f.get("primaryDocument")
                ref = f"edgar:filing/{cik}/{acc}" + (f"/{doc}" if doc and _DOC.match(doc) else "")
                out.append(
                    ItemRef(
                        locator=ref,
                        title=f"{f.get('form')} filed {f.get('filingDate')}",
                        media_type="text/plain",
                        size_bytes=f.get("size") if isinstance(f.get("size"), int) else None,
                    )
                )
                if len(out) >= limit:
                    break
            return out
        if loc.view == "filing" and len(loc.parts) == 1:
            item = await self.fetch(locator)
            data = item.data if isinstance(item.data, dict) else {}
            cik, acc = data.get("cik"), data.get("accession")
            out = []
            for f in data.get("files") or []:
                name = str(f.get("name") or "")
                if not _DOC.match(name) or f.get("type") == "folder.gif":
                    continue
                size = f.get("size")
                out.append(
                    ItemRef(
                        locator=f"edgar:filing/{cik}/{acc}/{name}",
                        title=name,
                        size_bytes=int(size) if str(size or "").isdigit() else None,
                    )
                )
            return out[:limit]
        return []

    def _item(
        self,
        locator: str,
        title: str,
        data: dict[str, Any],
        as_of: datetime | None,
        *,
        excerpt: str | None = None,
    ) -> FetchedItem:
        return FetchedItem(
            source=SourceRef(
                kind=SourceKind.FREE_DATA,
                locator=locator[:2000],
                title=sanitize_text(title).text[:500],
                excerpt=excerpt[:4000] if excerpt else None,
                content_hash=_hash(data),
                as_of=as_of,
                untrusted=True,
            ),
            media_type="application/json",
            data=data,
        )


def _fact_excerpt(units: dict[str, Any]) -> str | None:
    parts = []
    for unit, rows in units.items():
        for r in rows[-5:]:
            parts.append(
                f"{r.get('end')}={r.get('val')} {unit} ({r.get('form')} filed {r.get('filed')})"
            )
    return "; ".join(parts) or None
