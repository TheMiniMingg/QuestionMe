"""Model prices, so every call's cost is computed by code and spend caps can be enforced.

Prices are US dollars per million tokens at each provider's standard tier, as published on
:data:`PRICES_AS_OF`. Providers change prices; users can add or override entries in their
settings (``prices``), and a model with no entry is costed at a deliberately high fallback
price and flagged ``cost_is_estimate`` so a spend cap still holds.

Sources (checked 2026-12-04):

* Anthropic: https://platform.claude.com/docs/en/about-claude/pricing
* OpenAI: https://developers.openai.com/api/docs/pricing
"""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from urllib.parse import urlsplit

from questionme.models.base import Pricing, Usage

PRICES_AS_OF = "2026-12-04"

D = Decimal


@dataclass(frozen=True)
class PriceEntry:
    """Base price plus an optional long-context tier.

    When a call's whole prompt (cached and uncached) is above ``long_context_above`` input
    tokens, every token in that call is billed at ``long_context`` rates, as both providers
    do today.
    """

    base: Pricing
    long_context_above: int | None = None
    long_context: Pricing | None = None

    def for_usage(self, usage: Usage) -> Pricing:
        if (
            self.long_context is not None
            and self.long_context_above is not None
            and usage.total_input_tokens > self.long_context_above
        ):
            return self.long_context
        return self.base

    def cost(self, usage: Usage) -> Decimal:
        return self.for_usage(usage).cost(usage)


def _anthropic(
    inp: str, out: str, read: str | None = None, *, long: tuple[int, str, str] | None = None
) -> PriceEntry:
    """Anthropic: cache writes (5-minute TTL) cost 1.25x input; reads 0.1x unless stated."""
    i, o = D(inp), D(out)
    base = Pricing(
        input_per_mtok=i,
        output_per_mtok=o,
        cached_input_per_mtok=D(read) if read is not None else i / 10,
        cache_write_per_mtok=i * D("1.25"),
    )
    if long is None:
        return PriceEntry(base)
    above, li, lo = long
    li_d = D(li)
    return PriceEntry(
        base,
        above,
        Pricing(
            input_per_mtok=li_d,
            output_per_mtok=D(lo),
            cached_input_per_mtok=li_d / 10,
            cache_write_per_mtok=li_d * D("1.25"),
        ),
    )


def _openai(
    inp: str,
    cached: str | None,
    out: str,
    *,
    long: tuple[str, str | None, str] | None = None,
) -> PriceEntry:
    """OpenAI: prompts over 272K input tokens use the long-context tier where listed."""
    base = Pricing(
        input_per_mtok=D(inp),
        output_per_mtok=D(out),
        cached_input_per_mtok=D(cached) if cached is not None else D(inp),
    )
    if long is None:
        return PriceEntry(base)
    li, lc, lo = long
    return PriceEntry(
        base,
        272_000,
        Pricing(
            input_per_mtok=D(li),
            output_per_mtok=D(lo),
            cached_input_per_mtok=D(lc) if lc is not None else D(li),
        ),
    )


#: provider -> model -> price. Keys are exact model ids; dated snapshots of a listed model
#: (``gpt-4o-2024-08-06``) match their base entry.
KNOWN_PRICES: dict[str, dict[str, PriceEntry]] = {
    "anthropic": {
        "claude-fable-5-2": _anthropic("8", "40", "0.20"),
        "claude-mythos-5-2": _anthropic("8", "40", "0.20"),
        "claude-fable-5-1": _anthropic("10", "50", "0.25"),
        "claude-mythos-5-1": _anthropic("10", "50", "0.25"),
        "claude-fable-5": _anthropic("10", "50", "1"),
        "claude-opus-5-5": _anthropic("4", "20", "0.20"),
        "claude-mythos-5": _anthropic("10", "50", "1"),
        "claude-opus-5": _anthropic("5", "25"),
        "claude-opus-4-8": _anthropic("5", "25"),
        "claude-opus-4-7": _anthropic("5", "25"),
        "claude-opus-4-6": _anthropic("5", "25"),
        "claude-opus-4-5": _anthropic("5", "25"),  # deprecated, retires 2027-01-22
        "claude-sonnet-5-5": _anthropic("2", "10", "0.10"),
        "claude-sonnet-5": _anthropic("2", "10"),
        "claude-sonnet-4-6": _anthropic("3", "15"),
        # Retired on Anthropic's own API but still served by some clouds. (Opus 4 and 4.1,
        # $15/$75, are left out: the fallback must stay the highest listed price.)
        "claude-sonnet-4-5": _anthropic("3", "15"),
        "claude-sonnet-4": _anthropic("3", "15"),
        "claude-haiku-5-5": _anthropic("0.10", "0.50", long=(100_000, "0.50", "2.50")),
        "claude-haiku-4-5": _anthropic("1", "5"),
    },
    "openai": {
        "gpt-6.2-astra": _openai("8", "0.40", "40", long=("16", "0.80", "60")),
        "gpt-6.2-sol": _openai("2", "0.10", "10", long=("4", "0.20", "15")),
        "gpt-6-astra": _openai("10", "1", "50", long=("20", "2", "75")),
        "gpt-6.1-sol": _openai("2", "0.10", "10", long=("4", "0.20", "15")),
        "gpt-6.1-terra": _openai("1", "0.05", "5", long=("2", "0.10", "7.50")),
        "gpt-6-luna": _openai("0.10", "0.01", "0.50", long=("0.20", "0.02", "0.75")),
        "gpt-6-sol": _openai("2", "0.20", "10", long=("4", "0.40", "15")),
        "gpt-5.6-sol": _openai("5", "0.50", "30", long=("10", "1", "45")),
        "gpt-5.6-terra": _openai("2", "0.20", "12", long=("4", "0.40", "18")),
        "gpt-5.6-luna": _openai("0.20", "0.02", "1.20", long=("0.40", "0.04", "1.80")),
        "gpt-5.5": _openai("5", "0.50", "30", long=("10", "1", "45")),
        "gpt-5.5-pro": _openai("30", None, "180", long=("60", None, "270")),
        "gpt-5.4": _openai("2.50", "0.25", "15", long=("5", "0.50", "22.50")),
        "gpt-5.4-pro": _openai("30", None, "180", long=("60", None, "270")),
        "gpt-5.4-mini": _openai("0.75", "0.075", "4.50"),
        "gpt-5.4-nano": _openai("0.20", "0.02", "1.25"),
        "gpt-5.2": _openai("1.75", "0.175", "14"),
        "gpt-5.2-pro": _openai("21", None, "168"),
        "gpt-5.1": _openai("1.25", "0.125", "10"),
        "gpt-5": _openai("1.25", "0.125", "10"),
        "gpt-5-mini": _openai("0.25", "0.025", "2"),
        "gpt-5-nano": _openai("0.05", "0.005", "0.40"),
        "gpt-5-pro": _openai("15", None, "120"),
        "gpt-4.1": _openai("2", "0.50", "8"),
        "gpt-4.1-mini": _openai("0.40", "0.10", "1.60"),
        "gpt-4o": _openai("2.50", "1.25", "10"),
        "gpt-4o-mini": _openai("0.15", "0.075", "0.60"),
        "o3": _openai("2", "0.50", "8"),
        "o3-pro": _openai("20", None, "80"),
    },
}

#: Price used for a model with no entry: the most expensive listed model of the provider,
#: so an unknown model can never slip under a spend cap. The cost is marked an estimate.
FALLBACK_PRICES: dict[str, PriceEntry] = {
    "anthropic": _anthropic("10", "50", "1"),
    "openai": _openai("60", None, "270"),
    "openai_compatible": _openai("60", None, "270"),
}

FREE = PriceEntry(Pricing(input_per_mtok=D(0), output_per_mtok=D(0)))

#: The mock provider's made-up rate ($1 in, $2 out per million tokens), so simulated costs
#: are non-zero and easy to check.
MOCK_PRICE = PriceEntry(Pricing(input_per_mtok=D(1), output_per_mtok=D(2)))

_DATE_SUFFIX = re.compile(r"^(?P<base>.+?)(?:-\d{4}-\d{2}-\d{2}|-\d{8}|@\d{8})$")


def is_local_url(url: str | None) -> bool:
    """True when ``url`` points at this machine (a local model server)."""
    if not url:
        return False
    host = urlsplit(url).hostname
    if host is None:
        return False
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass(frozen=True)
class PriceOverrideSpec:
    """A user-supplied price (from settings), in dollars per million tokens."""

    provider: str
    model: str
    entry: PriceEntry


@dataclass
class PriceTable:
    """Looks up the price of an exact model version."""

    overrides: dict[tuple[str, str], PriceEntry] = field(default_factory=dict)
    local_free: bool = True
    """Calls to a local OpenAI-compatible server cost nothing unless a price is set."""

    @classmethod
    def with_overrides(cls, specs: Iterable[PriceOverrideSpec]) -> PriceTable:
        return cls({(s.provider, s.model): s.entry for s in specs})

    def lookup(
        self, provider: str, model: str, *, base_url: str | None = None
    ) -> PriceEntry | None:
        """The price for ``model``, or ``None`` when it is unknown."""
        for candidate in _candidates(model):
            if (provider, candidate) in self.overrides:
                return self.overrides[(provider, candidate)]
        if provider == "mock":
            # Simulated calls are priced at the mock rate whatever model name they carry.
            return MOCK_PRICE
        if provider == "openai_compatible" and self.local_free and is_local_url(base_url):
            return FREE
        table = KNOWN_PRICES.get(provider, {})
        for candidate in _candidates(model):
            if candidate in table:
                return table[candidate]
        return None

    def lookup_or_fallback(
        self, provider: str, model: str, *, base_url: str | None = None
    ) -> tuple[PriceEntry, bool]:
        """``(price, is_estimate)``. Unknown models get the provider's high fallback price."""
        entry = self.lookup(provider, model, base_url=base_url)
        if entry is not None:
            return entry, False
        return FALLBACK_PRICES.get(provider, FALLBACK_PRICES["openai_compatible"]), True


def _candidates(model: str) -> list[str]:
    out = [model]
    match = _DATE_SUFFIX.match(model)
    if match:
        out.append(match.group("base"))
    return out
