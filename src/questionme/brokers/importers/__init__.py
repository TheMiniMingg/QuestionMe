"""Every built-in importer, and picking the right one for a file.

``import_file`` reads a broker export into fills without storing anything: the caller (the
``questionme trades import`` command) stores them only when trade reading is turned on.
"""

from __future__ import annotations

from pathlib import Path

from questionme.brokers.importers.alpaca import AlpacaJson
from questionme.brokers.importers.base import (
    MAX_IMPORT_BYTES,
    Importer,
    ImportFormatError,
    ImportOptions,
    ImportResult,
    Sample,
    decode,
)
from questionme.brokers.importers.etrade import EtradeCsv
from questionme.brokers.importers.fidelity import FidelityCsv
from questionme.brokers.importers.ibkr import IbkrFlexCsv, IbkrFlexXml, IbkrStatementCsv
from questionme.brokers.importers.mapped import MappedCsv
from questionme.brokers.importers.ofx import OfxStatement
from questionme.brokers.importers.robinhood import RobinhoodCsv
from questionme.brokers.importers.schwab import SchwabCsv, SchwabJson
from questionme.brokers.importers.tastytrade import TastytradeCsv
from questionme.brokers.importers.webull import WebullCsv

IMPORTERS: tuple[Importer, ...] = (
    WebullCsv(),
    IbkrFlexXml(),
    IbkrFlexCsv(),
    IbkrStatementCsv(),
    SchwabCsv(),
    SchwabJson(),
    FidelityCsv(),
    RobinhoodCsv(),
    EtradeCsv(),
    TastytradeCsv(),
    AlpacaJson(),
    OfxStatement(),
    MappedCsv(),
)

#: Below this sniff score a file is not recognised (the user names the format instead).
MIN_SCORE = 50

__all__ = [
    "IMPORTERS",
    "MAX_IMPORT_BYTES",
    "ImportFormatError",
    "ImportOptions",
    "ImportResult",
    "Importer",
    "by_name",
    "candidates",
    "detect",
    "import_bytes",
    "import_file",
]


def by_name(name: str) -> list[Importer]:
    """Importers for ``--broker``: an importer name (``ibkr_flex_xml``) or a broker (``ibkr``)."""
    key = name.strip().lower().replace("-", "_")
    exact = [i for i in IMPORTERS if i.name == key]
    if exact:
        return exact
    found = [i for i in IMPORTERS if i.broker == key]
    if not found:
        names = ", ".join(sorted({i.broker for i in IMPORTERS} | {i.name for i in IMPORTERS}))
        raise ImportFormatError(f"no importer named {name[:40]!r}; known: {names}")
    return found


def sample_of(data: bytes, name: str | None) -> Sample:
    text = decode(data[:65536])
    return Sample(name=name or "", suffix=Path(name or "").suffix.lower(), text=text)


def candidates(
    sample: Sample, importers: tuple[Importer, ...] | list[Importer] = IMPORTERS
) -> list[tuple[int, Importer]]:
    """Importers that recognise the sample, best first."""
    scored = []
    for importer in importers:
        try:
            score = importer.sniff(sample)
        except Exception:  # a broken sniffer must not stop detection
            score = 0
        if score >= MIN_SCORE:
            scored.append((score, importer))
    return sorted(scored, key=lambda pair: -pair[0])


def detect(
    sample: Sample, importers: tuple[Importer, ...] | list[Importer] = IMPORTERS
) -> Importer:
    found = candidates(sample, importers)
    if not found:
        raise ImportFormatError(
            "this file is not a format QuestionMe recognises. Run `questionme trades formats` "
            "for the list, name one with --broker, or describe the columns with --mapping."
        )
    if len(found) > 1 and found[0][0] == found[1][0]:
        a, b = found[0][1].name, found[1][1].name
        raise ImportFormatError(f"the file could be {a} or {b}; name one with --broker")
    return found[0][1]


def import_bytes(
    data: bytes,
    *,
    name: str | None = None,
    broker: str = "auto",
    options: ImportOptions | None = None,
) -> ImportResult:
    """Read an export already in memory. Raises :class:`ImportFormatError`."""
    options = options or ImportOptions()
    if len(data) > MAX_IMPORT_BYTES:
        raise ImportFormatError(
            f"the file is over {MAX_IMPORT_BYTES // (1024 * 1024)} MB; export a shorter range"
        )
    if options.mapping and broker in ("auto", "other", "mapped_csv"):
        importer: Importer = MappedCsv()
    elif broker == "auto":
        importer = detect(sample_of(data, name))
    else:
        choices = by_name(broker)
        importer = choices[0] if len(choices) == 1 else detect(sample_of(data, name), choices)
    return importer.parse(data, name=name, options=options)


def import_file(
    path: str | Path, *, broker: str = "auto", options: ImportOptions | None = None
) -> ImportResult:
    """Read an export from disk (size-checked before it is read)."""
    p = Path(path).expanduser()
    if not p.is_file():
        raise ImportFormatError(f"{p} is not a file")
    if p.stat().st_size > MAX_IMPORT_BYTES:
        raise ImportFormatError(
            f"{p.name} is over {MAX_IMPORT_BYTES // (1024 * 1024)} MB; export a shorter range"
        )
    return import_bytes(p.read_bytes(), name=p.name, broker=broker, options=options)
