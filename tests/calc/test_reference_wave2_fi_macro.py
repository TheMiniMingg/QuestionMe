"""Reference values and identities for the wave 2 fixed income, macro, policy and regimes
calculations. Generated fake data only."""

from __future__ import annotations

import itertools
import math
from typing import Any

import numpy as np
import pytest
from scipy import stats as sps

from questionme.calc import registry
from questionme.calc._framework import CalcError

REG = registry(plugins=False)
CURVE = {"tenors": [1, 2, 5, 10, 30], "zero_rates": [0.03, 0.034, 0.04, 0.045, 0.048]}


def run(name: str, **inputs: Any) -> Any:
    return REG.get(name)(inputs)


def _curve_pv(coupon: float, years: float, freq: int = 2) -> float:
    n = math.ceil(years * freq - 1e-9)
    total = 0.0
    for k in range(n):
        t = years - (n - 1 - k) / freq
        z = float(np.interp(t, CURVE["tenors"], CURVE["zero_rates"]))
        total += (100 * coupon / freq + (100 if k == n - 1 else 0)) * math.exp(-z * t)
    return total


# --- fixed income ---------------------------------------------------------------------


def test_key_rate_durations_sum_to_parallel_duration() -> None:
    out = run(
        "rates.key_rate_durations",
        curve=CURVE,
        positions=[
            {"coupon_rate": 0.04, "years_to_maturity": 3, "quantity": 1_000_000},
            {"coupon_rate": 0.05, "years_to_maturity": 12, "quantity": 400_000},
        ],
    )
    total = sum(k.key_rate_duration for k in out.key_rates)
    assert total == pytest.approx(out.parallel_duration, rel=1e-6)
    assert out.gross_parallel_loss > 0


def test_callable_with_unreachable_call_is_the_straight_bond() -> None:
    out = run(
        "rates.callable_bond",
        curve=CURVE,
        coupon_rate=0.05,
        years_to_maturity=8,
        call_price=10_000,
        first_call_years=2,
    )
    assert out.price == pytest.approx(out.straight_price, abs=1e-9)
    # The calibrated tree reprices the straight bond off the curve.
    assert out.straight_price == pytest.approx(_curve_pv(0.05, 8), rel=1e-6)
    assert out.option_value == pytest.approx(0, abs=1e-9)


def test_callable_premium_bond_has_negative_convexity() -> None:
    out = run(
        "rates.callable_bond",
        curve=CURVE,
        coupon_rate=0.07,
        years_to_maturity=10,
        call_price=100,
        first_call_years=1,
    )
    assert out.price < out.straight_price
    assert out.effective_duration < out.straight_effective_duration
    assert out.effective_convexity < 0 < out.straight_effective_convexity


def test_merton_matches_hull_example() -> None:
    # Hull, Options, Futures and Other Derivatives: E=3, sigma_E=80%, D=10, r=5%, T=1.
    out = run(
        "credit.merton_model",
        equity_value=3,
        equity_vol=0.8,
        debt_face=10,
        risk_free_rate=0.05,
        horizon_years=1,
    )
    assert out.asset_value == pytest.approx(12.40, abs=0.01)
    assert out.asset_vol == pytest.approx(0.2123, abs=0.001)
    assert out.risk_neutral_default_probability == pytest.approx(0.127, abs=0.001)


def test_credit_triangle() -> None:
    out = run("credit.spread_implied_default", spread_bp=200, recovery=0.4, horizon_years=5)
    assert out.hazard_rate == pytest.approx(0.02 / 0.6)
    assert out.cumulative_default_probability == pytest.approx(1 - math.exp(-5 * 0.02 / 0.6))


def test_constant_duration_fund_recovers_in_d_dy_over_y() -> None:
    out = run("rates.constant_duration_fund", starting_yield=0.04, duration=5, rate_shock_bp=100)
    assert out.value_after_shock == pytest.approx(100 * math.exp(-0.05))
    assert out.years_to_recover_value == pytest.approx(5 * 0.01 / 0.05)
    assert out.years_to_match_unshocked_path == pytest.approx(5)


def test_maturity_wall_arithmetic() -> None:
    out = run(
        "credit.maturity_wall",
        tranches=[
            {"years": 1, "amount": 100, "coupon_rate": 0.03},
            {"years": 5, "amount": 200, "coupon_rate": 0.05},
        ],
        cash=30,
        undrawn_committed=20,
        annual_free_cash_flow=10,
        ebit=40,
        market_yield=0.07,
    )
    assert out.debt_due_24m == 100
    assert out.liquidity_sources_24m == pytest.approx(30 + 20 + 2 * 10)
    assert out.interest_expense == pytest.approx(3 + 10)
    assert out.interest_after_refinancing == pytest.approx(7 + 10)


def test_covenant_headroom_is_the_tighter_covenant() -> None:
    out = run(
        "credit.covenant_headroom",
        total_debt=500,
        cash=0,
        ebitda=200,
        interest_expense=40,
        max_net_leverage=4,
        min_interest_coverage=4,
    )
    assert out.decline_to_breach_leverage == pytest.approx(1 - 2.5 / 4)
    assert out.decline_to_breach_coverage == pytest.approx(1 - 4 / 5)
    assert out.binding_covenant == "coverage"


# --- macro ----------------------------------------------------------------------------


def test_fisher_is_exact() -> None:
    out = run("macro.fisher", nominal_rate=0.06, inflation=0.03)
    assert out.real_rate == pytest.approx(1.06 / 1.03 - 1)
    assert out.approximation_error == pytest.approx(0.03 - (1.06 / 1.03 - 1))


def test_fisher_flags_inconsistent_triple() -> None:
    assert (
        run("macro.fisher", nominal_rate=0.05, real_rate=0.02, inflation=0.04).consistent is False
    )


def test_taylor_rule_reference() -> None:
    out = run("macro.taylor_rule", inflation=0.04, output_gap=0.01)
    assert out.prescription == pytest.approx(0.02 + 0.04 + 0.5 * 0.02 + 0.5 * 0.01)


def test_futures_implied_path_formula() -> None:
    # Average rate 4.40%; the old 4.50% holds through the decision day (day 10 of 30), so
    # the post-meeting rate is (4.40 - 10/30 * 4.50) * 30/20 = 4.35%.
    out = run(
        "macro.futures_implied_path",
        meeting_month_price=95.60,
        rate_before_meeting=0.045,
        meeting_day=10,
        days_in_month=30,
    )
    assert out.post_meeting_rate == pytest.approx(0.0435)
    assert out.implied_change_bp == pytest.approx(-15)
    assert out.implied_move_probability == pytest.approx(-0.6)  # negative: a cut


def test_base_effect_identity() -> None:
    g = np.random.default_rng(3)
    idx = list(100 * np.exp(np.cumsum(g.normal(0.002, 0.003, 30))))
    out = run("macro.base_effects", index_levels=idx)
    lhs = math.log(1 + out.latest_yoy) - math.log(1 + out.previous_yoy)
    assert lhs == pytest.approx(out.new_month_change - out.dropped_month_change)


def test_net_liquidity_identity() -> None:
    out = run(
        "macro.net_liquidity",
        total_assets=100,
        currency=30,
        treasury_general_account=10,
        reverse_repo=5,
        other_liabilities=5,
        asset_change=-10,
        tga_change=5,
    )
    assert out.reserves_now == pytest.approx(50)
    assert out.reserves_projected == pytest.approx(35)


# --- policy ---------------------------------------------------------------------------


def test_merger_arb_reference() -> None:
    out = run(
        "policy.merger_arb",
        offer_value=50,
        current_price=48,
        fallback_price=40,
        closing_cases=[{"label": "a", "days": 365}, {"label": "b", "days": 730}],
    )
    assert out.implied_completion_probability == pytest.approx(0.8)
    assert out.gross_spread == pytest.approx(2 / 48)
    assert out.cases[0].annualized_return == pytest.approx(50 / 48 - 1)
    assert out.cases[1].annualized_return == pytest.approx(math.sqrt(50 / 48) - 1)


def test_merger_arb_rejects_offer_below_fallback() -> None:
    with pytest.raises(CalcError):
        run(
            "policy.merger_arb",
            offer_value=40,
            current_price=45,
            fallback_price=42,
            closing_cases=[{"label": "a", "days": 90}],
        )


def test_event_study_recovers_planted_abnormal_returns() -> None:
    g = np.random.default_rng(5)
    m = g.normal(0, 0.01, 200)
    a = 0.001 + 0.8 * m
    a[145:150] += 0.01  # leak: 5% before the announcement
    a[150] += 0.03
    a[152] += 0.01
    out = run(
        "policy.event_study",
        asset_returns=list(a),
        market_returns=list(m),
        announcement_index=150,
        pre_window=10,
        post_window=5,
        entry_index=150,
    )
    assert out.beta == pytest.approx(0.8)
    assert out.car_pre == pytest.approx(0.05)
    assert out.car_event_day == pytest.approx(0.03)
    assert out.pre_announcement_move_share == pytest.approx(0.05 / 0.08)
    assert out.post_entry_abnormal_return == pytest.approx(0.01)


def test_tariff_price_rise_holds_margin() -> None:
    out = run(
        "policy.tariff_impact",
        revenue=1000,
        cogs=600,
        imported_share_of_cogs=0.5,
        tariff_rate=0.2,
    )
    assert out.tariff_cost == pytest.approx(60)
    r_new = 1000 * (1 + out.price_rise_to_hold_margin)
    assert (r_new - 660) / r_new == pytest.approx(out.gross_margin_before)
    assert out.gross_margin_full_absorption == pytest.approx(0.34)


def test_event_scenarios_loss_if_wrong() -> None:
    out = run(
        "policy.event_scenarios",
        outcomes=[
            {"name": "a", "probability": 0.7, "payoff": 100},
            {"name": "b", "probability": 0.2, "payoff": -300},
            {"name": "c", "probability": 0.1, "payoff": -50},
        ],
        account_value=10_000,
        assumed_outcome="a",
    )
    assert out.expected_value == pytest.approx(70 - 60 - 5)
    assert out.probability_of_loss == pytest.approx(0.3)
    assert out.loss_if_wrong_share == pytest.approx(0.03)


def test_exposure_scenario_profit_change() -> None:
    out = run(
        "policy.exposure_scenario",
        segments=[
            {"name": "a", "revenue": 80, "operating_margin": 0.1},
            {"name": "b", "revenue": 20, "operating_margin": 0.2},
        ],
        scenarios=[{"name": "hit", "hits": [{"segment": "b", "revenue_change": -0.5}]}],
    )
    assert out.policy_exposed_revenue_share == pytest.approx(0.2)
    assert out.scenarios[0].operating_profit_change == pytest.approx(-2)


# --- regimes --------------------------------------------------------------------------


def test_regime_split_shares_and_decay() -> None:
    out = run(
        "regimes.regime_split",
        returns=[1, 1, 2, -1, 0.5, 0.5],
        labels=["pre", "pre", "pre", "post", "post", "post"],
        before_label="pre",
        after_label="post",
    )
    assert out.total_pnl == pytest.approx(4)
    assert out.top_regime_pnl_share == pytest.approx(1.0)
    assert out.post_publication_edge_ratio == pytest.approx(0 / (4 / 3))


def test_rolling_correlation_matches_numpy() -> None:
    g = np.random.default_rng(9)
    x, y = g.normal(size=50), g.normal(size=50)
    out = run("regimes.rolling_correlation", x=list(x), y=list(y), window=20)
    assert len(out.correlations) == 31
    assert out.correlations[5] == pytest.approx(np.corrcoef(x[5:25], y[5:25])[0, 1])


def test_liquidation_horizon_arithmetic() -> None:
    out = run(
        "regimes.liquidation_horizon",
        position_shares=300_000,
        price=10,
        normal_adv=1_000_000,
        stressed_adv=250_000,
        participation=0.1,
        normal_spread_bps=10,
        stressed_spread_bps=50,
    )
    assert out.days_to_exit_normal == pytest.approx(3)
    assert out.days_to_exit_stressed == pytest.approx(12)
    assert out.spread_cost_stressed == pytest.approx(3_000_000 * 0.005 / 2)


def test_chow_matches_textbook_formula() -> None:
    g = np.random.default_rng(11)
    x = g.normal(size=80)
    y = 1 + np.where(np.arange(80) < 40, 0.5, 1.5) * x + g.normal(0, 0.5, 80)
    out = run("regimes.chow_test", y=list(y), regressors=[list(x)], break_index=40)

    def ssr(xs, ys):
        a = np.column_stack([np.ones(len(xs)), xs])
        r = ys - a @ np.linalg.lstsq(a, ys, rcond=None)[0]
        return float(r @ r)

    sp, s1, s2 = ssr(x, y), ssr(x[:40], y[:40]), ssr(x[40:], y[40:])
    f = ((sp - s1 - s2) / 2) / ((s1 + s2) / (80 - 4))
    assert out.f_stat == pytest.approx(f)
    assert out.break_p_value == pytest.approx(float(sps.f.sf(f, 2, 76)))
    assert out.ssr_split == pytest.approx(s1 + s2)


def test_searched_break_p_value_is_larger_than_naive() -> None:
    g = np.random.default_rng(12)
    x = g.normal(size=100)
    y = 1 + 0.5 * x + g.normal(0, 1, 100)  # no break
    out = run(
        "regimes.chow_test",
        y=list(y),
        regressors=[list(x)],
        break_index=50,
        search=True,
        simulations=199,
    )
    assert out.sup_f_p_value is not None
    assert out.naive_p_value_at_sup_f is not None
    assert out.sup_f_p_value > out.naive_p_value_at_sup_f


def test_markov_filter_matches_path_enumeration() -> None:
    r = [0.01, -0.03, 0.002, -0.04, 0.015]
    mu, sd = [0.005, -0.01], [0.01, 0.03]
    p = [[0.9, 0.1], [0.2, 0.8]]
    init = [0.6, 0.4]
    out = run(
        "regimes.markov_switching_filter", returns=r, means=mu, vols=sd, transition=p, initial=init
    )

    def weight(path: tuple[int, ...], upto: int) -> float:
        w = init[path[0]] * sps.norm.pdf(r[0], mu[path[0]], sd[path[0]])
        for t in range(1, upto + 1):
            w *= p[path[t - 1]][path[t]] * sps.norm.pdf(r[t], mu[path[t]], sd[path[t]])
        return float(w)

    n = len(r)
    paths = list(itertools.product([0, 1], repeat=n))
    total = sum(weight(q, n - 1) for q in paths)
    for t in range(n):
        smooth1 = sum(weight(q, n - 1) for q in paths if q[t] == 1) / total
        assert out.smoothed[t][1] == pytest.approx(smooth1, rel=1e-9)
        sub = list(itertools.product([0, 1], repeat=t + 1))
        filt1 = sum(weight(q, t) for q in sub if q[t] == 1) / sum(weight(q, t) for q in sub)
        assert out.filtered[t][1] == pytest.approx(filt1, rel=1e-9)
    assert out.log_likelihood == pytest.approx(math.log(total))


def test_stop_fills_at_open_through_a_gap() -> None:
    close = [100, 104, 106, 95, 96]
    open_ = [100, 101, 105, 95, 95]
    high = [100, 105, 107, 96, 97]
    low = [99, 100, 104, 94, 94]
    out = run(
        "regimes.stop_gap_scan",
        open=open_,
        high=high,
        low=low,
        close=close,
        stop_pct=0.05,
        reenter=False,
    )
    assert out.n_stops == 1
    e = out.events[0]
    assert e.day == 3
    assert e.stop_price == pytest.approx(106 * 0.95)
    assert e.fill_price == 95
    assert e.gapped
    assert out.worst_gap_through_stop == pytest.approx((100.7 - 95) / 100.7)


def test_chow_rejects_a_regressor_constant_on_one_side() -> None:
    x = [0.0] * 20 + [float(v) for v in range(20)]
    y = [1.0 + 0.1 * k for k in range(40)]
    with pytest.raises(CalcError):
        run("regimes.chow_test", y=y, regressors=[x], break_index=20)


def test_markov_smoothed_last_equals_filtered_last() -> None:
    g = np.random.default_rng(4)
    out = run(
        "regimes.markov_switching_filter",
        returns=list(g.normal(0, 0.01, 50)),
        means=[0.001, -0.002],
        vols=[0.008, 0.02],
        transition=[[0.95, 0.05], [0.1, 0.9]],
    )
    assert out.smoothed[-1] == pytest.approx(out.filtered[-1])
    assert all(sum(row) == pytest.approx(1) for row in out.smoothed)


def test_stop_scan_without_reentry_stops_once() -> None:
    close = [100, 90, 80, 70]
    out = run(
        "regimes.stop_gap_scan",
        open=close,
        high=close,
        low=close,
        close=close,
        stop_pct=0.05,
        reenter=False,
    )
    assert out.n_stops == 1
