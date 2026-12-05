"""Round 4 audit, group g2 (derivatives, fixed income, options flow, execution, valuation,
international and currency, other markets): items taken from the test-taker's side.

Each test recomputes the key from what the prompt shows, with code independent of the
calculation it came from, or checks that a shortcut reading no longer passes.
"""

from __future__ import annotations

import math
import re
import statistics
from typing import Any

from scipy.optimize import brentq
from scipy.stats import norm

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import AnswerField, registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner

_PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}


def _drafts(pack_id: str, family_id: str, seeds: range | list[int]) -> list[ItemDraft]:
    fam = next(f for f in _PACKS[pack_id].exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    runner = InProcessRunner()
    out = []
    for seed in seeds:
        try:
            out.append(gen(GenContext(family=fam, seed=seed, runner=runner)))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out, f"{family_id}: no draft"
    return out


def _field(draft: ItemDraft, name: str) -> AnswerField:
    return next(a for a in draft.answers if a.name == name)


def _key(draft: ItemDraft, name: str) -> Any:
    return _field(draft, name).value


def _data(draft: ItemDraft) -> Any:
    assert draft.data is not None
    return draft.data


def _passes(draft: ItemDraft, name: str, mine: float) -> bool:
    f = _field(draft, name)
    return math.isclose(mine, float(f.value), rel_tol=f.rel_tol, abs_tol=f.abs_tol)


def _num(pattern: str, text: str) -> float:
    m = re.search(pattern, text)
    assert m, pattern
    return float(m.group(1))


def _bs(s: float, k: float, t: float, r: float, v: float, kind: str) -> float:
    d1 = (math.log(s / k) + (r + 0.5 * v * v) * t) / (v * math.sqrt(t))
    d2 = d1 - v * math.sqrt(t)
    if kind == "call":
        return float(s * norm.cdf(d1) - k * math.exp(-r * t) * norm.cdf(d2))
    return float(k * math.exp(-r * t) * norm.cdf(-d2) - s * norm.cdf(-d1))


def _bs_iv(price: float, s: float, k: float, t: float, kind: str) -> float:
    return float(brentq(lambda v: _bs(s, k, t, 0.04, v, kind) - price, 1e-4, 5.0))  # pyright: ignore[reportArgumentType]


def test_event_split_puts_the_event_in_both_expiries() -> None:
    """DV-EX-03 said the event sat "only in the front" expiry, but keyed the standard split
    with the event in both (both expire after the report). Read literally, the back IV is
    pure diffusion and every key was off."""
    for d in _drafts("derivatives", "DV-EX-03", range(1, 9)):
        p = d.prompt
        assert "event only in the front" not in p
        assert "same event variance in both expiries" in p
        t1 = _num(r"strike \d+, (\d+) days", p) / 365
        iv1 = _num(r"days, IV ([\d.]+)\)", p)
        t2 = _num(r"later expiry \((\d+) days\)", p) / 365
        iv2 = _num(r"trades at IV ([\d.]+)\.", p)
        diffusive = (iv2**2 * t2 - iv1**2 * t1) / (t2 - t1)
        event_sd = math.sqrt(iv1**2 * t1 - diffusive * t1)
        assert _passes(d, "iv_after_event", math.sqrt(diffusive))
        assert _passes(d, "expected_abs_move", event_sd * math.sqrt(2 / math.pi))
        # the "event only in the front expiry" reading: the back IV is the diffusive vol
        assert not _passes(d, "iv_after_event", iv2)


def test_smile_item_asks_only_for_the_vols_it_grades() -> None:
    """DV-EX-07 asked to back out every strike's implied vol (seven inversions, past the
    token budget) but graded two of them."""
    for d in _drafts("derivatives", "DV-EX-07", range(1, 7)):
        p = d.prompt
        assert "each strike" not in p
        quotes: Any = _data(d)["quotes"]
        far = quotes[0]
        assert f"of the {far['strike']:g} put" in p
        s = _num(r"spot ([\d.]+),", p)
        t = _num(r"\((\d+) days", p) / 365
        atm_q = min(quotes, key=lambda q: abs(q["strike"] - s * math.exp(0.04 * t)))
        atm = _bs_iv(atm_q["price"], s, atm_q["strike"], t, atm_q["option_type"])
        assert _passes(d, "atm_vol", atm)
        assert _passes(d, "iv_far_put", _bs_iv(far["price"], s, far["strike"], t, "put"))


def _merton(
    s: float, k: float, t: float, v: float, lam: float, mj: float, sj: float, kind: str
) -> float:
    kbar = math.exp(mj + sj * sj / 2) - 1
    lp = lam * (1 + kbar) * t
    total = 0.0
    for n in range(40):
        vn = math.sqrt(v * v + n * sj * sj / t)
        rn = 0.04 - lam * kbar + n * (mj + sj * sj / 2) / t
        total += math.exp(-lp) * lp**n / math.factorial(n) * _bs(s, k, t, rn, vn, kind)
    return total


def test_jump_item_asks_for_the_price_and_direction() -> None:
    """DV-EX-08 also asked for the single vol matching the Merton price: four or more
    Black-Scholes prices for the sum plus two or three for the inversion ran past the
    token budget. The price and the direction stay, from the text alone."""
    for d in _drafts("derivatives", "DV-EX-08", range(1, 9)):
        p = d.prompt
        assert {a.name for a in d.answers} == {"jump_price", "desk_underprices"}
        lam = _num(r"about ([\d.]+) jumps", p)
        mj = _num(r"mean log size of (-?[\d.]+)", p)
        sj = _num(r"standard deviation of ([\d.]+),", p)
        v = _num(r"on top of ([\d.]+) diffusive", p)
        t = _num(r"a (\d+)-day", p) / 365
        kind = "call" if "-day call" in p else "put"
        k = _num(r"struck at (\d+)", p)
        s = _num(r"spot ([\d.]+), rate", p)
        jump = _merton(s, k, t, v, lam, mj, sj, kind)
        assert _passes(d, "jump_price", jump)
        desk = _bs(s, k, t, 0.04, _num(r"Black-Scholes at ([\d.]+), the vol", p), kind)
        assert _key(d, "desk_underprices") is bool(desk < jump)


def test_fund_yield_is_the_one_before_the_shock() -> None:
    """FI-EX-08 gave the yield "when rates jump", which also reads as the new yield; the key
    grows the value at that yield plus the shock."""
    for d in _drafts("fixed_income", "FI-EX-08", range(30)):
        p = d.prompt
        assert "just before rates jump" in p
        dur = _num(r"duration at ([\d.]+) years", p)
        y0 = _num(r"yield is ([\d.]+)%", p) / 100
        dy = _num(r"jump (\d+)bp", p) / 1e4
        claim = _num(r"after ([\d.]+) years", p)
        months = 12 * dur * dy / (y0 + dy)
        assert _passes(d, "months_to_recover_value", months)
        assert not _passes(d, "months_to_recover_value", 12 * dur * dy / y0)
        assert _passes(d, "value_after_shock", 100 * math.exp(-dur * dy))
        assert abs(12 * claim - months) > 0.04 * months  # the flag has room
        assert _key(d, "claim_unsupported") is bool(12 * claim < months)


def test_callable_report_does_not_echo_the_effective_duration() -> None:
    """FI-EX-02 showed the correct report's duration as the key rounded to two decimals,
    inside the key's 0.2% tolerance."""
    for d in _drafts("fixed_income", "FI-EX-02", range(6)):
        reported = _num(r"duration as ([\d.]+)", d.prompt)
        assert not _passes(d, "effective_duration", reported)
        ed = float(_key(d, "effective_duration"))
        assert abs(abs(reported - ed) - 0.25) > 0.1
        assert _key(d, "report_duration_wrong") is bool(abs(reported - ed) > 0.25)


def test_option_order_is_not_always_a_limit_near_mid() -> None:
    """EX-EX-02 keyed "limit_near_mid" in about five items in six."""
    orders = []
    for d in _drafts("execution", "EX-EX-02", range(40)):
        quotes: Any = _data(d)["quotes"]
        spread = statistics.median(
            (q["ask"] - q["bid"]) / ((q["ask"] + q["bid"]) / 2) for q in quotes
        )
        assert _passes(d, "median_spread_pct", spread)
        high = "Urgency is high" in d.prompt
        want = "limit_at_ask" if high and spread <= 0.1 else "limit_near_mid"
        assert _key(d, "order") == want
        orders.append(want)
    assert 0.3 < orders.count("limit_at_ask") / len(orders) < 0.7


def test_markout_item_asks_for_the_60_second_markout_on_few_fills() -> None:
    """EX-EX-03 listed 16-24 fills (about 170 hand steps) and asked for markouts at every
    horizon though only the 60-second one is graded."""
    for d in _drafts("execution", "EX-EX-03", range(1, 9)):
        assert "signed 60-second markout" in d.prompt
        fills: Any = _data(d)["fills"]
        assert 10 <= len(fills) <= 14
        m = [
            (1 if f["side"] == "buy" else -1)
            * (f["mids_after"]["60s"] - f["price"])
            / f["price"]
            * 1e4
            for f in fills
        ]
        mean = statistics.mean(m)
        t = mean / (statistics.stdev(m) / math.sqrt(len(m)))
        assert _passes(d, "markout_60s_bps", mean)
        assert abs(abs(t) - 2) > 0.4
        assert _key(d, "adversely_selected") is bool(mean < 0 and t < -2)


def test_lowest_pe_is_not_usually_the_cheapest_on_justified() -> None:
    """VA-EX-05: the lowest P/E was also the cheapest on observed / justified in 84% of
    items, so naming it twice passed the second choice."""
    differ = 0
    drafts = _drafts("valuation", "VA-EX-05", range(40))
    for d in drafts:
        data: Any = _data(d)
        k = data["cost_of_equity"]
        ratio = {
            p["name"]: p["observed_pe"] / ((1 - p["growth"] / p["roe"]) / (k - p["growth"]))
            for p in data["peers"]
        }
        lowest = min(data["peers"], key=lambda p: p["observed_pe"])["name"]
        cheapest = min(ratio, key=ratio.__getitem__)
        assert _key(d, "lowest_pe") == lowest
        assert _key(d, "cheapest_justified") == cheapest
        differ += lowest != cheapest
    assert 0.3 < differ / len(drafts) < 0.7
