"""OFX, QFX and QBO investment statements (the Quicken and Money download format).

Most US brokers offer one under a "Download for Quicken" or "Export to Quicken" link. Both
OFX 1.x (SGML, where most tags are never closed) and OFX 2.x (XML) are read by one small
tokenizer that never resolves entities or external references. Trades come from the
statement's ``INVTRANLIST``: ``BUYSTOCK``, ``SELLSTOCK``, ``BUYOPT``, ``SELLOPT``, ``BUYMF``,
``SELLMF``, ``BUYOTHER``, ``SELLOTHER`` and ``CLOSUREOPT`` (an option exercised, assigned or
expired). Each trade's security is looked up in the ``SECLIST`` by its CUSIP or other id.
Times carry their own offset (``20261202113205.000[-5:EST]``).
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from decimal import Decimal

from questionme.brokers.importers.base import (
    FillBuilder,
    Importer,
    ImportFormatError,
    ImportOptions,
    ImportResult,
    Sample,
    decode,
)
from questionme.brokers.parsing import (
    ParseError,
    option_from_text,
    parse_datetime,
    parse_day,
    stock,
    to_decimal,
)
from questionme.brokers.schema import AssetClass, Effect, FillEvent, Instrument, OptionRight, Side
from questionme.i18n import N_

_TOKEN = re.compile(r"<(/?)([A-Za-z0-9.]+)>([^<]*)")


@dataclass
class Node:
    tag: str
    text: str = ""
    children: list[Node] = field(default_factory=list)

    def child(self, tag: str) -> Node | None:
        return next((c for c in self.children if c.tag == tag), None)

    def text_of(self, *path: str) -> str | None:
        node: Node | None = self
        for tag in path:
            node = node.child(tag) if node else None
        return node.text if node and node.text else None

    def walk(self, tag: str) -> list[Node]:
        out: list[Node] = []
        stack: list[Node] = [self]
        while stack:
            n = stack.pop()
            if n.tag == tag:
                out.append(n)
            stack.extend(reversed(n.children))
        return out


def parse_tree(text: str) -> Node:
    """OFX 1.x SGML or 2.x XML as a tree (entities are unescaped as text, never resolved)."""
    start = text.upper().find("<OFX>")
    if start < 0:
        raise ImportFormatError("no <OFX> element")
    if "<!ENTITY" in text.upper() or "<!DOCTYPE" in text.upper():
        raise ImportFormatError("an OFX file with a DTD or entities is refused")
    root = Node("ROOT")
    stack = [root]
    for m in _TOKEN.finditer(text[start:]):
        closing, tag, value = m.group(1), m.group(2).upper(), html.unescape(m.group(3)).strip()
        if closing:
            for i in range(len(stack) - 1, 0, -1):
                if stack[i].tag == tag:
                    del stack[i:]
                    break
            continue
        node = Node(tag, value)
        stack[-1].children.append(node)
        if not value:
            stack.append(node)
    return root


@dataclass
class _Security:
    kind: str
    ticker: str | None
    name: str | None
    right: str | None = None
    strike: Decimal | None = None
    expiry: str | None = None
    multiplier: Decimal | None = None
    underlying: tuple[str, str] | None = None


def _secid(node: Node | None) -> tuple[str, str] | None:
    if node is None:
        return None
    uid = node.text_of("UNIQUEID")
    kind = node.text_of("UNIQUEIDTYPE") or ""
    return (kind.upper(), uid) if uid else None


def _securities(root: Node) -> dict[tuple[str, str], _Security]:
    out: dict[tuple[str, str], _Security] = {}
    for kind_tag, kind in (
        ("STOCKINFO", "stock"),
        ("OPTINFO", "option"),
        ("MFINFO", "fund"),
        ("OTHERINFO", "other"),
        ("DEBTINFO", "other"),
    ):
        for info in root.walk(kind_tag):
            secinfo = info.child("SECINFO")
            key = _secid(secinfo.child("SECID") if secinfo else None)
            if key is None or secinfo is None:
                continue
            sec = _Security(kind, secinfo.text_of("TICKER"), secinfo.text_of("SECNAME"))
            if kind == "option":
                sec.right = info.text_of("OPTTYPE")
                sec.strike = to_decimal(info.text_of("STRIKEPRICE"))
                sec.expiry = info.text_of("DTEXPIRE")
                sec.multiplier = to_decimal(info.text_of("SHPERCTRCT"))
                sec.underlying = _secid(info.child("SECID"))
            out[key] = sec
    return out


def _instrument(sec: _Security, secs: dict[tuple[str, str], _Security]) -> Instrument | None:
    if sec.kind == "option":
        under = secs.get(sec.underlying) if sec.underlying else None
        expiry = parse_day((sec.expiry or "")[:8])
        if under and under.ticker and sec.right and sec.strike and expiry:
            return Instrument(
                asset_class=AssetClass.OPTION,
                symbol=under.ticker,
                right=OptionRight.CALL if sec.right.upper().startswith("C") else OptionRight.PUT,
                strike=sec.strike,
                expiry=expiry,
                multiplier=sec.multiplier or Decimal(100),
            )
        for text in (sec.ticker, sec.name):
            found = option_from_text(text or "", sec.multiplier)
            if found is not None:
                return found
        return None
    asset = {"stock": AssetClass.STOCK, "fund": AssetClass.FUND}.get(sec.kind, AssetClass.OTHER)
    return stock(sec.ticker or "", asset) if sec.ticker else None


_TRADES = {
    "BUYSTOCK": (Side.BUY, "INVBUY", "BUYTYPE"),
    "SELLSTOCK": (Side.SELL, "INVSELL", "SELLTYPE"),
    "BUYOPT": (Side.BUY, "INVBUY", "OPTBUYTYPE"),
    "SELLOPT": (Side.SELL, "INVSELL", "OPTSELLTYPE"),
    "BUYMF": (Side.BUY, "INVBUY", "BUYTYPE"),
    "SELLMF": (Side.SELL, "INVSELL", "SELLTYPE"),
    "BUYOTHER": (Side.BUY, "INVBUY", None),
    "SELLOTHER": (Side.SELL, "INVSELL", None),
    "BUYDEBT": (Side.BUY, "INVBUY", None),
    "SELLDEBT": (Side.SELL, "INVSELL", None),
}
_EFFECTS = {
    "BUYTOOPEN": Effect.OPEN,
    "SELLTOOPEN": Effect.OPEN,
    "SELLSHORT": Effect.OPEN,
    "BUYTOCLOSE": Effect.CLOSE,
    "SELLTOCLOSE": Effect.CLOSE,
    "BUYTOCOVER": Effect.CLOSE,
}
_CLOSURES = {
    "EXPIRE": FillEvent.EXPIRATION,
    "ASSIGN": FillEvent.ASSIGNMENT,
    "EXERCISE": FillEvent.EXERCISE,
}
_OTHER_TRANSACTIONS = (
    "INCOME",
    "REINVEST",
    "TRANSFER",
    "INVBANKTRAN",
    "INVEXPENSE",
    "MARGININTEREST",
    "RETOFCAP",
    "SPLIT",
    "JRNLFUND",
    "JRNLSEC",
)


class OfxStatement(Importer):
    name = "ofx"
    broker = "ofx"
    title = N_("OFX / QFX / QBO investment statement (most US brokers)")
    how_to_export = N_(
        "Look for 'Download for Quicken', 'Export to Quicken' or 'OFX' on your broker's "
        "history page and save the .ofx or .qfx file."
    )
    verified = N_("The OFX 2.x specification's investment transaction and security list elements.")
    suffixes = (".ofx", ".qfx", ".qbo")

    def sniff(self, sample: Sample) -> int:
        head = sample.text[:4096].upper()
        if "OFXHEADER" in head or "<OFX>" in head:
            return 95 if "INVSTMT" in sample.text.upper() or sample.suffix in self.suffixes else 70
        return 0

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        root = parse_tree(decode(data))
        secs = _securities(root)
        out = FillBuilder(self, name=name, data=data, options=options)
        # Shares an assignment or exercise delivered: CLOSUREOPT names their transaction in
        # RELFITID, so that BUYSTOCK or SELLSTOCK is the event, not a trade decision.
        delivered: dict[str, FillEvent] = {}
        for tx in root.walk("CLOSUREOPT"):
            event = _CLOSURES.get((tx.text_of("OPTACTION") or "").upper())
            rel = tx.text_of("RELFITID")
            if rel and (event is FillEvent.ASSIGNMENT or event is FillEvent.EXERCISE):
                delivered[rel] = event
        n = 0
        for tranlist in root.walk("INVTRANLIST"):
            account = None
            for stmt in root.walk("INVSTMTRS"):
                if tranlist in stmt.walk("INVTRANLIST"):
                    account = stmt.text_of("INVACCTFROM", "ACCTID")
            for tx in tranlist.children:
                if tx.tag in ("DTSTART", "DTEND"):
                    continue
                n += 1
                try:
                    if tx.tag in _TRADES:
                        self._trade(out, tx, secs, account, n, options, delivered)
                    elif tx.tag == "CLOSUREOPT":
                        self._closure(out, tx, secs, account, n, options)
                    else:
                        out.ignore()
                except (ParseError, ValueError) as exc:
                    out.skip(n, f"{tx.tag}: {exc}")
        if n == 0:
            out.result.warnings.append("the statement has no investment transactions")
        return out.done()

    def _security(self, node: Node, secs: dict[tuple[str, str], _Security]) -> Instrument:
        key = _secid(node.child("SECID"))
        sec = secs.get(key) if key else None
        if sec is None:
            raise ParseError("its security is not in the statement's security list")
        instrument = _instrument(sec, secs)
        if instrument is None:
            raise ParseError(f"cannot read the security {(sec.ticker or sec.name or '')[:40]!r}")
        return instrument

    def _trade(
        self,
        out: FillBuilder,
        tx: Node,
        secs: dict[tuple[str, str], _Security],
        account: str | None,
        n: int,
        options: ImportOptions,
        delivered: dict[str, FillEvent] | None = None,
    ) -> None:
        side, inner_tag, type_tag = _TRADES[tx.tag]
        inner = tx.child(inner_tag)
        if inner is None:
            raise ParseError(f"no {inner_tag}")
        instrument = self._security(inner, secs)
        units = to_decimal(inner.text_of("UNITS"))
        if units is None or units == 0:
            raise ParseError("no units")
        when = inner.text_of("INVTRAN", "DTTRADE")
        if not when:
            raise ParseError("no trade date")
        executed_at, known = parse_datetime(when, options.tz)
        effect = (
            _EFFECTS.get((tx.text_of(type_tag) or "").upper(), Effect.UNKNOWN)
            if type_tag
            else Effect.UNKNOWN
        )
        fees = [to_decimal(inner.text_of("COMMISSION")), to_decimal(inner.text_of("FEES"))]
        fitid = inner.text_of("INVTRAN", "FITID")
        event = (delivered or {}).get(fitid or "", FillEvent.TRADE)
        if instrument.is_option:
            event = FillEvent.TRADE
        out.add(
            row=n,
            instrument=instrument,
            side=side,
            quantity=abs(units),
            price=to_decimal(inner.text_of("UNITPRICE")),
            executed_at=executed_at,
            time_known=known,
            effect=effect,
            event=event,
            fees=sum((abs(f) for f in fees if f is not None), Decimal(0)) or None,
            account=account,
            broker_ref=fitid,
        )

    def _closure(
        self,
        out: FillBuilder,
        tx: Node,
        secs: dict[tuple[str, str], _Security],
        account: str | None,
        n: int,
        options: ImportOptions,
    ) -> None:
        instrument = self._security(tx, secs)
        action = (tx.text_of("OPTACTION") or "").upper()
        event = _CLOSURES.get(action)
        if event is None:
            raise ParseError(f"unknown option action {action[:20]!r}")
        units = to_decimal(tx.text_of("UNITS"))
        when = tx.text_of("INVTRAN", "DTTRADE")
        if units is None or units == 0 or not when:
            raise ParseError("no units or date")
        executed_at, known = parse_datetime(when, options.tz)
        out.add(
            row=n,
            instrument=instrument,
            side=Side.SELL if units < 0 else Side.BUY,
            quantity=abs(units),
            price=None,
            executed_at=executed_at,
            time_known=known,
            effect=Effect.CLOSE,
            event=event,
            account=account,
            broker_ref=tx.text_of("INVTRAN", "FITID"),
        )
