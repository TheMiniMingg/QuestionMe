#!/usr/bin/env python3
"""Block data files and secret files from entering the public QuestionMe repo.

QuestionMe's rule is that private data never sits where git can see it. This
check is the backstop for mistakes: it runs as a pre-commit hook on staged files
and in CI on every tracked file and every commit of a pull request.

What it blocks (``tests/fixtures/fake/`` is exempt from rules 1, 3 and 4):

1. Database and binary data files: SQLite (by extension or by content), DuckDB,
   Parquet, Feather/Arrow, pickles, HDF5, NumPy arrays, spreadsheets, database
   sidecar files (``-wal``, ``-shm``, ``-journal``, ``.wal``), and archives or
   compressed files (zip, gzip, tar, xz, zstd, 7z...; by extension or by
   content), whose contents can't be checked.
2. Secret files anywhere: ``.env`` files, private keys and certificates
   (``.pem``, ``.key``, ``.p12``...), SSH keys, ``.netrc``, cloud credential
   JSON, keychains and password vaults. Templates named ``*.example``,
   ``*.sample`` or ``*.template`` are allowed.
3. Text data files (CSV, TSV, JSON, JSONL) larger than ``--max-data-kb``, except the
   signed planted-problems runs (``.json`` in ``SIGNED_RUN_DIR``).
4. Text data files that look like real market data: rows or records that pair a
   real-looking ticker with a price. Generated fake data either lives under
   ``tests/fixtures/fake/`` or uses fake tickers that start with FAKE, DEMO,
   TEST or ZZ (for example ZZA or FAKEB).
5. Any file larger than ``--max-any-kb`` (``uv.lock`` excepted), anywhere.
   Broker statements (OFX, QFX, QBO and QIF files, and Interactive Brokers Flex
   Query XML, by extension or by content) are blocked like rule 1: they hold a
   person's trades and account numbers. Option symbols (``AAPL270115P00035000``)
   count as tickers for rule 4, by their root.
6. Any file, anywhere, with a line that is only the private-repo marker (see
   ``PRIVATE_MARKER``), which files in the private companion repo carry so they
   are refused if copied here.

Standard library only, so pre-commit can run it without installing anything.

Usage:
    check_data_files.py FILE...          check these working-tree files
    check_data_files.py --all            check every file git tracks
    check_data_files.py --commits A..B   check every file added or changed in
                                         each commit of the range, as committed
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

FAKE_FIXTURE_DIR = "tests/fixtures/fake/"

DEFAULT_MAX_DATA_KB = 256
DEFAULT_MAX_ANY_KB = 1024
LARGE_FILE_EXEMPT = frozenset({"uv.lock"})
# Signed planted-problems runs: QuestionMe's own review questions, signed on the
# maintainer's machine and checked by ``planted.publish.read_file``. They skip the
# data-size limit (rule 3) only; the market-data rule and the hard limit still apply.
SIGNED_RUN_DIR = "src/questionme/planted/published/"

# Built by concatenation so this file does not carry the marker itself.
PRIVATE_MARKER = "questionme" + ":" + "private"
_PRIVATE_MARKER_LINE = re.compile(
    rb"^[ \t]*(?:#|//|--|;|<!--|/\*|\*)?[ \t]*"
    + re.escape(PRIVATE_MARKER.encode())
    + rb"[ \t]*(?:-->|\*/)?[ \t]*\r?$",
    re.MULTILINE,
)

BINARY_DATA_SUFFIXES = frozenset(
    {
        ".db", ".db3", ".sqlite", ".sqlite3", ".duckdb", ".ddb",
        ".parquet", ".feather", ".arrow", ".ipc", ".orc", ".avro",
        ".pkl", ".pickle", ".joblib",
        ".h5", ".hdf5", ".hdf",
        ".npy", ".npz",
        ".xlsx", ".xlsm", ".xls", ".ods", ".numbers",
        ".dta", ".sas7bdat", ".rds", ".rdata",
        ".mdb", ".accdb",
        ".wal",  # DuckDB and other write-ahead logs (store.duckdb.wal)
        # Archives and compressed files: their contents can't be checked.
        ".zip", ".gz", ".tgz", ".bz2", ".tbz2", ".xz", ".txz", ".zst", ".lz4",
        ".lzma", ".br", ".tar", ".7z", ".rar",
    }
)  # fmt: skip
SQLITE_SIDECAR = re.compile(r"(?:-wal|-shm|-journal)$")
# Recognised from the first bytes, whatever the file is called.
MAGIC = tuple(
    (re.compile(pattern, re.DOTALL), what)
    for pattern, what in (
        (rb"^SQLite format 3\x00", "a SQLite database"),
        (rb"^PAR1", "a Parquet file"),
        (rb"^ARROW1", "an Arrow/Feather file"),
        (rb"^\x1f\x8b", "a gzip archive"),
        (rb"^PK\x03\x04", "a zip archive"),
        (rb"^BZh[1-9]1AY&SY", "a bzip2 archive"),
        (rb"^\xfd7zXZ\x00", "an xz archive"),
        (rb"^\x28\xb5\x2f\xfd", "a zstd archive"),
        (rb"^7z\xbc\xaf\x27\x1c", "a 7-Zip archive"),
        (rb"^Rar!\x1a\x07", "a RAR archive"),
    )
)

# Broker statements: a person's trades, positions and account numbers.
BROKER_STATEMENT_SUFFIXES = frozenset({".ofx", ".qfx", ".qbo", ".qif"})


def _header(*columns: str) -> bytes:
    """A CSV header line that starts with ``columns`` (each may be quoted)."""
    return rb"^\s*" + rb",".join(rb'"?' + re.escape(c.encode()) + rb'"?' for c in columns) + rb","


BROKER_STATEMENT_CONTENT = tuple(
    (re.compile(pattern, re.IGNORECASE | re.MULTILINE), what)
    for pattern, what in (
        (rb"\A\s*OFXHEADER\s*:", "an OFX/QFX broker statement"),
        (rb"<\?OFX\b|<OFX>", "an OFX/QFX broker statement"),
        (rb"<FlexQueryResponse\b|<FlexStatements?\b", "an Interactive Brokers Flex statement"),
        (rb"\A!(?:Type|Account|Option):", "a QIF statement"),
        # Broker CSV exports, by their own headers, whatever tickers they hold: a short
        # export (one or two trades) has too few rows for the ticker-and-price test below.
        (rb'^"?(?:Statement|Trades),Header,', "an Interactive Brokers activity statement"),
        (rb'^"?Transactions\s+for\s+account\b', "a Charles Schwab transactions export"),
        (_header("Date", "Action", "Symbol", "Description", "Quantity", "Price", "Fees & Comm"),
         "a Charles Schwab transactions export"),
        (_header("Run Date", "Account", "Action"), "a Fidelity history export"),
        (_header("Run Date", "Action", "Symbol"), "a Fidelity history export"),
        (_header("Name", "Symbol", "Side", "Status", "Filled"), "a Webull orders export"),
        (_header("Activity Date", "Process Date", "Settle Date"), "a Robinhood activity export"),
        (_header("TransactionDate", "TransactionType", "SecurityType"),
         "an E*TRADE transactions export"),
        (rb'Root Symbol"?,"?Underlying Symbol"?,"?Expiration Date"?,',
         "a tastytrade history export"),
        (_header("Date", "Type", "Sub Type", "Action", "Symbol"), "a tastytrade history export"),
        # IBKR Flex CSV: the columns are the user's choice, in any order.
        (rb"^(?=[^\n]*\bBuy/Sell\b)(?=[^\n]*\b(?:TradePrice|IBCommission|ClientAccountID|"
         rb"IBExecID|IBOrderID)\b)", "an Interactive Brokers Flex Query export"),
        # Webull's MCP server answers (order history copied into a file).
        (rb"^\s*\[Order (?:Entry \d+|Details)\]|^\s*Position Intent:\s*(?:BUY|SELL)_TO_",
         "Webull order history"),
        (rb'"activity_type"\s*:\s*"(?:FILL|OPEXP|OPASN|OPEXC|OPTRD)"',
         "Alpaca account activities"),
    )
)  # fmt: skip
# How far into a file the statement markers are looked for, and in which kinds of file
# (data files saved under another name; source code and docs that mention the format pass).
STATEMENT_SNIFF_BYTES = 4096
STATEMENT_SNIFF_SUFFIXES = frozenset(
    {
        "", ".txt", ".xml", ".sgml", ".dat", ".csv", ".tsv", ".out", ".download", ".htm",
        ".html", ".json", ".jsonl", ".log",
    }
)  # fmt: skip

TEXT_DATA_SUFFIXES = frozenset({".csv", ".tsv", ".json", ".jsonl", ".ndjson"})

TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist")
SECRET_FILE_NAMES = frozenset(
    {
        ".netrc", "_netrc", ".pgpass", ".pypirc", ".npmrc", ".git-credentials",
        "credentials.json", "credentials", "secrets.json", "secrets.toml",
        "secrets.yaml", "secrets.yml", ".secrets",
        "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519",
    }
)  # fmt: skip
SECRET_FILE_SUFFIXES = frozenset(
    {
        ".pem", ".key", ".p12", ".pfx", ".p8", ".jks", ".keystore",
        ".kdbx", ".keychain", ".keychain-db", ".ovpn", ".gpg", ".asc",
    }
)  # fmt: skip
SECRET_FILE_PATTERNS = (
    re.compile(r"^\.env(?:\..+)?$"),
    re.compile(r"^client_secret.*\.json$"),
    re.compile(r"^service[-_]?account.*\.json$"),
    re.compile(r"^.*-credentials\.json$"),
)

# --- market data heuristics --------------------------------------------------

TICKER = re.compile(r"^\$?([A-Z]{1,5}(?:[.\-/][A-Z]{1,2})?)$")
FAKE_TICKER = re.compile(r"^(?:FAKE|DEMO|TEST|ZZ)[A-Z]{0,4}(?:[.\-/][A-Z]{1,2})?$")
# Option symbols, checked by their root: OCC (``AAPL  270115P00035000``), compact or with a
# leading dot or dash (``.AAPL270115P35``, ``-AAPL270115P35``), and Schwab's
# ``AAPL 01/15/2027 35.00 P``.
OPTION_SYMBOLS = (
    re.compile(r"^([A-Z]{1,6})\s*\d{6}[CP]\d{8}$"),
    re.compile(r"^[.\-]?([A-Z]{1,6})\d{6}[CP]\d+(?:\.\d+)?$"),
    re.compile(r"^([A-Z]{1,6}) \d{1,2}/\d{1,2}/\d{2,4} \d+(?:\.\d+)? [CP]$"),
)
# Upper-case words that are common in data files but are not tickers.
NOT_TICKERS = frozenset(
    {
        "A", "C", "P", "N", "Y", "X", "B", "S", "L",
        # ISO 4217 currency codes: a table of rates or carry by currency is not a quote sheet.
        "USD", "EUR", "GBP", "JPY", "CAD", "CHF", "AUD", "CNY", "HKD",
        "NZD", "MXN", "CNH", "SEK", "NOK", "DKK", "SGD", "KRW", "INR", "BRL", "ZAR",
        "TRY", "PLN", "HUF", "CZK", "ILS", "TWD", "THB", "IDR", "MYR", "PHP", "CLP",
        "COP", "PEN", "RUB", "SAR", "AED",
        "TRUE", "FALSE", "NULL", "NONE", "NAN", "NA", "INF",
        "BUY", "SELL", "CALL", "PUT", "LONG", "SHORT", "OPEN", "CLOSE",
        "HIGH", "LOW", "BID", "ASK", "LAST", "MID", "MARK",
        "ID", "OK", "YES", "NO", "GET", "POST", "ETF", "ETN",
        "AM", "PM", "ET", "UTC", "EST", "EDT", "GMT", "PT",
        "TODO", "N/A", "TBD", "API", "URL", "JSON", "CSV", "SQL",
        "MCP", "CLI", "PR", "CI",
    }
)  # fmt: skip
PRICE = re.compile(r"^\$?\d{1,7}(?:,\d{3})*\.\d{1,6}$")
# In a column already labelled as a price, whole numbers count too.
# Negative and bracketed amounts too (sales and credits in broker exports).
LABELLED_PRICE = re.compile(r"^\(?-?\$?\d{1,7}(?:,\d{3})*(?:\.\d{1,6})?\)?$")
TICKER_COLUMNS = frozenset(
    {
        "symbol", "ticker", "underlying", "root", "sym", "instrument", "security", "stock",
        "underlying_symbol", "root_symbol", "underlyingsymbol", "ticker_symbol",
    }
)  # fmt: skip
PRICE_COLUMNS = frozenset(
    {
        "price", "close", "open", "high", "low", "last", "bid", "ask", "mark",
        "mid", "fill", "fill_price", "strike", "premium", "avg_price",
        "average_price", "cost_basis", "entry", "entry_price", "exit",
        "exit_price", "adj_close", "vwap", "limit", "limit_price", "stop",
        "stop_price", "target", "target_price", "spot", "underlying_price",
        # Broker exports: IBKR Flex (TradePrice) and activity statements (T. Price,
        # C. Price), Webull (Avg Price), tastytrade (Average Price), Fidelity (Price ($)),
        # Alpaca (price) and others.
        "t_price", "c_price",
        "tradeprice", "trade_price", "exec_price", "execution_price", "executed_price",
        "fill_px", "avg_fill_price", "filled_price", "price_usd", "price_per_share",
        "unit_price", "avg_cost", "average_cost", "cost_price", "closeprice", "close_price",
    }
)  # fmt: skip
# Unlabelled rows (no recognised header) need this many ticker+price rows.
UNLABELLED_ROW_THRESHOLD = 3
# How many leading rows may be the header (a banner or section rows can come first).
HEADER_SEARCH_ROWS = 50


@dataclass(frozen=True)
class Problem:
    path: str
    reason: str
    hint: str


def _norm_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def is_real_looking_ticker(value: object) -> bool:
    if not isinstance(value, str):
        return False
    value = value.strip()
    match = TICKER.match(value)
    if not match:
        for pattern in OPTION_SYMBOLS:
            option = pattern.match(value)
            if option:
                return not FAKE_TICKER.match(option.group(1))
        return False
    symbol = match.group(1)
    return symbol not in NOT_TICKERS and not FAKE_TICKER.match(symbol)


def broker_statement_reason(suffix: str, data: bytes | None) -> str | None:
    """Why a file looks like a broker statement, or ``None``."""
    if suffix in BROKER_STATEMENT_SUFFIXES:
        return f"is a broker statement file ({suffix})"
    if data is None or suffix not in STATEMENT_SNIFF_SUFFIXES:
        return None
    head = data[:STATEMENT_SNIFF_BYTES]
    for pattern, what in BROKER_STATEMENT_CONTENT:
        if pattern.search(head):
            return f"is {what} (detected from its contents)"
    return None


def is_price(value: object, *, labelled: bool = False) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return value > 0
    if isinstance(value, str):
        text = value.strip()
        if labelled:
            return bool(LABELLED_PRICE.match(text)) and any(ch in "123456789" for ch in text)
        return bool(PRICE.match(text))
    return False


def _csv_market_rows(text: str, delimiter: str) -> str | None:
    """Return a reason if the CSV/TSV text looks like real market data."""
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        rows = list(reader)
    except csv.Error:
        return None
    if not rows:
        return None
    # The header need not be the first row: exports start with a banner (Schwab) or carry
    # one header per section (IBKR activity statements).
    for h in range(min(HEADER_SEARCH_ROWS, len(rows))):
        header = [_norm_key(cell) for cell in rows[h]]
        ticker_cols = [i for i, name in enumerate(header) if name in TICKER_COLUMNS]
        price_cols = [i for i, name in enumerate(header) if name in PRICE_COLUMNS]
        if not (ticker_cols and price_cols):
            continue
        for row_number, row in enumerate(rows[h + 1 :], start=h + 2):
            has_ticker = any(i < len(row) and is_real_looking_ticker(row[i]) for i in ticker_cols)
            has_price = any(i < len(row) and is_price(row[i], labelled=True) for i in price_cols)
            if has_ticker and has_price:
                return f"row {row_number} pairs a real-looking ticker with a price"
    hits = 0
    for row in rows:
        if any(is_real_looking_ticker(c) for c in row) and any(is_price(c) for c in row):
            hits += 1
            if hits >= UNLABELLED_ROW_THRESHOLD:
                return f"{hits} rows pair a real-looking ticker with a price"
    return None


def _walk_json(node: object) -> Iterator[dict[str, object]]:
    stack = [node]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            yield item
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def _json_market_records(docs: Iterable[object]) -> str | None:
    """Return a reason if any JSON object looks like a real market record."""
    for doc in docs:
        for obj in _walk_json(doc):
            keys = {_norm_key(str(k)): v for k, v in obj.items()}
            tickers = [
                v for k, v in keys.items() if k in TICKER_COLUMNS and is_real_looking_ticker(v)
            ]
            prices = [
                v for k, v in keys.items() if k in PRICE_COLUMNS and is_price(v, labelled=True)
            ]
            if tickers and prices:
                return f"a record pairs ticker {tickers[0]!s} with a price"
            # {"AAPL": 190.12, "MSFT": 411.3, ...}
            quote_map = [k for k, v in obj.items() if is_real_looking_ticker(k) and is_price(v)]
            if len(quote_map) >= UNLABELLED_ROW_THRESHOLD:
                return f"an object maps tickers ({', '.join(map(str, quote_map[:3]))}) to prices"
    return None


def market_data_reason(suffix: str, data: bytes) -> str | None:
    text = data.decode("utf-8-sig", errors="replace")  # -sig: a BOM must not hide the data
    if suffix in (".csv", ".tsv"):
        delimiter = "\t" if suffix == ".tsv" else ","
        if suffix == ".csv" and text.count(";") > text.count(",") * 2:
            delimiter = ";"
        return _csv_market_rows(text, delimiter)
    if suffix == ".json":
        try:
            return _json_market_records([json.loads(text)])
        except ValueError:
            return None
    if suffix in (".jsonl", ".ndjson"):
        docs = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                docs.append(json.loads(line))
            except ValueError:
                continue
        return _json_market_records(docs)
    return None


# --- the check ---------------------------------------------------------------


def _is_secret_file(name: str) -> bool:
    lower = name.lower()
    if lower.endswith(TEMPLATE_SUFFIXES):
        return False
    if lower in SECRET_FILE_NAMES:
        return True
    if PurePosixPath(lower).suffix in SECRET_FILE_SUFFIXES:
        return True
    return any(p.match(lower) for p in SECRET_FILE_PATTERNS)


def check_blob(
    path: str,
    size: int,
    read: Callable[[], bytes],
    *,
    max_data_kb: int = DEFAULT_MAX_DATA_KB,
    max_any_kb: int = DEFAULT_MAX_ANY_KB,
) -> list[Problem]:
    """Check one file, given its repo-relative POSIX path, size and contents."""
    problems: list[Problem] = []
    pure = PurePosixPath(path)
    name = pure.name
    suffix = pure.suffix.lower()
    fake = path.startswith(FAKE_FIXTURE_DIR)
    move_hint = (
        "Keep real data in the QuestionMe data folder or the private repo. "
        f"Generated fake data goes under {FAKE_FIXTURE_DIR}."
    )

    if _is_secret_file(name):
        problems.append(
            Problem(
                path,
                "looks like a secret or credentials file",
                "Keys belong in the macOS Keychain or environment variables, never in a repo. "
                "Commit a template named *.example instead.",
            )
        )

    if size > max_any_kb * 1024 and path not in LARGE_FILE_EXEMPT:
        problems.append(
            Problem(
                path,
                f"is {size // 1024} KB, over the {max_any_kb} KB limit for any file",
                move_hint,
            )
        )

    head = b""
    data: bytes | None = None
    try:
        data = read()
        head = data[:16]
    except OSError:
        pass

    marker_hit = data is not None and _PRIVATE_MARKER_LINE.search(data) is not None
    if marker_hit:
        problems.append(
            Problem(
                path,
                f"carries the '{PRIVATE_MARKER}' marker of the private companion repo",
                "This file belongs in your private companion repo, not the public one.",
            )
        )

    if fake:
        return problems

    if suffix in BINARY_DATA_SUFFIXES or SQLITE_SIDECAR.search(name):
        problems.append(Problem(path, "is a database or binary data file", move_hint))
    else:
        for magic, what in MAGIC:
            if magic.match(head):
                problems.append(Problem(path, f"is {what} (detected from its contents)", move_hint))
                break

    statement = broker_statement_reason(suffix, data)
    if statement:
        problems.append(
            Problem(
                path,
                statement,
                "Broker statements hold your trades and account numbers. QuestionMe keeps "
                "what it imports in its data folder; keep the export files outside every "
                f"repo. Generated fake statements go under {FAKE_FIXTURE_DIR}.",
            )
        )

    if suffix in TEXT_DATA_SUFFIXES:
        signed_run = path.startswith(SIGNED_RUN_DIR) and suffix == ".json"
        if size > max_data_kb * 1024 and not signed_run:
            problems.append(
                Problem(
                    path,
                    f"is a {suffix} data file of {size // 1024} KB, "
                    f"over the {max_data_kb} KB limit",
                    move_hint,
                )
            )
        elif data is not None:
            reason = market_data_reason(suffix, data)
            if reason:
                problems.append(
                    Problem(
                        path,
                        f"looks like real market data: {reason}",
                        f"{move_hint} Fake tickers start with FAKE, DEMO, TEST or ZZ "
                        "(for example ZZA).",
                    )
                )
    return problems


def _git(*args: str) -> bytes:
    # Fixed argv, no shell; "git" from PATH is what the user's own git hooks run.
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout  # noqa: S603, S607


def _repo_root() -> Path:
    return Path(_git("rev-parse", "--show-toplevel").decode().strip())


def _relpath(full: Path, root: Path) -> str | None:
    try:
        return full.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None  # outside the repo: not ours to judge


def check_paths(paths: Iterable[str], base: Path, root: Path, **limits: int) -> list[Problem]:
    """Check working-tree files. Relative paths are resolved against ``base``."""
    problems: list[Problem] = []
    for raw in paths:
        full = Path(raw) if Path(raw).is_absolute() else base / raw
        if full.is_symlink() or not full.is_file():
            continue
        rel = _relpath(full, root)
        if rel is None:
            continue
        problems += check_blob(rel, full.stat().st_size, full.read_bytes, **limits)
    return problems


def tracked_files(root: Path) -> list[str]:
    """Every file git tracks, as paths relative to the repo root."""
    return [p for p in _git("-C", str(root), "ls-files", "-z").decode().split("\0") if p]


def check_commits(rev_range: str, **limits: int) -> list[Problem]:
    """Check every file added or changed by each commit in the range, as committed.

    A file added in one commit and deleted in the next is still published on
    GitHub through the pull request's refs, so HEAD alone is not enough.
    """
    problems: list[Problem] = []
    seen: set[tuple[str, str]] = set()
    commits = _git("rev-list", rev_range).decode().split()
    for commit in commits:
        # Merge commits are diffed against their first parent, so a file that
        # only appears in a merge (a conflict fix, an "evil merge") is checked.
        out = _git(
            "diff-tree",
            "--no-commit-id",
            "--root",
            "-r",
            "-z",
            "-m",
            "--first-parent",
            "--diff-filter=AMRC",
            commit,
        ).decode()
        fields = out.split("\0")
        i = 0
        while i < len(fields) - 1:
            meta = fields[i]
            if not meta.startswith(":"):
                i += 1
                continue
            parts = meta[1:].split()
            mode, blob, status = parts[1], parts[3], parts[4]
            if status.startswith(("R", "C")):
                path = fields[i + 2]
                i += 3
            else:
                path = fields[i + 1]
                i += 2
            if mode in ("120000", "160000") or (path, blob) in seen:  # symlink, submodule
                continue
            seen.add((path, blob))
            size = int(_git("cat-file", "-s", blob).decode().strip())
            found = check_blob(path, size, lambda b=blob: _git("cat-file", "blob", b), **limits)
            problems += [
                Problem(p.path, f"{p.reason} (in commit {commit[:10]})", p.hint) for p in found
            ]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="check every file tracked by git")
    group.add_argument(
        "--commits", metavar="RANGE", help="check every file changed in each commit of RANGE"
    )
    parser.add_argument("--max-data-kb", type=int, default=DEFAULT_MAX_DATA_KB)
    parser.add_argument("--max-any-kb", type=int, default=DEFAULT_MAX_ANY_KB)
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)
    limits = {"max_data_kb": args.max_data_kb, "max_any_kb": args.max_any_kb}

    root = _repo_root()
    if args.commits:
        problems = check_commits(args.commits, **limits)
    elif args.all:
        problems = check_paths(tracked_files(root), root, root, **limits)
    else:
        problems = check_paths(args.paths, Path.cwd(), root, **limits)

    if not problems:
        return 0
    print("Blocked: these files must not go into the public QuestionMe repo.\n", file=sys.stderr)
    for problem in problems:
        print(f"  {problem.path}: {problem.reason}", file=sys.stderr)
        print(f"      {problem.hint}", file=sys.stderr)
    print("\nSee docs/privacy.md for where each kind of file belongs.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
