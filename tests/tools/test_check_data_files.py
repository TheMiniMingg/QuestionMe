"""Tests for tools/check_data_files.py, the data-file and secret-file guard.

All data here is generated in the test. Real-looking market rows are built at
runtime so this file is not itself a data file.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL = REPO_ROOT / "tools" / "check_data_files.py"


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_data_files", TOOL)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_data_files"] = module
    # Don't leave a tools/__pycache__ behind: tests must not write inside the repo.
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


cdf = _load_tool()
MARKER = "questionme" + ":" + "private"


def check(path: str, data: bytes | str, **limits: int) -> list[str]:
    raw = data.encode() if isinstance(data, str) else data
    return [p.reason for p in cdf.check_blob(path, len(raw), lambda: raw, **limits)]


def real_quotes_csv(rows: int = 5) -> str:
    symbols = ["AA" + "PL", "MS" + "FT", "NV" + "DA", "SP" + "Y", "TS" + "LA", "AM" + "D"]
    lines = ["symbol,date,close,volume"]
    for i in range(rows):
        lines.append(
            f"{symbols[i % len(symbols)]},2026-11-{10 + i:02d},{190.25 + i:.2f},{1000 + i}"
        )
    return "\n".join(lines) + "\n"


# --- binary and database files -------------------------------------------------


@pytest.mark.parametrize(
    "name",
    [
        "questionme.db",
        "store.sqlite",
        "x.sqlite3",
        "a.parquet",
        "b.feather",
        "c.pkl",
        "d.duckdb",
        "e.xlsx",
        "f.npz",
    ],
)
def test_database_and_binary_data_files_are_blocked(name: str) -> None:
    assert any("database or binary data" in r for r in check(f"src/{name}", b"\x00\x01"))


@pytest.mark.parametrize("name", ["questionme.db-wal", "questionme.db-shm", "store.sqlite-journal"])
def test_sqlite_sidecars_are_blocked(name: str) -> None:
    assert check(name, b"\x00")


def test_sqlite_is_detected_by_content_whatever_the_name(tmp_path: Path) -> None:
    db = tmp_path / "innocent.txt"
    with sqlite3.connect(db) as conn:
        conn.execute("create table t (x)")
    reasons = check("docs/innocent.txt", db.read_bytes())
    assert any("SQLite database" in r for r in reasons)


def test_parquet_magic_is_detected() -> None:
    assert any("Parquet" in r for r in check("notes.bin", b"PAR1" + b"\x00" * 20))


def test_fake_fixture_folder_may_hold_data_files() -> None:
    assert check("tests/fixtures/fake/store.sqlite", b"SQLite format 3\x00") == []
    assert check("tests/fixtures/fake/quotes.csv", real_quotes_csv()) == []


# --- secret files ---------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        ".env.local",
        "config/.env.production",
        "keys/server.pem",
        "id_ed25519",
        "deploy.key",
        "cert.p12",
        ".netrc",
        "credentials.json",
        "client_secret_123.apps.googleusercontent.com.json",
        "service-account-prod.json",
        "vault.kdbx",
        "tests/fixtures/fake/.env",
    ],
)
def test_secret_files_are_blocked_everywhere(path: str) -> None:
    assert any("secret or credentials" in r for r in check(path, "x=1\n"))


@pytest.mark.parametrize(
    "path", [".env.example", "config/settings.toml.template", "id_ed25519.pub", "keys.md"]
)
def test_templates_and_public_keys_pass(path: str) -> None:
    assert check(path, "QUESTIONME_MODEL=mock\n") == []


# --- size limits ----------------------------------------------------------------


def test_text_data_over_the_limit_is_blocked() -> None:
    big = "a,b\n" + "1,2\n" * 70_000
    assert any("over the 256 KB limit" in r for r in check("data/x.csv", big))
    assert check("data/x.csv", big, max_data_kb=1024) == []


def test_signed_planted_runs_skip_only_the_data_size_limit() -> None:
    big = '{"payload":"' + "a" * (300 * 1024) + '"}\n'
    assert check("src/questionme/planted/published/x--y.json", big) == []
    # Only .json in that folder; the hard limit and the market-data rule still apply.
    assert any("over the 256 KB limit" in r for r in check("src/questionme/planted/x.json", big))
    assert any("over the 256 KB limit" in r for r in check("data/published/x.json", big))
    huge = b"#" * (1024 * 1024 + 1)
    signed = "src/questionme/planted/published/x--y.json"
    assert any("limit for any file" in r for r in check(signed, huge))
    quotes = real_quotes_csv(40)
    beside = "src/questionme/planted/published/x.csv"
    assert any("real market data" in r for r in check(beside, quotes))


def test_any_file_over_the_hard_limit_is_blocked_except_uv_lock() -> None:
    blob = b"#" * (1024 * 1024 + 1)
    assert any("limit for any file" in r for r in check("README.md", blob))
    assert any("limit for any file" in r for r in check("tests/fixtures/fake/huge.md", blob))
    assert check("uv.lock", blob) == []


# --- market data heuristics -----------------------------------------------------


def test_csv_with_real_tickers_and_prices_is_blocked() -> None:
    reasons = check("examples/quotes.csv", real_quotes_csv(1))
    assert any("real market data" in r for r in reasons)


def test_unlabelled_rows_need_three_hits() -> None:
    row = "AA" + "PL" + " 190.25 call"
    two = f"{row}\n{row}\n"
    assert check("notes.tsv", two.replace(" ", "\t")) == []
    assert any("3 rows" in r for r in check("notes.tsv", (two + row + "\n").replace(" ", "\t")))


def test_fake_tickers_pass_anywhere() -> None:
    csv_text = "symbol,close\nZZA,101.25\nFAKEB,55.50\nDEMO,12.00\nTESTX,9.99\n"
    assert check("examples/demo/quotes.csv", csv_text) == []


def test_non_market_csv_passes() -> None:
    csv_text = (
        "id,name,score\n1,alpha,0.91\n2,beta,0.87\n3,gamma,0.50\nUSD,EUR,1.08\nCALL,PUT,2.50\n"
    )
    assert check("tests/data/scores.csv", csv_text) == []


def test_rates_by_currency_pass() -> None:
    csv_text = (
        "currency,rate_3m,source\nNZD,0.0330,bank bill\nMXN,0.0700,TIIE\n"
        "CNH,0.0150,SHIBOR\nSEK,0.0250,STIBOR\nZAR,0.0750,JIBAR\n"
    )
    assert check("examples/demo/rates.csv", csv_text) == []


def test_json_record_with_symbol_and_price_is_blocked() -> None:
    doc = {"picks": [{"symbol": "NV" + "DA", "strike": 150, "fill_price": "3.40", "side": "call"}]}
    assert any("real market data" in r for r in check("src/picks.json", json.dumps(doc)))


def test_json_quote_map_is_blocked() -> None:
    doc = {"AA" + "PL": 190.12, "MS" + "FT": 411.3, "SP" + "Y": 601.5}
    assert check("src/quotes.json", json.dumps(doc))


def test_jsonl_records_are_checked_per_line() -> None:
    lines = [json.dumps({"ticker": "TS" + "LA", "close": 251.4}), "not json", ""]
    assert check("logs.jsonl", "\n".join(lines))


def test_json_without_market_records_passes() -> None:
    doc = {"name": "questionme", "symbol": "QM", "version": "0.0.1", "max_tokens": 4096}
    assert check("src/questionme/packs/core/pack.json", json.dumps(doc)) == []
    assert check("broken.json", "{not valid") == []


def test_json_with_fake_tickers_passes() -> None:
    doc = [{"symbol": "ZZA", "close": 10.5}, {"symbol": "FAKEQ", "close": 11.25}]
    assert check("src/questionme/packs/x/example.json", json.dumps(doc)) == []


# --- private marker -------------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [MARKER, f"# {MARKER}", f"<!-- {MARKER} -->", f"// {MARKER}", f"  -- {MARKER}  "],
)
def test_private_marker_line_is_blocked_everywhere(line: str) -> None:
    text = f"first\n{line}\nlast\n"
    assert any("private companion repo" in r for r in check("docs/anything.md", text))
    assert any("private companion repo" in r for r in check("tests/fixtures/fake/x.yaml", text))


def test_marker_mentioned_inline_is_fine() -> None:
    assert check("docs/privacy.md", f"Files carry a `{MARKER}` line.\n") == []


def test_ordinary_source_passes() -> None:
    assert check("src/questionme/cli.py", "print('hello')\n") == []
    assert check("tools/check_data_files.py", TOOL.read_bytes()) == []


# --- command line: files, --all and --commits -------------------------------------


def _git(repo: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env
    ).stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "README.md").write_text("hello\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def run_tool(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL), *args], cwd=repo, capture_output=True, text=True
    )


def test_cli_passes_clean_files_and_blocks_bad_ones(repo: Path) -> None:
    assert run_tool(repo, "README.md").returncode == 0
    (repo / "quotes.csv").write_text(real_quotes_csv())
    result = run_tool(repo, "README.md", "quotes.csv")
    assert result.returncode == 1
    assert "quotes.csv: looks like real market data" in result.stderr
    assert "docs/privacy.md" in result.stderr


def test_cli_resolves_paths_from_a_subdirectory(repo: Path) -> None:
    sub = repo / "pkg"
    sub.mkdir()
    (sub / ".env").write_text("A=1\n")
    result = subprocess.run(
        [sys.executable, str(TOOL), ".env"], cwd=sub, capture_output=True, text=True
    )
    assert result.returncode == 1
    assert "pkg/.env" in result.stderr


def test_cli_all_checks_tracked_files(repo: Path) -> None:
    assert run_tool(repo, "--all").returncode == 0
    (repo / "store.db").write_bytes(b"SQLite format 3\x00")
    _git(repo, "add", "-f", "store.db")
    result = run_tool(repo, "--all")
    assert result.returncode == 1
    assert "store.db" in result.stderr


def test_cli_commits_catches_a_file_added_then_deleted(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD").strip()
    (repo / "quotes.csv").write_text(real_quotes_csv())
    _git(repo, "add", "quotes.csv")
    _git(repo, "commit", "-q", "-m", "oops")
    _git(repo, "rm", "-q", "quotes.csv")
    _git(repo, "commit", "-q", "-m", "remove it")
    assert run_tool(repo, "--all").returncode == 0  # gone from HEAD...
    result = run_tool(repo, "--commits", f"{base}..HEAD")
    assert result.returncode == 1  # ...but still in the pushed history
    assert "quotes.csv" in result.stderr
    assert "in commit" in result.stderr


def test_cli_commits_handles_renames_and_the_root_commit(repo: Path) -> None:
    (repo / "a.txt").write_text("fine\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-q", "-m", "a")
    _git(repo, "mv", "a.txt", "b.sqlite")
    _git(repo, "commit", "-q", "-m", "rename")
    result = run_tool(repo, "--commits", "HEAD")  # whole history, root commit included
    assert result.returncode == 1
    assert "b.sqlite" in result.stderr


# --- audit regressions ------------------------------------------------------------


def test_json_with_a_byte_order_mark_is_still_checked() -> None:
    doc = "﻿" + json.dumps([{"symbol": "AA" + "PL", "close": 190.1}])
    assert any("real market data" in r for r in check("x.json", doc.encode("utf-8")))


@pytest.mark.parametrize(
    "name", ["store.duckdb.wal", "q.csv.gz", "dump.zip", "x.tar", "a.7z", "b.zst", "c.xz"]
)
def test_wal_files_and_archives_are_blocked(name: str) -> None:
    assert check(f"data/{name}", b"\x00\x01\x02")


@pytest.mark.parametrize(
    "head",
    [
        b"\x1f\x8b\x08\x00",
        b"PK\x03\x04",
        b"BZh91AY&SY",
        b"\xfd7zXZ\x00",
        b"\x28\xb5\x2f\xfd",
        b"7z\xbc\xaf\x27\x1c",
    ],
    ids=["gzip", "zip", "bzip2", "xz", "zstd", "7z"],
)
def test_archives_are_detected_by_content(head: bytes) -> None:
    assert any("archive" in r for r in check("notes.txt", head + b"\x00" * 16))


def test_text_that_starts_like_bzip2_is_not_an_archive() -> None:
    assert check("notes.txt", b"BZhello world\n") == []


def test_whole_number_prices_count_in_labelled_csv_columns() -> None:
    text = "symbol,date,close\n" + "AA" + "PL,2026-11-20,190\n" + "NV" + "DA,2026-11-21,145\n"
    assert any("real market data" in r for r in check("q.csv", text))
    # ...but a zero or a non-price column does not.
    assert check("q.csv", "symbol,close\n" + "AA" + "PL,0\n") == []


def test_cli_commits_checks_files_added_in_a_merge_commit(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD").strip()
    _git(repo, "checkout", "-q", "-b", "side")
    (repo / "side.txt").write_text("side\n")
    _git(repo, "add", "side.txt")
    _git(repo, "commit", "-q", "-m", "side")
    _git(repo, "checkout", "-q", "main")
    (repo / "main.txt").write_text("main\n")
    _git(repo, "add", "main.txt")
    _git(repo, "commit", "-q", "-m", "main")
    _git(repo, "merge", "-q", "--no-ff", "--no-commit", "side")
    (repo / "data.db").write_bytes(b"SQLite format 3\x00")
    _git(repo, "add", "-f", "data.db")
    _git(repo, "commit", "-q", "-m", "evil merge")
    _git(repo, "rm", "-q", "data.db")
    _git(repo, "commit", "-q", "-m", "hide it")
    result = run_tool(repo, "--commits", f"{base}..HEAD")
    assert result.returncode == 1
    assert "data.db" in result.stderr


# --- broker statements and exports -------------------------------------------------


@pytest.mark.parametrize("name", ["history.ofx", "Statement.QFX", "x.qbo", "y.qif"])
def test_broker_statement_files_are_blocked(name: str) -> None:
    assert any("broker statement" in r for r in check(f"docs/{name}", "anything"))


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("export.txt", "OFXHEADER:100\nDATA:OFXSGML\n<OFX>\n"),
        ("export", '<?xml version="1.0"?>\n<?OFX OFXHEADER="200"?>\n<OFX></OFX>\n'),
        ("flex.xml", '<FlexQueryResponse queryName="q" type="AF">\n<FlexStatements count="1">'),
        ("money.dat", "!Type:Invst\nD12/01/2026\n"),
    ],
)
def test_broker_statements_under_another_name_are_found_by_content(name: str, content: str) -> None:
    assert any("statement" in r for r in check(f"notes/{name}", content))


def test_code_and_docs_that_mention_the_formats_pass() -> None:
    source = 'if text.startswith("OFXHEADER:"):\n    return "<FlexQueryResponse"\n'
    assert check("src/questionme/brokers/importers/ofx.py", source) == []
    assert check("docs/brokers.md", "Look for OFXHEADER: and <OFX> in the file.\n") == []


def test_fake_broker_statements_may_live_in_the_fake_folder() -> None:
    assert check("tests/fixtures/fake/brokers/statement.ofx", "OFXHEADER:100\n<OFX>") == []


@pytest.mark.parametrize(
    "symbol",
    [
        "AA" + "PL" + "  270115P00035000",
        "AA" + "PL" + "270115P00035000",
        "." + "AA" + "PL" + "270115P35",
        "-" + "AA" + "PL" + "270115C150",
        "AA" + "PL" + " 01/15/2027 35.00 P",
    ],
)
def test_option_symbols_count_as_tickers_by_their_root(symbol: str) -> None:
    csv_text = f"Symbol,TradePrice\n{symbol},1.62\n"
    assert any("real market data" in r for r in check("exports/flex.csv", csv_text))


def test_fake_option_symbols_pass() -> None:
    csv_text = "Symbol,TradePrice\nFAKE  270115P00035000,1.62\nZZTP270115C00010000,0.50\n"
    assert check("examples/fills.csv", csv_text) == []


@pytest.mark.parametrize(
    ("ticker_col", "price_col"),
    [("Symbol", "Avg Price"), ("Underlying Symbol", "Average Price"), ("Symbol", "TradePrice")],
)
def test_broker_export_columns_are_recognised(ticker_col: str, price_col: str) -> None:
    csv_text = f"{ticker_col},{price_col}\n{'NV' + 'DA'},3.40\n"
    assert any("real market data" in r for r in check("exports/orders.csv", csv_text))


# A made-up ticker the guard treats as real (not FAKE/DEMO/TEST/ZZ), in one-trade exports.
MADE_UP = "QM" + "XY"


@pytest.mark.parametrize(
    ("name", "content"),
    [
        (
            "schwab.csv",
            '"Transactions  for account XXXX-1234 as of 12/04/2026"\n'
            '"Date","Action","Symbol","Description","Quantity","Price","Fees & Comm","Amount"\n'
            f'"12/01/2026","Buy","{MADE_UP}","X CORP","10","$12.00","","-$120.00"\n',
        ),
        (
            "fidelity.csv",
            "Run Date,Account,Action,Symbol,Security Description,Quantity,Price ($)\n"
            f"12/01/2026,Brokerage,YOU BOUGHT,{MADE_UP},X CORP,10,12.00\n",
        ),
        (
            "etrade.csv",
            "TransactionDate,TransactionType,SecurityType,Symbol,Quantity,Amount,Price\n"
            f"12/01/26,Bought,EQ,{MADE_UP},10,-120,12\n",
        ),
        (
            "ibkr.csv",
            "Statement,Header,Field Name,Field Value\n"
            "Trades,Header,DataDiscriminator,Asset Category,Currency,Symbol,Date/Time,"
            "Quantity,T. Price\n"
            f'Trades,Data,Order,Stocks,USD,{MADE_UP},"2026-12-01, 09:45:03",10,12\n',
        ),
        (
            "tasty.csv",
            "Date,Type,Action,Symbol,Root Symbol,Underlying Symbol,Expiration Date,Strike Price\n"
            f"2026-12-01,Trade,BUY_TO_OPEN,{MADE_UP},{MADE_UP},{MADE_UP},,\n",
        ),
        (
            "webull.csv",
            "Name,Symbol,Side,Status,Filled,Total Qty,Price,Avg Price\n"
            f"X Corp,{MADE_UP},Buy,Filled,10,10,@12.00,12.00\n",
        ),
        (
            "robinhood.csv",
            "Activity Date,Process Date,Settle Date,Instrument,Description,Trans Code\n"
            f"12/1/2026,12/1/2026,12/2/2026,{MADE_UP},X Corp,Buy\n",
        ),
        # The same exports saved as text, and the ones without a fixed first column.
        (
            "ibkr_flex.txt",
            '"ClientAccountID","AssetClass","Symbol","Buy/Sell","Quantity","TradePrice"\n'
            f'"U0000000","STK","{MADE_UP}","BUY","10","12.5"\n',
        ),
        (
            "flex_reordered.csv",
            f'"Symbol","Quantity","Buy/Sell","IBCommission"\n"{MADE_UP}","10","BUY","-1"\n',
        ),
        (
            "tasty.txt",
            "Date,Type,Sub Type,Action,Symbol,Instrument Type,Description,Value,Quantity\n"
            f"2026-12-01,Trade,Buy to Open,BUY_TO_OPEN,{MADE_UP},Equity,x,-120,10\n",
        ),
        (
            "webull_orders.txt",
            f"[Order Entry 1]\n  [Order Details]\n    Symbol:  {MADE_UP}\n"
            "    Position Intent:    BUY_TO_OPEN\n",
        ),
        (
            "alpaca.json",
            f'[{{"activity_type":"FILL","symbol":"{MADE_UP}","side":"buy","qty":"2",'
            '"price":"0.35"}]',
        ),
    ],
)
def test_short_broker_exports_are_blocked_by_their_headers(name: str, content: str) -> None:
    assert check(f"exports/{name}", content), f"{name} was let through"


def test_a_header_after_a_banner_and_negative_prices_count() -> None:
    csv_text = f"My export\n\nSymbol,T. Price\n{MADE_UP},-12.00\n"
    assert any("real market data" in r for r in check("exports/fills.csv", csv_text))
