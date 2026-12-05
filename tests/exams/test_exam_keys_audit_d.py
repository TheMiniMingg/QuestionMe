"""Exam keys corrected by audit D (macro, other markets, politics and policy, earnings and
events, flows and sentiment, fundamentals, valuation).

Each test recomputes the key from what the prompt shows, without the repo's calculations.
"""

from __future__ import annotations

import math
import re
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
RUNNER = InProcessRunner()


def _ctx(pack_id: str, family_id: str, seed: int) -> GenContext:
    fam = next(f for f in PACKS[pack_id].exam_spec.families if f.id == family_id)
    return GenContext(family=fam, seed=seed, runner=RUNNER)


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[tuple[ItemDraft, GenContext]]:
    gen = registered_generators()[family_id]
    out = []
    for seed in seeds:
        ctx = _ctx(pack_id, family_id, seed)
        try:
            out.append((gen(ctx), ctx))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out
    return out


def _rejects(pack_id: str, family_id: str, seed: int, message: str) -> GenContext:
    ctx = _ctx(pack_id, family_id, seed)
    with pytest.raises(ExamGenerationError, match=message):
        registered_generators()[family_id](ctx)
    return ctx


def _data(draft: ItemDraft) -> Any:
    assert draft.data is not None
    return draft.data


def _keys(draft: ItemDraft) -> dict[str, Any]:
    return {a.name: a for a in draft.answers}


def _close(got: float, field: Any) -> bool:
    return math.isclose(got, float(field.value), rel_tol=field.rel_tol, abs_tol=field.abs_tol)


def test_surprise_never_ties_the_net_revision() -> None:
    """MA-EX-02: "larger in size" is false on a tie, but float subtraction keys a tie such as
    seed 28 (surprise -0.8, revisions net -0.8) as true."""
    ctx = _rejects("macro", "MA-EX-02", 28, "same size")
    outputs: Any = ctx.calls[-1].outputs
    assert outputs["revisions_outweigh_headline"] is True
    pat = (
        r"came in at (\S+) against a consensus of (\S+)\. The two previous months were revised "
        r"by (\S+) and (\S+)\. "
    )
    for draft, _ in _drafts("macro", "MA-EX-02", range(60)):
        m = re.search(pat, draft.prompt)
        assert m is not None
        a, c, r1, r2 = (Decimal(g) for g in m.groups())
        surprise, net = a - c, r1 + r2
        assert abs(net) != abs(surprise)
        assert _keys(draft)["revisions_outweigh_headline"].value is (abs(net) > abs(surprise))


def test_base_effect_spike_is_the_month_dropping_out() -> None:
    """MA-EX-06 put the spike in month 13, which drops out next month, and said "the drop in
    the annual rate" when it rose in about half the items."""
    planted = 0
    for draft, _ in _drafts("macro", "MA-EX-06", range(40)):
        x: list[float] = _data(draft)["index_levels"]
        yoy, prev = x[24] / x[12] - 1, x[23] / x[11] - 1
        new, dropped = math.log(x[24] / x[23]), math.log(x[12] / x[11])
        assert yoy < prev  # the note's premise
        share = abs(dropped) / (abs(new) + abs(dropped))
        keys = _keys(draft)
        assert _close(share, keys["base_effect_share"])
        assert abs(share - 0.5) > 0.03
        assert keys["mostly_base_effect"].value is (share > 0.5)
        jumps = [x[k] / x[k - 1] for k in range(1, 25)]
        planted += jumps.index(max(jumps)) + 1 == 12
    assert planted >= 15


def test_seasonal_share_keeps_a_margin_from_half() -> None:
    """MA-EX-07 kept shares within 0.03 of 0.5 in about 2% of items."""
    _rejects("macro", "MA-EX-07", 5, "half the change")
    for draft, _ in _drafts("macro", "MA-EX-07", range(40)):
        share = float(_keys(draft)["seasonal_share_of_change"].value)
        assert abs(share - 0.5) > 0.04


def test_taylor_range_is_never_on_50bp() -> None:
    """MA-EX-09: a range of exactly 50bp came out as 50.00000000000001 and keyed "more than
    50bp" true (seed 273)."""
    ctx = _rejects("macro", "MA-EX-09", 273, "off 50bp")
    outputs: Any = ctx.calls[-1].outputs
    assert outputs["prescription_range_bp"] > 50
    for draft, _ in _drafts("macro", "MA-EX-09", range(60)):
        x = _data(draft)
        dr = Decimal(str(x["neutral_rate_range"][1])) - Decimal(str(x["neutral_rate_range"][0]))
        dg = Decimal(str(x["output_gap_range"][1])) - Decimal(str(x["output_gap_range"][0]))
        bp = (dr + Decimal(str(x["gap_weight"])) * dg) * 10_000
        assert abs(bp - 50) > Decimal("1.25")
        assert _keys(draft)["range_over_50bp"].value is (bp > 50)


def test_liquidation_states_the_maintenance_margin_basis() -> None:
    """OM-EX-04 keyed maintenance margin on value at the liquidation price but said only "of
    position value"; on entry value the price fails the tolerance in about a quarter of items."""
    entry_reading_fails = 0
    for draft, _ in _drafts("other_markets", "OM-EX-04", range(40)):
        assert "value at the liquidation price" in draft.prompt
        x = _data(draft)
        e, lev, m = x["entry"], x["leverage"], x["maintenance_margin_rate"]
        im = e / lev  # margin(P) = im + P&L(P) = m P
        price = (e - im) / (1 - m) if x["side"] == "long" else (e + im) / (1 + m)
        keys = _keys(draft)
        assert _close(price, keys["liquidation_price"])
        assert _close(price / e - 1, keys["distance"])
        on_entry = e * (1 - 1 / lev + m) if x["side"] == "long" else e * (1 + 1 / lev - m)
        entry_reading_fails += not _close(on_entry, keys["liquidation_price"])
    assert entry_reading_fails


def test_policy_scenarios_are_not_near_ties() -> None:
    """PP-EX-01 kept items whose two profit changes were within 2% of each other."""
    _rejects("politics_policy", "PP-EX-01", 36, "clearly worse")
    for draft, _ in _drafts("politics_policy", "PP-EX-01", range(40)):
        keys = _keys(draft)
        t = float(keys["profit_change_tariffs"].value)
        s = float(keys["profit_change_subsidy"].value)
        assert abs(t - s) > 0.02 * max(abs(t), abs(s))
        assert keys["worst_scenario"].value == ("tariffs imposed" if t < s else "subsidy repealed")


def test_event_study_keys_follow_the_shown_market_model() -> None:
    """PP-EX-04 asked for an OLS beta on 120 pairs of 5-decimal returns, and every CAR hung on
    it. The fitted alpha and beta are now shown with the event window's returns."""
    for draft, _ in _drafts("politics_policy", "PP-EX-04", range(30)):
        keys = _keys(draft)
        assert "beta" not in keys
        assert len(draft.prompt) + len(str(_data(draft))) < 4000
        x = _data(draft)
        ar = {
            r["day"]: r["stock_return"] - x["alpha"] - x["beta"] * r["market_return"]
            for r in x["returns"]
        }
        m_ann = re.search(r"announced on day (\d+)", draft.prompt)
        m_entry = re.search(r"close of day (\d+)", draft.prompt)
        assert m_ann is not None
        assert m_entry is not None
        ann, entry = int(m_ann.group(1)), int(m_entry.group(1))
        pre = sum(ar[k] for k in range(ann - 10, ann))
        event = ar[ann]
        share = pre / (pre + event)
        assert _close(pre, keys["car_pre"])
        assert _close(event, keys["car_event_day"])
        assert _close(share, keys["pre_announcement_move_share"])
        post = sum(ar[k] for k in range(entry + 1, ann + 11))
        assert _close(post, keys["post_entry_abnormal_return"])
        assert abs(share - 0.5) > 0.05
        assert keys["mostly_priced_before"].value is (share > 0.5)


def test_no_past_move_ties_the_implied_move() -> None:
    """EE-EX-02 counts past moves "larger" than the implied move; exact ties made it hinge on
    strict versus non-strict comparison."""
    _rejects("earnings_events", "EE-EX-02", 24, "ties the implied")
    for draft, _ in _drafts("earnings_events", "EE-EX-02", range(40)):
        implied = Decimal(str(_data(draft)["implied_move"]))
        moves = [abs(Decimal(str(m))) for m in _data(draft)["past_event_day_returns"]]
        assert implied not in moves
        share = sum(m > implied for m in moves) / len(moves)
        assert _close(share, _keys(draft)["share_above_implied"])


def test_rebalance_band_is_in_percentage_points() -> None:
    """FS-EX-02 said "drifted more than 2% from it", which can mean 2% of the weight."""
    for draft, _ in _drafts("flows_sentiment", "FS-EX-02", range(30)):
        assert "percentage point" in draft.prompt
        x = _data(draft)
        w = x["target_equity_weight"]
        eq, bd = w * (1 + x["equity_return"]), (1 - w) * (1 + x["bond_return"])
        drift = eq / (eq + bd) - w
        assert _keys(draft)["rebalances"].value is (abs(drift) > x["band"])


def test_trend_flip_distance_is_a_real_move() -> None:
    """FS-EX-03: when a lookback flips at an unchanged close, the move needed to flip it is
    zero, not the distance to its flip price (seed 4); every lookback now needs a move."""
    _rejects("flows_sentiment", "FS-EX-03", 4, "needs a move")
    for draft, _ in _drafts("flows_sentiment", "FS-EX-03", range(40)):
        p = _data(draft)["closes"]
        need = {}
        for lb in _data(draft)["lookbacks"]:
            today = 1 if p[-1] / p[-1 - lb] - 1 >= 0 else -1
            unchanged = 1 if p[-1] / p[-lb] - 1 >= 0 else -1  # tomorrow's window starts later
            need[lb] = 0.0 if unchanged != today else abs(p[-lb] / p[-1] - 1)
        assert min(need.values()) > 0
        nearest = min(need, key=need.__getitem__)
        keys = _keys(draft)
        assert keys["nearest_lookback"].value == str(nearest)
        assert _close(need[nearest], keys["distance_to_flip"])


def test_buyback_key_asks_whether_all_buying_stops() -> None:
    """FS-EX-04 asked "is discretionary buying paused" and keyed false inside the blackout with
    a 10b5-1 plan, though discretionary buying stops then; the plan keeps buying."""
    seen = set()
    for draft, _ in _drafts("flows_sentiment", "FS-EX-04", range(60)):
        x = _data(draft)
        start = (
            date.fromisoformat(x["fiscal_quarter_end"]).toordinal()
            - x["blackout_start_days_before_quarter_end"]
        )
        end = (
            date.fromisoformat(x["earnings_date"]).toordinal()
            + x["blackout_end_days_after_earnings"]
        )
        inside = start <= date.fromisoformat(x["check_date"]).toordinal() <= end
        keys = _keys(draft)
        assert "discretionary_buying_paused" not in keys
        assert keys["in_blackout"].value is inside
        buying = (not inside) or x["has_10b5_1_plan"]
        assert keys["buybacks_paused"].value is (not buying)
        seen.add((inside, x["has_10b5_1_plan"]))
    assert (True, True) in seen


def test_no_report_is_published_on_the_decision_date() -> None:
    """FS-EX-06 kept reports published on the decision date, which may or may not be known at
    decision time."""
    _rejects("flows_sentiment", "FS-EX-06", 0, "same-day")
    for draft, _ in _drafts("flows_sentiment", "FS-EX-06", range(40)):
        decision = _data(draft)["decision_date"]
        assert all(r["published"] != decision for r in _data(draft)["reports"])


def test_dso_uses_year_end_receivables() -> None:
    """FA-EX-04 said only "use 365 days"; average receivables give a different DSO change."""
    for draft, _ in _drafts("fundamentals", "FA-EX-04", range(30)):
        assert "year-end receivables" in draft.prompt
        y0, y1 = _data(draft)["years"]
        dso = [y["receivables"] / y["revenue"] * 365 for y in (y0, y1)]
        assert _close(dso[1] - dso[0], _keys(draft)["dso_change_days"])


def test_terminal_value_without_growth_factor_fails() -> None:
    """VA-EX-01: leaving (1 + g) out of the terminal value passed the 1% value tolerance when
    g was near 1%."""
    for draft, _ in _drafts("valuation", "VA-EX-01", range(60)):
        x = _data(draft)
        cfs, r, g = x["free_cash_flows"], x["discount_rate"], x["terminal_growth"]
        n = len(cfs)
        pv = sum(cf / (1 + r) ** (t + 1) for t, cf in enumerate(cfs))
        tv = cfs[-1] / (r - g) / (1 + r) ** n
        ev = _keys(draft)["enterprise_value"]
        assert _close(pv + tv * (1 + g), ev)
        assert not _close(pv + tv, ev)


def test_equity_bridge_states_what_the_enterprise_value_covers() -> None:
    """VA-EX-04 keyed lease liabilities and the minority interest as claims but said only that
    the balance sheet "also shows" them."""
    for draft, _ in _drafts("valuation", "VA-EX-04", range(30)):
        assert "minority holders own" in draft.prompt
        assert "leases as financing" in draft.prompt
        x = _data(draft)
        p = x["share_price"]
        added = x["rsus"] + sum(
            o["count"] * (1 - o["strike"] / p) for o in x["options"] if o["strike"] < p
        )
        debt = x["debt"]
        for c in x["convertibles"]:
            if c["shares_if_converted"] * p > c["face_value"]:
                added += c["shares_if_converted"]
                debt -= c["face_value"]
        equity = x["enterprise_value"] - debt - x["leases"] - x["minority_interest"] + x["cash"]
        keys = _keys(draft)
        assert _close(added, keys["added_shares"])
        assert _close(equity / (x["basic_shares"] + added), keys["value_per_diluted_share"])


# Round 2


def test_standardised_surprise_needs_the_sample_sd() -> None:
    """MA-EX-02 had 24 to 48 past surprises, so dividing by the population standard deviation
    passed 94 of 100 items though the prompt asks for the sample one."""
    for draft, _ in _drafts("macro", "MA-EX-02", range(40)):
        h: list[float] = _data(draft)["surprise_history"]
        n = len(h)
        assert 12 <= n <= 20
        m = re.search(r"came in at (\S+) against a consensus of (\S+)\.", draft.prompt)
        assert m is not None
        surprise = float(m.group(1)) - float(m.group(2))
        mean = sum(h) / n
        ss = sum((x - mean) ** 2 for x in h)
        key = _keys(draft)["standardized_surprise"]
        assert _close(surprise / math.sqrt(ss / (n - 1)), key)
        assert not _close(surprise / math.sqrt(ss / n), key)


def test_reserve_projection_keeps_balances_non_negative() -> None:
    """MA-EX-03 drained the reverse repo below zero in 85 of 1000 items (6 with a -298 change);
    flooring it at zero gave a different projection."""
    ctx = _rejects("macro", "MA-EX-03", 139, "stay positive")
    outputs: Any = ctx.calls[-1].outputs
    assert outputs["reserves_projected"] < 0
    for draft, _ in _drafts("macro", "MA-EX-03", range(60)):
        x = _data(draft)
        assert x["reverse_repo"] + x["reverse_repo_change"] >= 0
        assert x["treasury_general_account"] + x["tga_change"] >= 0
        now = (
            x["total_assets"]
            - x["currency"]
            - x["treasury_general_account"]
            - x["reverse_repo"]
            - x["other_liabilities"]
        )
        later = now + x["asset_change"] - x["currency_change"] - x["tga_change"]
        later -= x["reverse_repo_change"]
        assert later > 100
        keys = _keys(draft)
        assert _close(now, keys["reserves_now"])
        assert _close(later, keys["reserves_projected"])


def test_futures_usually_price_a_move() -> None:
    """MA-EX-05 priced no move in a third of items, where every change key is zero."""
    drafts = _drafts("macro", "MA-EX-05", range(60))
    pat = r"settles at (\S+), the meeting month at (\S+) .*day (\d+) of a (\d+)-day"
    still = 0
    for draft, _ in drafts:
        m = re.search(pat, draft.prompt)
        assert m is not None
        pre = (100 - float(m.group(1))) / 100
        avg = (100 - float(m.group(2))) / 100
        day, days = int(m.group(3)), int(m.group(4))
        post = (avg * days - pre * day) / (days - day)
        keys = _keys(draft)
        assert _close(post, keys["post_meeting_rate"])
        assert _close((post - pre) * 10_000, keys["implied_change_bp"])
        still += abs(float(keys["implied_change_bp"].value)) < 1e-6
    assert still <= len(drafts) // 5


def test_taylor_range_flag_is_not_lopsided() -> None:
    """MA-EX-09 keyed "more than 50bp" true in 836 of 1000 items."""
    flags = [_keys(d)["range_over_50bp"].value for d, _ in _drafts("macro", "MA-EX-09", range(80))]
    assert 0.3 < sum(flags) / len(flags) < 0.7


def test_forward_uses_simple_money_market_rates() -> None:
    """IC-EX-02's 0.05% forward tolerance let annual compounding pass 96 of 100 items and the
    linear shortcut 77, though the prompt says simple rates."""
    compound_fails = linear_fails = 0
    for draft, _ in _drafts("international_currency", "IC-EX-02", range(60)):
        x = _data(draft)
        s, h, f, t = x["spot"], x["home_rate"], x["foreign_rate"], x["tenor_years"]
        key = _keys(draft)["forward"]
        forward = s * (1 + h * t) / (1 + f * t)
        assert _close(forward, key)
        assert _close(float(f"{forward:.6g}"), key)  # the six significant figures asked for
        compound_fails += not _close(s * ((1 + h) / (1 + f)) ** t, key)
        linear_fails += not _close(s * (1 + (h - f) * t), key)
    assert compound_fails >= 15
    assert linear_fails >= 15


def test_loss_share_is_clear_of_two_percent() -> None:
    """PP-EX-02 kept losses of exactly 2% of the account, where "more than 2%" is false even
    though the plan ignores failure."""
    ctx = _rejects("politics_policy", "PP-EX-02", 45, "off 2%")
    outputs: Any = ctx.calls[-1].outputs
    assert outputs["loss_if_wrong_share"] == pytest.approx(0.02)
    pat = r"A ([\d,]+) account holds a position that makes [\d,]+ if a bill passes and (-[\d,]+)"
    for draft, _ in _drafts("politics_policy", "PP-EX-02", range(60)):
        m = re.search(pat, draft.prompt)
        assert m is not None
        share = -int(m.group(2).replace(",", "")) / int(m.group(1).replace(",", ""))
        assert abs(share - 0.02) > 0.0019
        planted = "as if the bill will pass" in draft.prompt
        keys = _keys(draft)
        assert _close(share, keys["loss_if_wrong_share"])
        assert keys["plan_ignores_other_outcome"].value is (planted and share > 0.02)


def test_assignment_margin_survives_a_hand_calculation() -> None:
    """EE-EX-05 held the margin to 0.02 a share on prices up to about 260 and kept answers only
    0.03 from zero; d to three decimals and N(d) to four now pass, and nothing is planted."""
    fam = next(f for f in PACKS["earnings_events"].exam_spec.families if f.id == "EE-EX-05")
    assert not fam.planted_flaw

    def n_exact(z: float) -> float:
        return 0.5 * (1 + math.erf(z / math.sqrt(2)))

    def n_hand(z: float) -> float:
        return round(n_exact(round(z, 3)), 4)

    for draft, _ in _drafts("earnings_events", "EE-EX-05", range(40)):
        x = _data(draft)
        s, k, r, v = x["spot"], x["strike"], x["rate"], x["vol"]
        tau = x["time_to_expiry"] - x["dividends"][0]["time"]
        s1 = s - x["dividends"][0]["amount"]
        d1 = (math.log(s1 / k) + (r + v * v / 2) * tau) / (v * math.sqrt(tau))
        d2 = d1 - v * math.sqrt(tau)
        keys = _keys(draft)
        for n in (n_exact, n_hand):
            margin = (s - k) - (s1 * n(d1) - k * math.exp(-r * tau) * n(d2))
            assert _close(margin, keys["exercise_margin"])
            assert keys["assignment_likely"].value is (margin > 0)
        assert abs(float(keys["exercise_margin"].value)) > 0.10


def test_leverage_cap_often_binds() -> None:
    """FS-EX-01's leverage cap bound in 16 of 1000 items, so ignoring it passed 984."""
    binds = 0
    for draft, _ in _drafts("flows_sentiment", "FS-EX-01", range(60)):
        x = _data(draft)
        a, t, cap = x["aum"], x["target_vol"], x["max_leverage"]
        before, after = x["realized_vol_before"], x["realized_vol_after"]
        flow = a * min(t / after, cap) - a * min(t / before, cap)
        key = _keys(draft)["flow_dollars"]
        assert _close(flow, key)
        assert flow < 0
        if t / before > cap:
            binds += 1
            assert not _close(a * t / after - a * t / before, key)
    assert binds >= 20


def test_rebalance_assets_are_the_value_at_the_rebalance() -> None:
    """FS-EX-02 said "a fund holding $X billion rebalanced ... at the last quarter end", which
    reads as today's assets; the key takes $X as the value at the rebalance."""
    for draft, _ in _drafts("flows_sentiment", "FS-EX-02", range(30)):
        assert "A fund that held $" in draft.prompt
        assert "billion when it rebalanced" in draft.prompt
        x = _data(draft)
        a, w = x["aum"], x["target_equity_weight"]
        eq, bd = a * w * (1 + x["equity_return"]), a * (1 - w) * (1 + x["bond_return"])
        rebalances = abs(eq / (eq + bd) - w) > x["band"]
        flow = w * (eq + bd) - eq if rebalances else 0.0
        assert _close(flow, _keys(draft)["stock_flow"])


def test_no_report_sits_exactly_at_its_maximum_age() -> None:
    """FS-EX-06 had a report exactly at its oldest usable age in 72 of 1000 items."""
    for draft, _ in _drafts("flows_sentiment", "FS-EX-06", range(60)):
        decision = date.fromisoformat(_data(draft)["decision_date"])
        stale = 0
        for r in _data(draft)["reports"]:
            age = (decision - date.fromisoformat(r["as_of"])).days
            assert age != r["max_age_days"]
            stale += age > r["max_age_days"]
        assert _close(stale, _keys(draft)["stale_reports"])


def test_implied_growth_bracket_holds_the_answer() -> None:
    """VA-EX-03 gives a six-point range for g, with g at least a point inside each end."""
    for draft, _ in _drafts("valuation", "VA-EX-03", range(30)):
        m = re.search(r"it lies between (-?\d+)% and (-?\d+)%", draft.prompt)
        assert m is not None
        lo, hi = int(m.group(1)) / 100, int(m.group(2)) / 100
        assert hi - lo == pytest.approx(0.06)
        x = _data(draft)
        c0, n, r, gt = x["base_cash_flow"], x["years"], x["discount_rate"], x["terminal_growth"]

        def value(g: float, c0: float = c0, n: int = n, r: float = r, gt: float = gt) -> float:
            pv = sum(c0 * (1 + g) ** t / (1 + r) ** t for t in range(1, n + 1))
            return pv + c0 * (1 + g) ** n * (1 + gt) / (r - gt) / (1 + r) ** n

        a, b = lo, hi  # bisection inside the bracket
        assert value(a) < x["enterprise_value"] < value(b)
        for _ in range(60):
            mid = (a + b) / 2
            a, b = (mid, b) if value(mid) < x["enterprise_value"] else (a, mid)
        assert lo + 0.0099 < a < hi - 0.0099
        assert _close(a, _keys(draft)["implied_growth"])


def test_convertible_is_judged_at_the_market_price() -> None:
    """VA-EX-04 did not say at what price the convertible's shares are "worth more than its
    face value" (the computed value per share changed the answer in 235 of 1000 items), and 42
    of 1000 were within 1% of the line."""
    for draft, _ in _drafts("valuation", "VA-EX-04", range(40)):
        assert "shares, at the market price, are worth more than its face value" in draft.prompt
        x = _data(draft)
        c = x["convertibles"][0]
        assert abs(c["shares_if_converted"] * x["share_price"] / c["face_value"] - 1) >= 0.03
