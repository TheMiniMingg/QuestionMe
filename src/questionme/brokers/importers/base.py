"""What every importer is, and the CSV reading they share.

An importer reads one kind of export (a broker's CSV, an IBKR Flex statement, an OFX file)
into :class:`~questionme.brokers.schema.Fill` records. It never guesses: a row it cannot
read is listed in :attr:`ImportResult.skipped` with the reason, and rows that are not
trades (dividends, transfers, interest) are counted in :attr:`ImportResult.ignored`.
"""

from __future__ import annotations

import csv
import hashlib
import io
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import PurePath
from typing import ClassVar

from questionme.brokers.parsing import DEFAULT_TZ, ParseError, norm_header
from questionme.brokers.schema import (
    Effect,
    Fill,
    FillEvent,
    FillSource,
    Instrument,
    Side,
    make_fill,
    mask_account,
)

MAX_IMPORT_BYTES = 50 * 1024 * 1024
"""Exports larger than this are refused (years of trades fit in a few megabytes)."""


class ImportFormatError(ValueError):
    """The file is not in a format this importer reads (or no importer reads it)."""


@dataclass(frozen=True)
class ImportOptions:
    tz: str = DEFAULT_TZ
    """Time zone for times the export writes without one."""
    account: str | None = None
    """A name for the account (``webull-main``). Without one, a masked account number."""
    mapping: Mapping[str, object] | None = None
    """For the mapped CSV importer: which column is which (see ``brokers/importers/mapped.py``)."""


@dataclass(frozen=True)
class SkippedRow:
    row: int
    reason: str


@dataclass
class ImportResult:
    importer: str
    broker: str
    fills: list[Fill] = field(default_factory=list)
    skipped: list[SkippedRow] = field(default_factory=list)
    ignored: int = 0
    """Rows that are not trades: dividends, interest, transfers, cancelled orders."""
    warnings: list[str] = field(default_factory=list)
    file_name: str | None = None
    sha256: str | None = None

    @property
    def first(self) -> datetime | None:
        return min((f.executed_at for f in self.fills), default=None)

    @property
    def last(self) -> datetime | None:
        return max((f.executed_at for f in self.fills), default=None)


@dataclass(frozen=True)
class Sample:
    """The start of a file, for picking an importer."""

    name: str
    suffix: str
    text: str

    @property
    def header_keys(self) -> list[set[str]]:
        """Normalised cells of each of the first lines that could be a CSV header."""
        out: list[set[str]] = []
        try:
            for i, row in enumerate(csv.reader(io.StringIO(self.text))):
                if i >= 40:
                    break
                cells = {norm_header(c) for c in row if c and c.strip()}
                if len(cells) >= 3:
                    out.append(cells)
        except csv.Error:
            pass
        return out


def decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        if encoding == "utf-16" and not data.startswith((b"\xff\xfe", b"\xfe\xff")):
            continue
        return text
    return data.decode("latin-1")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_source(kind: str, importer: str, name: str | None, data: bytes | None) -> FillSource:
    return FillSource(
        kind=kind,  # type: ignore[arg-type]
        name=importer,
        file_name=PurePath(name).name[:300] if name else None,
        file_sha256=sha256(data) if data is not None else None,
    )


class Importer:
    """Base class: subclasses set the class attributes and implement :meth:`parse`."""

    name: ClassVar[str]
    """``webull_csv``: used on the command line (``--broker webull_csv``) and in records."""
    broker: ClassVar[str]
    title: ClassVar[str]
    how_to_export: ClassVar[str]
    """One or two sentences shown by ``questionme trades formats``."""
    suffixes: ClassVar[tuple[str, ...]] = (".csv",)
    verified: ClassVar[str] = ""
    """What the format was checked against (public docs, the broker's own code)."""

    def sniff(self, sample: Sample) -> int:
        """0 (not this format) to 100 (certainly this format)."""
        raise NotImplementedError

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        raise NotImplementedError


# --------------------------------------------------------------------------------------
# CSV helpers
# --------------------------------------------------------------------------------------


@dataclass
class Row:
    """One data row, read by normalised header name."""

    number: int
    cells: dict[str, str]

    def get(self, *names: str) -> str | None:
        for name in names:
            value = self.cells.get(norm_header(name))
            if value is not None and value.strip() != "":
                return value.strip()
        return None

    def has(self, name: str) -> bool:
        return norm_header(name) in self.cells


def header_score(sample: Sample, required: Iterable[str], optional: Iterable[str] = ()) -> int:
    """How well a file's header matches: 0 unless every required column is there."""
    req = {norm_header(r) for r in required}
    opt = {norm_header(o) for o in optional}
    best = 0
    for cells in sample.header_keys:
        if req <= cells:
            best = max(best, 60 + min(39, 4 * len(opt & cells)))
    return best


def read_rows(text: str, required: Iterable[str], *, delimiter: str = ",") -> Iterator[Row]:
    """Rows after the first line that holds every ``required`` column.

    Lines before it (a "Transactions for account ..." banner) are skipped. Rows with too
    few cells (footers, disclaimers, totals) are skipped too; a caller sees them as gaps.
    """
    req = {norm_header(r) for r in required}
    header: list[str] | None = None
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    for line_no, row in enumerate(reader, start=1):
        if header is None:
            keys = [norm_header(c) for c in row]
            if req <= set(keys):
                header = keys
            continue
        if not any(c.strip() for c in row):
            continue
        if len(row) < max(2, len(header) // 2):
            continue
        cells = {k: (row[i] if i < len(row) else "") for i, k in enumerate(header) if k}
        yield Row(line_no, cells)
    if header is None:
        raise ImportFormatError("no header row with the expected columns was found")


class FillBuilder:
    """Collects fills for one file, numbering identical rows so each gets its own id."""

    def __init__(
        self,
        importer: Importer,
        *,
        name: str | None,
        data: bytes | None,
        options: ImportOptions,
        kind: str = "file",
    ):
        self.result = ImportResult(
            importer=importer.name,
            broker=importer.broker,
            file_name=PurePath(name).name if name else None,
            sha256=sha256(data) if data is not None else None,
        )
        self.importer = importer
        self.options = options
        self.source = file_source(kind, importer.name, name, data)
        self._seen: Counter[tuple[object, ...]] = Counter()

    def skip(self, row: int, reason: str) -> None:
        self.result.skipped.append(SkippedRow(row, reason[:300]))

    def ignore(self) -> None:
        self.result.ignored += 1

    def add(
        self,
        *,
        row: int | None,
        instrument: Instrument,
        side: Side,
        quantity: Decimal,
        price: Decimal | None,
        executed_at: datetime,
        time_known: bool = True,
        effect: Effect = Effect.UNKNOWN,
        event: FillEvent = FillEvent.TRADE,
        fees: Decimal | None = None,
        account: str | None = None,
        order_id: str | None = None,
        broker_ref: str | None = None,
        warnings: list[str] | None = None,
    ) -> Fill:
        if quantity <= 0:
            raise ParseError("the quantity is zero")
        key = (instrument.key, side, executed_at, quantity, price, order_id, event)
        occurrence = self._seen[key]
        self._seen[key] += 1
        fill = make_fill(
            broker=self.importer.broker,
            account=self.options.account or mask_account(account),
            instrument=instrument,
            side=side,
            quantity=quantity,
            price=price,
            executed_at=executed_at,
            source=self.source.model_copy(update={"row": row}),
            effect=effect,
            event=event,
            fees=abs(fees) if fees is not None else None,
            time_known=time_known,
            order_id=order_id,
            broker_ref=broker_ref,
            occurrence=occurrence,
            warnings=warnings,
        )
        self.result.fills.append(fill)
        return fill

    def done(self) -> ImportResult:
        if not self.result.fills and not self.result.skipped and not self.result.ignored:
            self.result.warnings.append("the file has a header but no rows")
        return self.result
