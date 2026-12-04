"""Numbers, dates and option contracts as brokers write them.

Every helper returns ``None`` (or raises :class:`ParseError` with a reason a person can act
on) rather than guessing: a fill whose price or time cannot be read is reported as a skipped
row, never filled in.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from questionme.brokers.schema import AssetClass, Instrument, OptionRight

DEFAULT_TZ = "America/New_York"
"""US brokers write times in US Eastern time unless they say otherwise."""


class ParseError(ValueError):
    pass


# --------------------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------------------

_EMPTY = frozenset({"", "-", "--", "—", "n/a", "na", "null", "none", "nan"})


def to_decimal(value: object) -> Decimal | None:
    """``"$1,234.56"`` -> ``1234.56``; ``"(12.00)"`` and ``"-$5"`` are negative; blank,
    ``--`` and ``N/A`` are ``None``. Webull's ``@1.65`` limit prices read as ``1.65``."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ParseError(f"{value!r} is not a number")
    if isinstance(value, int | Decimal):
        return Decimal(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return Decimal(str(value))
    text = str(value).strip().replace("\u2212", "-").replace("\xa0", "")
    if text.lower() in _EMPTY:
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative, text = True, text[1:-1].strip()
    text = text.lstrip("@").strip()
    if text.startswith("-"):
        negative, text = not negative, text[1:].strip()
    elif text.startswith("+"):
        text = text[1:].strip()
    text = text.replace("$", "").replace(",", "").replace("USD", "").strip()
    if text.endswith("%"):
        text = text[:-1]
    if text.upper().endswith(("S", "L")) and text[:-1].replace(".", "", 1).isdigit():
        text = text[:-1]  # Robinhood writes some quantities as "1S"
    try:
        number = Decimal(text)
    except InvalidOperation:
        raise ParseError(f"{str(value)[:40]!r} is not a number") from None
    if not number.is_finite():
        raise ParseError(f"{str(value)[:40]!r} is not a finite number")
    return -number if negative else number


# --------------------------------------------------------------------------------------
# Times
# --------------------------------------------------------------------------------------

_TZ_ABBREVIATIONS = {
    "ET": "America/New_York",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "CT": "America/Chicago",
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "MT": "America/Denver",
    "MST": "America/Denver",
    "MDT": "America/Denver",
    "PT": "America/Los_Angeles",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "UTC": "UTC",
    "GMT": "UTC",
    "Z": "UTC",
    "HKT": "Asia/Hong_Kong",
    "SGT": "Asia/Singapore",
    "JST": "Asia/Tokyo",
    "BST": "Europe/London",
}


def zone(name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(name or DEFAULT_TZ)
    except (ZoneInfoNotFoundError, ValueError):
        raise ParseError(f"unknown time zone {name!r}") from None


_DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%m/%d/%y",
    "%Y%m%d",
    "%d-%b-%Y",
    "%d-%b-%y",
    "%d %b %Y",
    "%b %d, %Y",
    "%b %d %Y",
    "%Y/%m/%d",
)
_TIME_FORMATS = ("%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p", "%H%M%S", "%H:%M:%S.%f")
_EPOCH = re.compile(r"^\d{10}(?:\d{3})?(?:\.\d+)?$")
_OFX_TIME = re.compile(
    r"^(?P<d>\d{8})(?P<t>\d{4,6})?(?:\.\d+)?(?:\[(?P<off>[+-]?\d{1,2}(?:\.\d+)?)(?::(?P<tz>[A-Za-z]+))?\])?$"
)


def _parse_date(text: str, day_first: bool = False) -> date | None:
    formats = (
        tuple(f.replace("%m/%d", "%d/%m") for f in _DATE_FORMATS) if day_first else _DATE_FORMATS
    )
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _parse_time(text: str) -> time | None:
    for fmt in _TIME_FORMATS:
        try:
            return datetime.strptime(text.upper(), fmt).time()
        except ValueError:
            continue
    return None


def parse_datetime(
    value: object, tz: str | None = None, *, day_first: bool = False
) -> tuple[datetime, bool]:
    """A broker's timestamp as an aware datetime, and whether it had a time of day.

    Reads ISO 8601 (with ``Z`` or an offset), ``MM/DD/YYYY [HH:MM[:SS] [AM|PM]] [EST]``,
    IBKR's Flex forms (``YYYYMMDD;HHMMSS``, ``MM/dd/yyyy;HH:mm:ss``, ``dd-MMM-yy HHmmss`` and
    the rest; ``day_first`` reads slash dates as day/month), OFX's
    ``YYYYMMDDHHMMSS[.xxx][-5:EST]``, epoch seconds or milliseconds, and Schwab's
    ``MM/DD/YYYY as of MM/DD/YYYY`` (the "as of" date, when the trade took effect; the first
    date is when it was posted). A time without a zone is read in ``tz`` (US Eastern by
    default). A date without a time is that day's start, with ``time_known`` False.
    """
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=zone(tz))
        return dt, True
    if isinstance(value, int | float) and not isinstance(value, bool):
        value = str(value)
    if not isinstance(value, str) or not value.strip():
        raise ParseError("no date")
    text = " ".join(value.strip().split())
    text = re.split(r"\s+as of\s+", text, flags=re.IGNORECASE)[-1]
    if _EPOCH.match(text):
        seconds = float(text) / (1000 if len(text.split(".")[0]) == 13 else 1)
        return datetime.fromtimestamp(seconds, tz=UTC), True
    m = _OFX_TIME.match(text)
    if m and len(m.group("d")) == 8 and text[:2] in ("19", "20"):
        day = datetime.strptime(m.group("d"), "%Y%m%d")
        t = m.group("t")
        if m.group("off") is not None:
            offset = timedelta(hours=float(m.group("off")))
            tzinfo: object = _fixed(offset)
        else:
            tzinfo = zone(tz)
        if t:
            t = t.ljust(6, "0")
            dt = day.replace(hour=int(t[:2]), minute=int(t[2:4]), second=int(t[4:6]))
            return dt.replace(tzinfo=tzinfo), True  # type: ignore[arg-type]
        return day.replace(tzinfo=tzinfo), False  # type: ignore[arg-type]
    iso = text.replace("Z", "+00:00") if text.endswith("Z") else text
    if re.match(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", iso):
        iso = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", iso)
        try:
            dt = datetime.fromisoformat(iso)
        except ValueError:
            dt = None
        if dt is not None:
            return (dt if dt.tzinfo else dt.replace(tzinfo=zone(tz))), True
    # IBKR Flex: 20261202;113205, 2026-12-02;11:32:05, "2026-12-02, 11:32:05",
    # 12/02/2026;113205, 02-Dec-26 11:32:05 ...
    ib = re.match(
        r"^(\d{8}|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}-[A-Za-z]{3}-\d{2,4})"
        r"(?:[;,]\s*|\s+)(\d{2}:?\d{2}:?\d{2})$",
        text,
    )
    if ib:
        day_text, t = ib.group(1), ib.group(2).replace(":", "")
        d = _parse_date(day_text, day_first)
        if d is None:
            raise ParseError(f"{text[:40]!r} is not a date")
        dt = datetime.combine(d, time(int(t[:2]), int(t[2:4]), int(t[4:6])))
        return dt.replace(tzinfo=zone(tz)), True
    tzname = tz
    parts = text.split(" ")
    if len(parts) > 1 and parts[-1].upper() in _TZ_ABBREVIATIONS:
        tzname = _TZ_ABBREVIATIONS[parts[-1].upper()]
        parts = parts[:-1]
    text = " ".join(parts).replace(",", ", ").replace(",  ", ", ")
    text = " ".join(text.split())
    d = _parse_date(text, day_first)
    if d is not None:
        return datetime.combine(d, time()).replace(tzinfo=zone(tzname)), False
    # date, then a time of day (with or without AM/PM)
    for split_at in (1, 2, 3):
        head, tail = " ".join(text.split(" ")[:split_at]), " ".join(text.split(" ")[split_at:])
        d = _parse_date(head.rstrip(","), day_first)
        if d is None or not tail:
            continue
        t = _parse_time(tail)
        if t is not None:
            return datetime.combine(d, t).replace(tzinfo=zone(tzname)), True
    raise ParseError(f"{value.strip()[:40]!r} is not a date or time this importer reads")


def _fixed(offset: timedelta) -> object:
    from datetime import timezone

    return timezone(offset)


def parse_day(value: object) -> date | None:
    """A date in any of the formats brokers use (expiry columns), or ``None``."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    d = _parse_date(text)
    if d is not None:
        return d
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$", text)
    if m:
        year = int(m.group(3))
        year += 2000 if year < 100 else 0
        try:
            return date(year, int(m.group(1)), int(m.group(2)))
        except ValueError:
            return None
    return None


# --------------------------------------------------------------------------------------
# Option contracts
# --------------------------------------------------------------------------------------

_OCC = re.compile(r"^(?P<root>[A-Z][A-Z0-9.]{0,5})\s*(?P<d>\d{6})(?P<r>[CP])(?P<k>\d{8})$")
# Fidelity: " -NKE270115P35" / "-SPY230915C440.5"
_SHORT_OSI = re.compile(
    r"^-?(?P<root>[A-Z][A-Z0-9.]{0,5})(?P<d>\d{6})(?P<r>[CP])(?P<k>\d+(?:\.\d+)?)$"
)
_MONTHS = {
    m: i
    for i, m in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
    )
}
_WORD_RIGHT = r"(?P<r>call|put|c|p)"
# "NKE 01/15/2027 35.00 P" (Schwab) / "NKE 1/15/2027 Put $35.00" (Robinhood)
_SLASH_DATE = re.compile(
    r"^(?P<root>[A-Z][A-Z0-9.]{0,5})\s+(?P<m>\d{1,2})/(?P<dd>\d{1,2})/(?P<y>\d{2,4})\s+"
    r"(?:(?P<k1>\$?\d+(?:\.\d+)?)\s+"
    + _WORD_RIGHT
    + r"|"
    + _WORD_RIGHT.replace("r>", "r2>")
    + r"\s+(?P<k2>\$?\d+(?:\.\d+)?))\b",
    re.IGNORECASE,
)
# "NKE Jan 15 2027 $35 Put", "NKE Jan 15 '27 $35 Put", "NKE 15JAN27 35 P",
# "PUT (NKE) ... JAN 15 27 $35"
_MONTH_NAME = re.compile(
    r"(?P<root>\b[A-Z][A-Z0-9.]{0,5})\s+(?P<mon>[A-Za-z]{3})[a-z]*\.?\s+(?P<dd>\d{1,2}),?\s+"
    r"'?(?P<y>\d{2,4})\s+\$?(?P<k>\d+(?:\.\d+)?)\s+" + _WORD_RIGHT + r"\b",
    re.IGNORECASE,
)
_COMPACT = re.compile(
    r"^(?P<root>[A-Z][A-Z0-9.]{0,5})\s+(?P<dd>\d{1,2})(?P<mon>[A-Za-z]{3})(?P<y>\d{2})\s+"
    r"(?P<k>\d+(?:\.\d+)?)\s+" + _WORD_RIGHT + r"$",
    re.IGNORECASE,
)
_ISO_FORM = re.compile(
    r"^(?P<root>[A-Z][A-Z0-9.]{0,5})\s+(?P<iso>\d{4}-\d{2}-\d{2})\s+\$?(?P<k>\d+(?:\.\d+)?)\s+"
    + _WORD_RIGHT
    + r"$",
    re.IGNORECASE,
)


def _right(text: str) -> OptionRight:
    return OptionRight.CALL if text.lower().startswith("c") else OptionRight.PUT


def _year(text: str) -> int:
    y = int(text)
    return y + 2000 if y < 100 else y


def option_from_occ(symbol: str, multiplier: Decimal | None = None) -> Instrument | None:
    """``NKE270115P00035000`` (spaces allowed after the root) as an option, or ``None``."""
    m = _OCC.match(symbol.strip().upper())
    if not m:
        return None
    try:
        expiry = datetime.strptime(m.group("d"), "%y%m%d").date()
    except ValueError:
        return None
    strike = Decimal(m.group("k")) / 1000
    if strike <= 0:
        return None
    return Instrument(
        asset_class=AssetClass.OPTION,
        symbol=m.group("root"),
        right=_right(m.group("r")),
        strike=strike,
        expiry=expiry,
        multiplier=multiplier or Decimal(100),
    )


def option_from_text(text: str, multiplier: Decimal | None = None) -> Instrument | None:
    """An option written any of the ways brokers write one, or ``None`` if it is not one.

    Reads OCC symbols, Fidelity's short form (``-NKE270115P35``), ``NKE 01/15/2027 35.00 P``,
    ``NKE 1/15/2027 Put $35.00``, ``NKE Jan 15 2027 $35 Put``, ``NKE Jan 15 '27 $35 Put``,
    ``NKE 15JAN27 35 P`` and ``NKE 2027-01-15 35 P``.
    """
    if not text:
        return None
    raw = " ".join(str(text).split())
    found = option_from_occ(raw.replace(" ", ""), multiplier) if len(raw) >= 15 else None
    if found is not None:
        return found
    upper = raw.upper()
    m = _SHORT_OSI.match(upper.replace(" ", ""))
    if m:
        try:
            expiry = datetime.strptime(m.group("d"), "%y%m%d").date()
            return _option(m.group("root"), expiry, m.group("r"), m.group("k"), multiplier)
        except ValueError:
            return None
    m = _SLASH_DATE.match(raw)
    if m:
        try:
            expiry = date(_year(m.group("y")), int(m.group("m")), int(m.group("dd")))
        except ValueError:
            return None
        right = m.group("r") or m.group("r2")
        strike = m.group("k1") or m.group("k2")
        return _option(m.group("root"), expiry, right, strike, multiplier)
    m = _ISO_FORM.match(raw)
    if m:
        return _option(
            m.group("root"),
            date.fromisoformat(m.group("iso")),
            m.group("r"),
            m.group("k"),
            multiplier,
        )
    for pattern in (_COMPACT, _MONTH_NAME):
        m = pattern.search(raw)
        if m and m.group("mon").lower()[:3] in _MONTHS:
            try:
                expiry = date(
                    _year(m.group("y")), _MONTHS[m.group("mon").lower()[:3]], int(m.group("dd"))
                )
            except ValueError:
                return None
            return _option(m.group("root").upper(), expiry, m.group("r"), m.group("k"), multiplier)
    return None


def _option(
    root: str, expiry: date, right: str, strike: str, multiplier: Decimal | None
) -> Instrument | None:
    k = to_decimal(strike)
    if k is None or k <= 0:
        return None
    return Instrument(
        asset_class=AssetClass.OPTION,
        symbol=root.upper(),
        right=_right(right),
        strike=k,
        expiry=expiry,
        multiplier=multiplier or Decimal(100),
    )


def underlying_in_parens(text: str) -> str | None:
    """Fidelity writes the ticker in parentheses: ``YOU BOUGHT NIKE INC (NKE) (Cash)``."""
    for m in re.finditer(r"\(([A-Z][A-Z0-9.]{0,5})\)", text or ""):
        if m.group(1) not in ("CASH", "MARGIN", "SHORT", "SHS"):
            return m.group(1)
    return None


def stock(symbol: str, asset_class: AssetClass = AssetClass.STOCK) -> Instrument | None:
    text = (symbol or "").strip().upper().lstrip("$")
    if not re.fullmatch(r"[A-Z][A-Z0-9.\-/]{0,9}", text):
        return None
    return Instrument(asset_class=asset_class, symbol=text)


def norm_header(name: str) -> str:
    """Header text as a comparison key: ``"Fees & Comm"`` -> ``feescomm``."""
    return re.sub(r"[^a-z0-9]", "", name.strip().lower().replace("﻿", ""))
