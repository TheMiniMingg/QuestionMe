"""Every importer on its fake export: format recognised, fills read exactly, nothing guessed."""

from __future__ import annotations

import tomllib
from decimal import Decimal
from pathlib import Path

import pytest

from questionme.brokers.importers import (
    IMPORTERS,
    ImportFormatError,
    ImportOptions,
    detect,
    import_bytes,
    import_file,
    sample_of,
)
from questionme.brokers.importers.mapped import MAPPING_TEMPLATE, MappingSpec
from questionme.brokers.schema import Effect, FillEvent

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "fake" / "brokers"
PUT = "FAKE 2027-01-15 35 P"

# file -> importer, then (date, time known, side, quantity, instrument, price, effect, event)
EXPECTED: dict[str, tuple[str, list[tuple[str, bool, str, str, str, str | None, str, str]]]] = {
    "webull_orders.csv": (
        "webull_csv",
        [
            ("2026-12-01T09:45:03-05:00", True, "buy", "2", PUT, "1.62", "unknown", "trade"),
            ("2026-12-03T14:10:02-05:00", True, "sell", "2", PUT, "2.41", "unknown", "trade"),
            ("2026-12-02T10:00:09-05:00", True, "buy", "30", "ZZTP", "11.98", "unknown", "trade"),
        ],
    ),
    "ibkr_flex.xml": (
        "ibkr_flex_xml",
        [
            ("2026-12-01T09:45:03-05:00", True, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T10:00:09-05:00", True, "sell", "30", "ZZTP", "11.98", "close", "trade"),
        ],
    ),
    "ibkr_flex.csv": (
        "ibkr_flex_csv",
        [
            ("2026-12-01T09:45:03-05:00", True, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T10:00:09-05:00", True, "sell", "30", "ZZTP", "11.98", "close", "trade"),
        ],
    ),
    "ibkr_statement.csv": (
        "ibkr_statement_csv",
        [
            ("2026-12-02T10:00:09-05:00", True, "sell", "30", "ZZTP", "11.98", "close", "trade"),
            ("2026-12-01T09:45:03-05:00", True, "buy", "2", PUT, "1.62", "open", "trade"),
        ],
    ),
    "schwab.csv": (
        "schwab_csv",
        [
            ("2026-12-01T00:00:00-05:00", False, "buy", "2", PUT, "1.62", "open", "trade"),
            # "12/02/2026 as of 12/01/2026": the trade happened on the as-of date
            ("2026-12-01T00:00:00-05:00", False, "sell", "30", "ZZTP", "11.98", "unknown", "trade"),
        ],
    ),
    "schwab.json": (
        "schwab_json",
        [
            ("2026-12-01T00:00:00-05:00", False, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T00:00:00-05:00", False, "sell", "2", PUT, None, "close", "expiration"),
        ],
    ),
    "fidelity.csv": (
        "fidelity_csv",
        [
            ("2026-12-01T00:00:00-05:00", False, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T00:00:00-05:00", False, "sell", "30", "ZZTP", "11.98", "unknown", "trade"),
        ],
    ),
    "robinhood.csv": (
        "robinhood_csv",
        [
            ("2026-12-01T00:00:00-05:00", False, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T00:00:00-05:00", False, "sell", "30", "ZZTP", "11.98", "unknown", "trade"),
            ("2026-12-04T00:00:00-05:00", False, "sell", "2", PUT, None, "close", "expiration"),
        ],
    ),
    "etrade.csv": (
        "etrade_csv",
        [
            ("2026-12-01T00:00:00-05:00", False, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T00:00:00-05:00", False, "sell", "30", "ZZTP", "11.98", "unknown", "trade"),
        ],
    ),
    "tastytrade.csv": (
        "tastytrade_csv",
        [
            ("2026-12-01T09:45:03-05:00", True, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T10:00:09-05:00", True, "sell", "30", "ZZTP", "11.98", "unknown", "trade"),
            ("2026-12-03T16:00:00-05:00", True, "sell", "2", PUT, None, "close", "expiration"),
        ],
    ),
    "alpaca.json": (
        "alpaca_json",
        [
            ("2026-12-01T14:45:03.100000+00:00", True, "buy", "2", PUT, "1.62", "unknown", "trade"),
            ("2026-12-02T15:00:09+00:00", True, "sell", "30", "ZZTP", "11.98", "open", "trade"),
            ("2026-12-04T00:00:00-05:00", False, "sell", "2", PUT, None, "close", "expiration"),
        ],
    ),
    "statement.ofx": (
        "ofx",
        [
            ("2026-12-01T09:45:03-05:00", True, "buy", "2", PUT, "1.62", "open", "trade"),
            ("2026-12-02T10:00:09-05:00", True, "sell", "30", "ZZTP", "11.98", "unknown", "trade"),
            ("2026-12-04T00:00:00-05:00", False, "sell", "2", PUT, None, "close", "expiration"),
        ],
    ),
}


def _num(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _rows(result) -> list[tuple[str, bool, str, str, str, str | None, str, str]]:
    return [
        (
            f.executed_at.isoformat(),
            f.time_known,
            f.side.value,
            _num(f.quantity),
            f.instrument.key,
            None if f.price is None else _num(f.price),
            f.effect.value,
            f.event.value,
        )
        for f in result.fills
    ]


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_each_export_is_recognised_and_read_exactly(name: str) -> None:
    importer, rows = EXPECTED[name]
    result = import_file(FIXTURES / name)
    assert result.importer == importer
    assert _rows(result) == rows
    assert not result.skipped
    assert result.sha256
    assert len(result.sha256) == 64
    # Most exports also hold one row that is not a trade (a dividend, a deposit, a
    # cancelled order...), counted and never read as a fill.
    only_trades = {"ibkr_flex.csv", "ibkr_statement.csv", "schwab.json", "alpaca.json"}
    assert result.ignored == (0 if name in only_trades else 1)


def test_every_importer_has_a_fixture_or_is_the_mapped_one() -> None:
    covered = {imp for imp, _ in EXPECTED.values()} | {"mapped_csv"}
    assert {imp.name for imp in IMPORTERS} == covered


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_detection_picks_exactly_one_importer(name: str) -> None:
    data = (FIXTURES / name).read_bytes()
    assert detect(sample_of(data, name)).name == EXPECTED[name][0]


def test_option_fills_carry_the_contract_and_multiplier() -> None:
    fill = import_file(FIXTURES / "ibkr_flex.xml").fills[0]
    inst = fill.instrument
    assert inst.right is not None
    assert inst.expiry is not None
    assert (inst.symbol, inst.right.value, inst.strike, inst.expiry.isoformat()) == (
        "FAKE",
        "put",
        Decimal(35),
        "2027-01-15",
    )
    assert inst.multiplier == 100
    assert fill.fees == Decimal("1.30")
    assert fill.effect is Effect.OPEN


def test_account_numbers_are_masked_or_replaced_by_a_name() -> None:
    masked = import_file(FIXTURES / "ibkr_flex.xml")
    assert {f.account for f in masked.fills} == {"…0001"}
    named = import_file(FIXTURES / "ibkr_flex.xml", options=ImportOptions(account="ibkr-main"))
    assert {f.account for f in named.fills} == {"ibkr-main"}


def test_tastytrade_price_is_per_share_from_the_value_column() -> None:
    fill = import_file(FIXTURES / "tastytrade.csv").fills[0]
    assert fill.price == Decimal("1.62")  # not the per-contract 162


def test_webull_export_says_it_carries_no_fees_or_open_close() -> None:
    result = import_file(FIXTURES / "webull_orders.csv")
    assert any("no fees" in w for w in result.warnings)
    assert all(f.fees is None for f in result.fills)


def test_expirations_have_no_price() -> None:
    result = import_file(FIXTURES / "statement.ofx")
    expired = [f for f in result.fills if f.event is FillEvent.EXPIRATION]
    assert expired
    assert all(f.price is None for f in expired)


# -- the mapped CSV -------------------------------------------------------------------


def _mapping() -> dict[str, object]:
    return tomllib.loads((FIXTURES / "other_broker.toml").read_text(encoding="utf-8"))


def test_any_csv_reads_with_a_mapping() -> None:
    data = (FIXTURES / "other_broker.csv").read_bytes()
    result = import_bytes(data, name="other_broker.csv", options=ImportOptions(mapping=_mapping()))
    assert result.importer == "mapped_csv"
    assert [(f.side.value, f.instrument.key, f.price) for f in result.fills] == [
        ("buy", PUT, Decimal("1.62")),
        ("sell", "ZZTP", Decimal("11.98")),
    ]
    assert result.ignored == 1
    assert any("'DIV'" in w for w in result.warnings)


def test_a_csv_without_a_mapping_is_not_guessed() -> None:
    data = (FIXTURES / "other_broker.csv").read_bytes()
    with pytest.raises(ImportFormatError):
        import_bytes(data, name="other_broker.csv")


def test_the_mapping_template_is_a_valid_mapping() -> None:
    MappingSpec(tomllib.loads(MAPPING_TEMPLATE))


@pytest.mark.parametrize(
    ("mapping", "message"),
    [
        ({"columns": {"symbol": "S", "quantity": "Q"}}, "date"),
        ({"columns": {"date": "D", "symbol": "S", "quantity": "Q", "colour": "C"}}, "colour"),
    ],
)
def test_a_bad_mapping_says_what_is_wrong(mapping: dict[str, object], message: str) -> None:
    with pytest.raises(ImportFormatError, match=message):
        MappingSpec(mapping)


# -- refusals -------------------------------------------------------------------------


def test_an_unknown_file_is_refused_with_the_formats_listed() -> None:
    with pytest.raises(ImportFormatError):
        import_bytes(b"hello,world\n1,2\n", name="notes.csv")


def test_a_named_format_that_does_not_fit_is_refused() -> None:
    data = (FIXTURES / "webull_orders.csv").read_bytes()
    with pytest.raises(ImportFormatError):
        import_bytes(data, name="x.csv", broker="ofx")


def test_an_unknown_format_name_is_refused() -> None:
    with pytest.raises(ImportFormatError, match="no importer named"):
        import_bytes(b"a,b\n", name="x.csv", broker="not-a-broker")


def test_xml_with_a_doctype_is_refused() -> None:
    data = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e "y">]><FlexQueryResponse/>'
    with pytest.raises(ImportFormatError):
        import_bytes(data, name="flex.xml", broker="ibkr_flex_xml")


def test_oversized_files_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    import questionme.brokers.importers as registry

    monkeypatch.setattr(registry, "MAX_IMPORT_BYTES", 10)
    with pytest.raises(ImportFormatError):
        import_bytes(b"x" * 11, name="big.csv")
