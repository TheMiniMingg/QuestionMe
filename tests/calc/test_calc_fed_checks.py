"""Pack checks fed by their own tested calculations, end to end (focused math audit).

A check's tool facts are read from the calculation's top-level output keys, so these run the
calculation on clean and on broken inputs and evaluate the check on what it returns.
"""

from __future__ import annotations

from typing import Any

from questionme.calc import registry
from questionme.packs.base import CheckOutcome
from questionme.packs.loader import builtin_pack_dirs, load_packs

R = registry(plugins=False)
CHECKS = {c.id: c for p in load_packs(builtin_pack_dirs()) for c in p.checks()}


def run(name: str, **inputs: Any) -> dict[str, Any]:
    return R.get(name)(inputs).model_dump()


def _chain(bump_first: float = 0.0) -> dict[str, Any]:
    strikes = [80.0 + 2.5 * k for k in range(17)]
    calls = [
        run("options.black_scholes", spot=100, strike=k, time_to_expiry=0.25, rate=0.03,
            vol=0.3, option_type="call")["price"]
        for k in strikes
    ]  # fmt: skip
    calls[0] += bump_first
    return {"strikes": strikes, "call_prices": calls, "time_to_expiry": 0.25, "rate": 0.03}


def test_density_check_is_clear_on_a_clean_chain_that_does_not_span_the_tails() -> None:
    out = run("options.implied_density", **_chain())
    facts = {k: out[k] for k in ("density_integral", "min_density_ratio")}
    assert CHECKS["FIN-MN-013"].evaluate(facts).outcome is CheckOutcome.CLEAR


def test_density_check_triggers_when_a_tail_breaks_the_spread_bound() -> None:
    out = run("options.implied_density", **_chain(bump_first=1.0))
    facts = {k: out[k] for k in ("density_integral", "min_density_ratio")}
    assert CHECKS["FIN-MN-013"].evaluate(facts).outcome is CheckOutcome.TRIGGERED
