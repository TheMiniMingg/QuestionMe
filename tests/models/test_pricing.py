from __future__ import annotations

from decimal import Decimal

import pytest

from questionme.models.base import Pricing, Usage
from questionme.models.pricing import (
    FALLBACK_PRICES,
    FREE,
    KNOWN_PRICES,
    PriceEntry,
    PriceOverrideSpec,
    PriceTable,
    is_local_url,
)


def test_known_model_costs_match_the_published_rate() -> None:
    entry = PriceTable().lookup("anthropic", "claude-opus-5-5")
    assert entry is not None
    usage = Usage(input_tokens=1_000_000, output_tokens=1_000_000)
    assert entry.cost(usage) == Decimal("24.000000")  # $4 in + $20 out


def test_cache_reads_and_writes_use_their_own_rates() -> None:
    entry = PriceTable().lookup("anthropic", "claude-opus-5-5")
    assert entry is not None
    usage = Usage(
        input_tokens=0,
        output_tokens=0,
        cached_input_tokens=1_000_000,
        cache_write_input_tokens=1_000_000,
    )
    # reads $0.20, writes 1.25 x $4 = $5
    assert entry.cost(usage) == Decimal("5.200000")


def test_dated_snapshot_matches_its_base_entry() -> None:
    table = PriceTable()
    assert table.lookup("openai", "gpt-4o-2024-08-06") is KNOWN_PRICES["openai"]["gpt-4o"]
    assert table.lookup("openai", "gpt-5.4-mini-20260101") is KNOWN_PRICES["openai"]["gpt-5.4-mini"]


def test_long_context_tier_applies_above_the_threshold() -> None:
    entry = KNOWN_PRICES["openai"]["gpt-5.4"]
    short = Usage(input_tokens=272_000, output_tokens=0)
    long = Usage(input_tokens=272_001, output_tokens=0)
    assert entry.cost(short) == Decimal("0.680000")  # 272k x $2.50
    assert entry.cost(long) == Decimal("1.360005")  # 272,001 x $5.00, rounded up


def test_unknown_model_gets_the_high_fallback_and_is_an_estimate() -> None:
    entry, estimate = PriceTable().lookup_or_fallback("anthropic", "claude-unknown-9")
    assert estimate is True
    assert entry is FALLBACK_PRICES["anthropic"]
    priciest = max(e.base.output_per_mtok for e in KNOWN_PRICES["anthropic"].values())
    assert entry.base.output_per_mtok >= priciest


def test_local_compatible_server_is_free_but_remote_is_not() -> None:
    table = PriceTable()
    assert table.lookup("openai_compatible", "llama", base_url="http://localhost:11434/v1") is FREE
    assert table.lookup("openai_compatible", "llama", base_url="http://127.0.0.1:1234/v1") is FREE
    assert (
        table.lookup("openai_compatible", "llama", base_url="https://openrouter.ai/api/v1") is None
    )


def test_overrides_win_over_the_built_in_table() -> None:
    custom = PriceEntry(Pricing(input_per_mtok=Decimal(1), output_per_mtok=Decimal(1)))
    table = PriceTable.with_overrides([PriceOverrideSpec("anthropic", "claude-opus-5-5", custom)])
    assert table.lookup("anthropic", "claude-opus-5-5") is custom


@pytest.mark.parametrize(
    ("url", "local"),
    [
        ("http://localhost:11434/v1", True),
        ("http://[::1]:8000/v1", True),
        ("http://127.0.0.2/v1", True),
        ("http://192.168.1.5/v1", False),
        ("https://api.example.com/v1", False),
        (None, False),
        ("not a url", False),
    ],
)
def test_is_local_url(url: str | None, local: bool) -> None:
    assert is_local_url(url) is local


def test_every_listed_price_is_sane() -> None:
    for provider, models in KNOWN_PRICES.items():
        for model, entry in models.items():
            assert entry.base.output_per_mtok >= entry.base.input_per_mtok, (provider, model)
            if entry.long_context is not None:
                assert entry.long_context.input_per_mtok >= entry.base.input_per_mtok
