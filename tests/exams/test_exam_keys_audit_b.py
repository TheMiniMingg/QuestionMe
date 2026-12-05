"""Exam keys that must follow from what the prompt shows (audit B: derivatives, fixed income,
options flow, execution, portfolio risk).

Each test recomputes a key with its own arithmetic from the prompt text and data only, so a
hidden input or an unstated convention shows up as a mismatch.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import AnswerField, registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner

_PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}


def _drafts(pack_id: str, family_id: str, seeds: Iterable[int]) -> list[ItemDraft]:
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


def test_event_straddle_states_the_spot_and_the_pnl_follows() -> None:
    """DV-EX-03 hid the spot (strike = round(spot)) and keyed P/L on it."""
    for d in _drafts("derivatives", "DV-EX-03", range(1, 7)):
        p = d.prompt
        spot = _num(r"stock at ([\d.]+), no dividends", p)
        strike = _num(r"strike (\d+),", p)
        t1 = _num(r"strike \d+, (\d+) days", p) / 365
        front_iv = _num(r"days, IV ([\d.]+)\)", p)
        cost = _num(r"for ([\d.]+) a share", p)
        t2 = _num(r"later expiry \((\d+) days\)", p) / 365
        back_iv = _num(r"trades at IV ([\d.]+)\.", p)
        move = _num(r"after a ([+-][\d.]+)% move", p) / 100
        diff_var = (back_iv**2 * t2 - front_iv**2 * t1) / (t2 - t1)
        event_sd = math.sqrt(front_iv**2 * t1 - diff_var * t1)
        assert _passes(d, "expected_abs_move", event_sd * math.sqrt(2 / math.pi))
        after = math.sqrt(diff_var)
        s1, t = spot * (1 + move), t1 - 1 / 365
        pnl = 100 * (
            _bs(s1, strike, t, 0.04, after, "call") + _bs(s1, strike, t, 0.04, after, "put") - cost
        )
        assert _passes(d, "pnl_after_move", pnl)
        assert _key(d, "profitable") is bool(pnl > 0)


def test_dividend_exercise_answer_is_not_always_yes() -> None:
    """DV-EX-02 keyed assignment_likely True in 184 of 194 draws."""
    keys = [_key(d, "assignment_likely") for d in _drafts("derivatives", "DV-EX-02", range(30))]
    assert 0.3 < sum(keys) / len(keys) < 0.85


def test_short_gamma_pnl_tolerance_scales_with_the_premium() -> None:
    """DV-EX-04 allowed $1.11 on a $5,807 position (seed 11)."""
    for d in _drafts("derivatives", "DV-EX-04", range(8, 16)):
        legs: Any = _data(d)["legs"]
        premium = sum(abs(leg["quantity"]) * 100 * leg["entry_price"] for leg in legs)
        assert _field(d, "pnl_move_day1").abs_tol >= 0.005 * premium - 1e-9


def test_proxy_hedge_comes_from_the_moments_shown() -> None:
    """DV-EX-06 asked for a regression over 120-250 return pairs at 2%."""
    for d in _drafts("derivatives", "DV-EX-06", range(1, 6)):
        m: Any = _data(d)["daily_return_moments"]
        assert "stock_returns" not in _data(d)
        assert _passes(d, "hedge_ratio", m["covariance"] / m["index_variance"])
        r2 = m["covariance"] ** 2 / (m["index_variance"] * m["stock_variance"])
        assert _passes(d, "variance_removed", r2)
        assert "a loss of 500 is -500" in _field(d, "max_loss").describe


def test_barbell_twists_follow_from_repricing_the_zero_coupon_bonds() -> None:
    """FI-EX-01 needed ~84 coupon cash flows repriced per scenario."""
    keys = [2.0, 5.0, 10.0, 30.0]
    for d in _drafts("fixed_income", "FI-EX-01", range(1, 5)):
        data: Any = d.data
        curve, pos = data["zero_curve"], data["positions"]
        assert all(p["coupon_rate"] == 0 for p in pos)
        assert "modified duration" not in d.prompt
        h = _num(r"the steepener is -(\d+),", d.prompt)

        def book(shift: Any, curve: Any = curve, pos: Any = pos) -> float:
            total = 0.0
            for p in pos:
                t = p["years_to_maturity"]
                z = float(np.interp(t, curve["tenors"], curve["zero_rates"])) + shift(t)
                total += p["quantity"] * math.exp(-z * t)
            return total

        def twist(vals: list[float]) -> Any:
            return lambda t: float(np.interp(t, keys, vals)) / 1e4

        v0 = book(lambda _t: 0.0)
        for j, k in enumerate(keys):
            bump = [0.0] * 4
            bump[j] = 1.0
            dv01 = (book(twist([-x for x in bump])) - book(twist(bump))) / 2
            assert _passes(d, f"key_rate_dv01_{k:g}y", dv01)
        steep = [-h, -h / 3, h / 3, h]
        st = book(twist(steep)) - v0
        fl = book(twist([-x for x in steep])) - v0
        bf = book(twist([h, -h, -h, h])) - v0
        assert _passes(d, "pnl_steepener", st)
        assert _passes(d, "pnl_flattener", fl)
        worst = min({"steepener": st, "flattener": fl, "butterfly": bf}.items(), key=lambda x: x[1])
        assert _key(d, "worst_twist") == worst[0]


def test_callable_measures_follow_from_the_tree_prices_shown() -> None:
    """FI-EX-02 asked for a tree's convexity with its step count hidden; the report
    threshold (0.25 years) was hidden too."""
    for d in _drafts("fixed_income", "FI-EX-02", range(1, 4)):
        pr: Any = _data(d)["tree_prices_per_100"]
        p0, pd, pu, dy = pr["price_base"], pr["price_down_25bp"], pr["price_up_25bp"], 0.0025
        assert "steps a year" in d.prompt
        assert "0.25 years" in d.prompt
        ed = (pd - pu) / (2 * p0 * dy)
        ec = (pd + pu - 2 * p0) / (p0 * dy * dy)
        assert _passes(d, "effective_duration", ed)
        assert _passes(d, "effective_convexity", ec)
        # round 2: a one-sided difference passed 42% at 1%; the shown prices give ed to 1e-5
        assert _field(d, "effective_duration").rel_tol <= 0.002
        assert _key(d, "convexity_sign") == ("negative" if ec < 0 else "positive")
        reported = _num(r"duration as ([\d.]+)", d.prompt)
        assert abs(abs(reported - ed) - 0.25) > 0.1
        assert _key(d, "report_duration_wrong") is bool(abs(reported - ed) > 0.25)


def test_merton_default_probability_is_well_above_its_tolerance() -> None:
    """FI-EX-04 let an answer of 0 pass when PD < 0.002."""
    for d in _drafts("fixed_income", "FI-EX-04", range(20)):
        assert not _passes(d, "default_probability", 0.0)


def test_maturity_wall_counts_tranches_on_the_boundary() -> None:
    """FI-EX-05 counted a tranche at exactly 2.0 or 3.0 years as inside, unstated."""
    for d in _drafts("fixed_income", "FI-EX-05", range(1, 6)):
        assert "2.0 years or less" in d.prompt
        assert "3.0 years or less" in d.prompt


def test_open_interest_keys_follow_from_the_stated_definitions() -> None:
    """OF-EX-02 keyed a reading of 'closing' the prompt did not state."""
    for d in _drafts("options_flow", "OF-EX-02", range(1, 9)):
        assert "'opening' if both sides open" in d.prompt
        data: Any = d.data
        vol = data["volume"]
        doi = data["open_interest_after"] - data["open_interest_before"]
        # opening a, closing b, mixed c: a + b + c = volume, a - b = change in open interest
        feasible = [a for a in range(vol + 1) if a - doi >= 0 and vol - a - (a - doi) >= 0]
        assert _passes(d, "least_opening_contracts", min(feasible))
        assert _key(d, "could_all_be_closing") is (0 in feasible)


def test_dealer_gamma_tolerance_is_set_by_the_gross_exposure() -> None:
    """OF-EX-03 asked for a small net of large terms to 2% of the net."""
    for d in _drafts("options_flow", "OF-EX-03", range(1, 5)):
        data: Any = d.data
        s = data["spot"]
        long_calls = data["assumption"] == "dealers_long_calls_short_puts"
        gross = net = 0.0
        for k in data["strikes"]:
            for kind, oi, iv in (
                ("call", k["call_open_interest"], k["call_iv"]),
                ("put", k["put_open_interest"], k["put_iv"]),
            ):
                t = k["time_to_expiry"]
                d1 = (math.log(s / k["strike"]) + 0.5 * iv * iv * t) / (iv * math.sqrt(t))
                g = norm.pdf(d1) / (s * iv * math.sqrt(t)) * oi * 100 * s * s * 0.01
                sign = 1 if (kind == "call") == long_calls else -1
                net += sign * g
                gross += g
        assert _passes(d, "gamma_exposure_per_1pct", net)
        tol = _field(d, "gamma_exposure_per_1pct").abs_tol
        assert math.isclose(tol, 0.01 * gross, rel_tol=1e-6)
        assert abs(net) > 5 * tol


def test_shortfall_conventions_are_stated_and_keys_follow() -> None:
    """EX-EX-01 charged delay on filled shares only and missed shares from the decision
    price without saying so."""
    for d in _drafts("execution", "EX-EX-01", range(1, 6)):
        assert "filled shares only" in d.prompt
        assert "from the decision price" in d.prompt
        paper = delay = missed = 0.0
        orders: Any = _data(d)["orders"]
        for o in orders:
            sg = 1 if o["side"] == "buy" else -1
            q = sum(f["quantity"] for f in o["fills"])
            paper += o["decision_price"] * o["intended_quantity"]
            delay += sg * (o["arrival_price"] - o["decision_price"]) * q
            missed += sg * (o["close_price"] - o["decision_price"]) * (o["intended_quantity"] - q)
        assert _passes(d, "delay_bps", delay * 1e4 / paper)
        assert _passes(d, "opportunity_bps", missed * 1e4 / paper)


def test_market_order_cost_is_the_median_half_spread() -> None:
    """EX-EX-02 described an average but keyed median(spread / mid) / 2."""
    for d in _drafts("execution", "EX-EX-02", range(1, 8)):
        quotes: Any = _data(d)["quotes"]
        half = [
            (q["ask"] - (q["ask"] + q["bid"]) / 2) / ((q["ask"] + q["bid"]) / 2) for q in quotes
        ]
        assert _passes(d, "market_order_cost_pct", float(np.median(half)))
        assert "fine" not in d.prompt


def test_markout_item_is_small_enough_to_work_by_hand() -> None:
    """EX-EX-03 listed 40-120 fills."""
    for d in _drafts("execution", "EX-EX-03", range(1, 6)):
        fills: Any = _data(d)["fills"]
        assert len(fills) <= 24
        m = np.array(
            [
                (1 if f["side"] == "buy" else -1)
                * (f["mids_after"]["60s"] - f["price"])
                / f["price"]
                * 1e4
                for f in fills
            ]
        )
        t = m.mean() / (m.std(ddof=1) / math.sqrt(m.size))
        assert _passes(d, "markout_60s_bps", float(m.mean()))
        assert _key(d, "adversely_selected") is bool(m.mean() < 0 and t < -2)


def test_halt_wait_is_for_the_earliest_conflicting_job() -> None:
    """EX-EX-05 asked about the first job but keyed the first in an unsorted list."""
    for d in _drafts("execution", "EX-EX-05", range(1, 10)):
        data: Any = d.data
        halts = [
            (datetime.fromisoformat(h["halted_from"].replace("Z", "+00:00")), h["minutes"])
            for h in data["halts"]
        ]
        waits = []
        for j in data["jobs"]:
            t = datetime.fromisoformat(j["time"].replace("Z", "+00:00"))
            for start, mins in halts:
                end = start + timedelta(minutes=mins)
                if start <= t < end:
                    waits.append((t, (end - t).total_seconds()))
        assert waits
        assert _passes(d, "first_conflict_wait_seconds", min(waits)[1])


def test_leveraged_fund_is_clear_of_leverage_times_index() -> None:
    """PR-EX-02 kept draws where the fund missed L x index by 0.00005."""
    for d in _drafts("portfolio_risk", "PR-EX-02", range(15, 30)):
        data: Any = d.data
        r = np.array(data["index_daily_returns"])
        lev = data["leverage"]
        decay = float(np.prod(1 + lev * r) - 1 - lev * (np.prod(1 + r) - 1))
        assert abs(decay) > 0.002
        assert _key(d, "below_expectation") is bool(decay < 0)


# ---- round 2 -------------------------------------------------------------------------


def _bs_iv(price: float, s: float, k: float, t: float, r: float, kind: str) -> float:
    root = brentq(lambda v: _bs(s, k, t, r, v, kind) - price, 1e-4, 5.0)
    return float(root)  # pyright: ignore[reportArgumentType]


def test_american_put_price_is_european_value_plus_the_premium_shown() -> None:
    """DV-EX-01 keyed a 500-step tree price with the dividend treatment unstated."""
    seen = set()
    for d in _drafts("derivatives", "DV-EX-01", range(40)):
        p = d.prompt
        seen.add(_key(d, "model"))
        assert "discount at the risk-free rate" in p
        if _key(d, "model") != "binomial_american":
            continue
        assert "escrowed" in p
        s = _num(r"spot ([\d.]+)\)", p)
        k = _num(r"strike ([\d.]+),", p)
        t = _num(r"(\d+) days to expiry", p) / 365
        vol = _num(r"volatility ([\d.]+),", p)
        r = _num(r"risk-free rate ([\d.]+) ", p)
        amount = _num(r"with a ([\d.]+) cash dividend", p)
        t_ex = _num(r"going ex in (\d+) days", p) / 365
        premium = _num(r"same tree\) at ([\d.]+)\.", p)
        european = _bs(s - amount * math.exp(-r * t_ex), k, t, r, vol, "put")
        assert _passes(d, "price", european + premium)
        assert not _passes(d, "price", european)  # pricing it as European fails
    assert seen == {"black_scholes", "black76", "binomial_american"}


def test_early_exercise_flag_is_clear_of_the_value_after_ex_tolerance() -> None:
    """DV-EX-02 kept draws where intrinsic and the value after ex were within 2%."""
    for d in _drafts("derivatives", "DV-EX-02", range(20)):
        s = _num(r"stock at ([\d.]+),", d.prompt)
        k = _num(r"strike (\d+),", d.prompt)
        f = _field(d, "call_value_after_ex")
        band = max(f.rel_tol * float(f.value), f.abs_tol)
        assert abs((s - k) - float(f.value)) > band


def test_smile_atm_vol_is_the_listed_strike_nearest_the_forward() -> None:
    """DV-EX-07 left 'at-the-money' undefined and let a 0.001 put price set the far vol."""
    for d in _drafts("derivatives", "DV-EX-07", range(1, 9)):
        p = d.prompt
        assert "nearest the forward" in p
        s = _num(r"spot ([\d.]+),", p)
        t = _num(r"\((\d+) days", p) / 365
        quotes: Any = _data(d)["quotes"]
        fwd = s * math.exp(0.04 * t)
        atm_q = min(quotes, key=lambda q: abs(q["strike"] - fwd))
        atm = _bs_iv(atm_q["price"], s, atm_q["strike"], t, 0.04, atm_q["option_type"])
        far = quotes[0]
        assert far["price"] >= 0.05
        err = _bs(s, far["strike"], t, 0.04, atm, "put") - far["price"]
        assert _passes(d, "atm_vol", atm)
        assert _passes(d, "iv_far_put", _bs_iv(far["price"], s, far["strike"], t, 0.04, "put"))
        assert _passes(d, "flat_vol_error_far_put", err)
        assert not _passes(d, "flat_vol_error_far_put", 0.0)


def test_jump_direction_is_clear_of_the_jump_price_tolerance() -> None:
    """DV-EX-08 flagged a direction on gaps smaller than jump_price's 1% tolerance."""
    for d in _drafts("derivatives", "DV-EX-08", range(20)):
        p = d.prompt
        s = _num(r"spot ([\d.]+), rate", p)
        k = _num(r"struck at (\d+)", p)
        t = _num(r"prices a (\d+)-day", p) / 365
        vol = _num(r"Black-Scholes at ([\d.]+), the vol", p)
        kind = "call" if "-day call" in p else "put"
        desk = _bs(s, k, t, 0.04, vol, kind)
        assert not _passes(d, "jump_price", desk)
        assert _key(d, "desk_underprices") is bool(float(_key(d, "jump_price")) > desk)


def test_merton_asset_vol_follows_from_the_asset_value_shown() -> None:
    """FI-EX-04 needed a nested two-equation solve; the asset value is now given."""
    for d in _drafts("fixed_income", "FI-EX-04", range(10)):
        p = d.prompt
        e = _num(r"worth ([\d.]+) \(millions", p)
        vol_e = _num(r"with (\d+)% annual", p) / 100
        debt = _num(r"owes ([\d.]+) \(face", p)
        t = _num(r"in (\d+) years as", p)
        r = _num(r"rate is ([\d.]+)%", p) / 100
        v = _num(r"asset value at ([\d.]+) \(millions", p)

        def d1(sv: float, v: float = v, debt: float = debt, r: float = r, t: float = t) -> float:
            return (math.log(v / debt) + (r + 0.5 * sv * sv) * t) / (sv * math.sqrt(t))

        sv = vol_e * e / v
        assert not _passes(d, "asset_vol", sv)  # the N(d1) = 1 shortcut fails
        for _ in range(30):  # equity vol = N(d1) x V / E x asset vol, by fixed point
            sv = vol_e * e / (float(norm.cdf(d1(sv))) * v)
        d2 = d1(sv) - sv * math.sqrt(t)
        assert _passes(d, "asset_vol", sv)
        assert _passes(d, "distance_to_default", d2)
        assert _passes(d, "default_probability", float(norm.cdf(-d2)))


def test_maturity_wall_refinancing_window_matters() -> None:
    """FI-EX-05: refinancing only what is due within 2 years passed 59%; the gap was 0 in 45%."""
    gaps = []
    for d in _drafts("fixed_income", "FI-EX-05", range(20)):
        data: Any = d.data
        tr = data["tranches"]
        assert any(2.0 < x["years"] <= 3.0 for x in tr)
        y = data["market_yield"]
        after = sum(x["amount"] * (y if x["years"] <= 3.0 else x["coupon_rate"]) for x in tr)
        short = sum(x["amount"] * (y if x["years"] <= 2.0 else x["coupon_rate"]) for x in tr)
        assert _passes(d, "interest_after_refinancing", after)
        assert not _passes(d, "interest_after_refinancing", short)
        gaps.append(float(_key(d, "funding_gap")) > 0)
    assert 0.4 < sum(gaps) / len(gaps) < 0.9


def test_covenant_decisions_keep_a_margin() -> None:
    """FI-EX-06 seed 43: stress 0.15 against a leverage breach at 0.14921."""
    for d in _drafts("fixed_income", "FI-EX-06", range(40, 60)):
        lev = float(_key(d, "decline_to_breach_leverage"))
        cov = float(_key(d, "decline_to_breach_coverage"))
        data: Any = d.data
        assert abs(lev - cov) > 0.01
        assert abs(data["stress_ebitda_decline"] - min(lev, cov)) > 0.01


def test_zero_coupon_carry_and_breakeven_follow_from_the_curve() -> None:
    """FI-EX-07 needed two repricings of up to 20 cash flows and a root search."""
    for d in _drafts("fixed_income", "FI-EX-07", range(1, 9)):
        data: Any = d.data
        curve = data["zero_curve"]
        big_t = _num(r"Hold a (\d+)-year zero-coupon", d.prompt)
        h = _num(r"nothing before\) for ([\d.]+) year", d.prompt)

        def z(x: float, curve: Any = curve) -> float:
            return float(np.interp(x, curve["tenors"], curve["zero_rates"]))

        log_ret = z(big_t) * big_t - z(big_t - h) * (big_t - h)
        be = log_ret / (big_t - h) * 1e4
        changes = np.array(data["yield_changes_bp"])
        assert changes.size == 12
        assert _passes(d, "carry_rolldown_return", math.exp(log_ret) - 1)
        assert _passes(d, "breakeven_yield_rise_bp", be)
        assert _passes(d, "breakeven_in_sd", be / changes.std(ddof=1))
        assert not _passes(d, "breakeven_in_sd", be / changes.std(ddof=0))
        # duration estimate: simple return over the remaining life
        assert not _passes(d, "breakeven_yield_rise_bp", math.expm1(log_ret) / (big_t - h) * 1e4)


def test_barbell_worst_twist_takes_every_value() -> None:
    """FI-EX-01 never keyed the steepener."""
    worst = {_key(d, "worst_twist") for d in _drafts("fixed_income", "FI-EX-01", range(30))}
    assert worst == {"steepener", "flattener", "butterfly"}


def test_dealer_gamma_largest_strike_nets_call_and_put() -> None:
    """OF-EX-03 keyed the net per strike without saying so, over seven strikes."""
    for d in _drafts("options_flow", "OF-EX-03", range(1, 7)):
        data: Any = d.data
        assert len(data["strikes"]) == 5
        assert "net of its call and put terms" in d.prompt
        s = data["spot"]
        long_calls = data["assumption"] == "dealers_long_calls_short_puts"
        per = {}
        for k in data["strikes"]:
            t = k["time_to_expiry"]
            net = 0.0
            for kind, oi, iv in (
                ("call", k["call_open_interest"], k["call_iv"]),
                ("put", k["put_open_interest"], k["put_iv"]),
            ):
                d1 = (math.log(s / k["strike"]) + 0.5 * iv * iv * t) / (iv * math.sqrt(t))
                g = norm.pdf(d1) / (s * iv * math.sqrt(t)) * oi * 100 * s * s * 0.01
                net += (1 if (kind == "call") == long_calls else -1) * g
            per[k["strike"]] = net
        assert _key(d, "largest_strike") == f"{max(per, key=lambda x: abs(per[x])):g}"


def test_flow_exposure_is_not_the_premium_ranking() -> None:
    """OF-EX-04: ranking by premium gave the key 278 times in 300."""
    agree = []
    for d in _drafts("options_flow", "OF-EX-04", range(40)):
        data: Any = d.data
        s, vol, t = data["spot"], data["volatility"], data["days_to_expiry"] / 365
        exposure = {}
        for x in data["trades"]:
            d1 = (math.log(s / x["strike"]) + 0.5 * vol * vol * t) / (vol * math.sqrt(t))
            assert _passes(d, f"delta_{x['trade'].lower()}", float(norm.cdf(d1)))
            exposure[x["trade"]] = float(norm.cdf(d1)) * x["contracts"]
        assert _key(d, "larger_exposure") == max(exposure, key=lambda x: exposure[x])
        by_premium = max(data["trades"], key=lambda x: x["premium_paid"])["trade"]
        agree.append(by_premium == _key(d, "larger_exposure"))
    assert 0.3 < sum(agree) / len(agree) < 0.75


def test_wilson_bounds_reject_the_wald_interval() -> None:
    """OF-EX-05: the Wald interval passed both bounds 45 times in 100 at 1%."""
    for d in _drafts("options_flow", "OF-EX-05", range(20)):
        data: Any = d.data
        n, k, z = data["alerts"], data["worked"], 1.96
        p = k / n
        c = (p + z * z / (2 * n)) / (1 + z * z / n)
        h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        assert _passes(d, "lower", c - h)
        assert _passes(d, "upper", c + h)
        w = z * math.sqrt(p * (1 - p) / n)
        assert not (_passes(d, "lower", p - w) and _passes(d, "upper", p + w))


def test_fill_rule_log_is_short() -> None:
    """EX-EX-04 listed up to 60 orders (prompts to 7,066 characters)."""
    for d in _drafts("execution", "EX-EX-04", range(10)):
        orders: Any = _data(d)["orders"]
        assert len(orders) <= 25
        through = 0.0
        for o in orders:
            sg = 1 if o["side"] == "buy" else -1
            if sg * (o["limit_price"] - o["best_price_reached"]) >= 0.01 - 1e-9:
                through += sg * (o["exit_price"] - o["limit_price"]) * o["quantity"]
        assert _passes(d, "pnl_trade_through", through)


def test_leveraged_fund_is_short_and_far_from_leverage_times_index() -> None:
    """PR-EX-02 ran up to 40 days; 7 in 100 missed L x index by under 2% of the return."""
    for d in _drafts("portfolio_risk", "PR-EX-02", range(10)):
        data: Any = d.data
        r = np.array(data["index_daily_returns"])
        lev = data["leverage"]
        assert r.size <= 20
        assert _passes(d, "fund_return", float(np.prod(1 + lev * r) - 1))
        assert not _passes(d, "fund_return", lev * float(np.prod(1 + r) - 1))


def test_drawdown_depends_on_the_order_of_peak_and_trough() -> None:
    """PR-EX-04: the order-blind (max - min) / max passed 79 times in 100."""
    blind = []
    for d in _drafts("portfolio_risk", "PR-EX-04", range(20)):
        eq = np.array(_data(d)["equity"])
        peak = np.maximum.accumulate(eq)
        assert _passes(d, "max_drawdown", float(((peak - eq) / peak).max()))
        blind.append(_passes(d, "max_drawdown", float((eq.max() - eq.min()) / eq.max())))
    assert sum(blind) / len(blind) < 0.5
