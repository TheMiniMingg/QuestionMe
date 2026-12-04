"""Calculations against published or independently computed reference values.

Sources are named next to each value. Tolerances are stated per test; numerical methods
(trees, Monte Carlo, optimisers) get looser ones than closed forms.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pytest

from questionme.calc import registry

R = registry(plugins=False)


def run(name: str, **inputs: Any) -> Any:
    return R.get(name)(inputs)


# --- options -----------------------------------------------------------------------------


def test_black_scholes_hull_example() -> None:
    # Hull, Options, Futures and Other Derivatives, example 15.6: S=42 K=40 r=10% vol=20% T=0.5
    base = {"spot": 42, "strike": 40, "time_to_expiry": 0.5, "rate": 0.1, "vol": 0.2}
    assert run("options.black_scholes", **base, option_type="call").price == pytest.approx(
        4.7594, abs=1e-4
    )
    assert run("options.black_scholes", **base, option_type="put").price == pytest.approx(
        0.8086, abs=1e-4
    )


@pytest.mark.parametrize("kind", ["call", "put"])
def test_black_scholes_greeks_match_finite_differences(kind: str) -> None:
    base = {"spot": 100, "strike": 95, "time_to_expiry": 0.75, "rate": 0.03, "vol": 0.3,
            "dividend_yield": 0.01, "option_type": kind}  # fmt: skip
    g = run("options.black_scholes", **base)

    def price(**kw) -> float:
        return run("options.black_scholes", **{**base, **kw}).price

    h = 1e-3
    assert g.delta == pytest.approx((price(spot=100 + h) - price(spot=100 - h)) / (2 * h), rel=1e-5)
    assert g.gamma == pytest.approx(
        (price(spot=100 + h) - 2 * g.price + price(spot=100 - h)) / h**2, rel=1e-3
    )
    assert g.vega == pytest.approx((price(vol=0.3 + h) - price(vol=0.3 - h)) / (2 * h), rel=1e-5)
    assert g.rho == pytest.approx((price(rate=0.03 + h) - price(rate=0.03 - h)) / (2 * h), rel=1e-4)


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize(("rate", "q"), [(0.0, 0.0), (0.04, 0.04), (0.03, 0.05)])
def test_black_scholes_rho_when_carry_is_zero_or_negative(kind: str, rate: float, q: float) -> None:
    # Focused audit: rho used the futures formula (-t x price) whenever r == q, which gave a
    # call the wrong sign. Rho is d price / d r with the dividend yield held fixed.
    base = {"spot": 100, "strike": 100, "time_to_expiry": 0.5, "vol": 0.25,
            "dividend_yield": q, "option_type": kind}  # fmt: skip
    g = run("options.black_scholes", **base, rate=rate)
    h = 1e-4
    up = run("options.black_scholes", **base, rate=rate + h).price
    dn = run("options.black_scholes", **base, rate=rate - h).price
    assert g.rho == pytest.approx((up - dn) / (2 * h), rel=1e-5)
    assert (g.rho > 0) == (kind == "call")


@pytest.mark.parametrize("kind", ["call", "put"])
def test_black76_rho_is_minus_t_times_price(kind: str) -> None:
    base = {"forward": 100, "strike": 95, "time_to_expiry": 0.5, "vol": 0.25, "option_type": kind}
    g = run("options.black76", **base, rate=0.04)
    h = 1e-4
    up = run("options.black76", **base, rate=0.04 + h).price
    dn = run("options.black76", **base, rate=0.04 - h).price
    assert g.rho == pytest.approx((up - dn) / (2 * h), rel=1e-5)
    assert g.rho == pytest.approx(-0.5 * g.price, rel=1e-12)


def test_put_call_parity_with_dividend_yield() -> None:
    base = {"spot": 100, "strike": 110, "time_to_expiry": 1.0, "rate": 0.05, "vol": 0.25,
            "dividend_yield": 0.02}  # fmt: skip
    c = run("options.black_scholes", **base, option_type="call").price
    p = run("options.black_scholes", **base, option_type="put").price
    assert c - p == pytest.approx(100 * math.exp(-0.02) - 110 * math.exp(-0.05), abs=1e-10)


def test_black76_parity() -> None:
    base = {"forward": 100, "strike": 95, "time_to_expiry": 0.5, "rate": 0.04, "vol": 0.25}
    c = run("options.black76", **base, option_type="call").price
    p = run("options.black76", **base, option_type="put").price
    assert c - p == pytest.approx(math.exp(-0.02) * 5, abs=1e-10)


def test_american_put_hull_example() -> None:
    # Hull example 21.1: S=K=50, r=10%, vol=40%, T=5 months; converged value about 4.28
    out = run("options.binomial_american", spot=50, strike=50, time_to_expiry=5 / 12, rate=0.1,
              vol=0.4, option_type="put", steps=2000)  # fmt: skip
    assert out.american_price == pytest.approx(4.28, abs=0.01)
    assert out.american_price > out.european_price


def test_american_call_without_dividends_equals_european() -> None:
    out = run("options.binomial_american", spot=100, strike=100, time_to_expiry=1, rate=0.05,
              vol=0.2, option_type="call", steps=2000)  # fmt: skip
    assert out.american_price == pytest.approx(out.black_scholes_price, abs=0.01)


def test_implied_vol_round_trip() -> None:
    p = run("options.black_scholes", spot=100, strike=105, time_to_expiry=0.4, rate=0.02,
            vol=0.27, option_type="put").price  # fmt: skip
    iv = run("options.implied_volatility", price=p, spot=100, strike=105, time_to_expiry=0.4,
             rate=0.02, option_type="put")  # fmt: skip
    assert iv.implied_vol == pytest.approx(0.27, abs=1e-6)


def test_tree_convergence_european_reference_is_black_scholes() -> None:
    out = run("options.tree_convergence", spot=100, strike=100, time_to_expiry=0.5, rate=0.04,
              vol=0.25, option_type="call", american=False, step_counts=[100, 400, 1600],
              tick_size=0.01)  # fmt: skip
    bs = run("options.black_scholes", spot=100, strike=100, time_to_expiry=0.5, rate=0.04,
             vol=0.25, option_type="call").price  # fmt: skip
    assert out.reference_price == pytest.approx(bs)
    assert abs(out.table[-1].error_vs_reference) < abs(out.table[0].error_vs_reference)
    assert out.smallest_steps_within_tolerance is not None


def test_explicit_grid_stability() -> None:
    common = {"spot": 100, "strike": 100, "time_to_expiry": 0.5, "rate": 0.04, "vol": 0.25,
              "option_type": "put", "space_steps": 100}  # fmt: skip
    ok = run("options.fd_stability_check", **common, time_steps=2000)
    assert not ok.explicit_scheme_unstable
    assert ok.error is not None
    assert abs(ok.error) < 0.05
    bad = run("options.fd_stability_check", **common, time_steps=100)
    assert bad.explicit_scheme_unstable
    assert bad.blew_up or bad.error is None or abs(bad.error) > 1
    assert bad.min_time_steps_needed == ok.min_time_steps_needed


def test_fd_greeks_common_random_numbers() -> None:
    base = {"spot": 100, "strike": 100, "time_to_expiry": 0.5, "rate": 0.04, "vol": 0.25,
            "option_type": "call", "greek": "delta", "method": "monte_carlo", "paths": 50_000,
            "relative_bumps": [1e-3]}  # fmt: skip
    crn = run("options.finite_difference_greeks", **base, common_random_numbers=True)
    fresh = run("options.finite_difference_greeks", **base, common_random_numbers=False)
    assert crn.rows[0].abs_error < 0.01
    assert fresh.rows[0].abs_error > 10 * crn.rows[0].abs_error


def test_implied_density_recovers_lognormal() -> None:
    s, t, r, v = 100.0, 0.5, 0.02, 0.25
    strikes = list(np.arange(40.0, 220.0, 0.5))
    calls = [
        run("options.black_scholes", spot=s, strike=k, time_to_expiry=t, rate=r, vol=v,
            option_type="call").price
        for k in strikes
    ]  # fmt: skip
    out = run("options.implied_density", strikes=strikes, call_prices=calls, time_to_expiry=t,
              rate=r)  # fmt: skip
    assert out.total_probability == pytest.approx(1.0, abs=1e-6)
    assert out.butterfly_violations == 0
    mu = math.log(s) + (r - v * v / 2) * t
    sd = v * math.sqrt(t)
    for p in out.points[::40]:
        k = p.strike
        true = math.exp(-((math.log(k) - mu) ** 2) / (2 * sd * sd)) / (
            k * sd * math.sqrt(2 * math.pi)
        )
        assert p.density == pytest.approx(true, abs=2e-5)


def test_implied_density_mass_counts_the_tails() -> None:
    # Focused audit: density_integral was the mass between the outer strikes only, so the
    # FIN-MN-013 check (|integral - 1| > 0.01) fired on every clean chain that does not span
    # the whole distribution. The tails are priced by the outer slopes and count.
    s, t, r, v = 100.0, 0.25, 0.03, 0.3
    strikes = [80.0 + 2.5 * k for k in range(17)]  # 80 to 120: about +/-1.5 sd
    calls = [
        run("options.black_scholes", spot=s, strike=k, time_to_expiry=t, rate=r, vol=v,
            option_type="call").price
        for k in strikes
    ]  # fmt: skip
    out = run("options.implied_density", strikes=strikes, call_prices=calls, time_to_expiry=t,
              rate=r)  # fmt: skip
    assert out.interior_mass < 0.9
    assert out.prob_below_range > 0.02
    assert out.prob_above_range > 0.02
    assert out.density_integral == pytest.approx(1.0, abs=1e-9)
    assert any("outside the quoted strikes" in w for w in out.warnings)
    # A first slope steeper than -e^(-rT) breaks the vertical-spread bound: the lower tail
    # comes out negative and the mass of the implied distribution is no longer 1.
    bad = [calls[0] + 1.0, *calls[1:]]
    out = run("options.implied_density", strikes=strikes, call_prices=bad, time_to_expiry=t,
              rate=r)  # fmt: skip
    assert out.prob_below_range < 0
    assert out.density_integral > 1.01
    assert out.total_probability == pytest.approx(1.0, abs=1e-9)


def test_no_arbitrage_flags_planted_butterfly() -> None:
    q = {"spot": 100, "time_to_expiry": 0.5, "rate": 0.02, "option_type": "call"}
    out = run("options.no_arbitrage_bounds", quotes=[{**q, "strike": 95, "price": 8.0},
              {**q, "strike": 100, "price": 6.5}, {**q, "strike": 105, "price": 4.0}])  # fmt: skip
    assert out.butterfly_violations == 1
    below = run("options.no_arbitrage_bounds", quotes=[{**q, "strike": 50, "price": 40.0}])
    assert below.inputs_outside_bounds == 1


def test_no_arbitrage_american_put_spread_bound_is_not_discounted() -> None:
    # Deep in the money, both American puts are worth exercise value: 50 and 60.
    q = {"spot": 50, "time_to_expiry": 1.0, "rate": 0.05, "option_type": "put"}
    amer = [{**q, "style": "american", "strike": 100, "price": 50.0},
            {**q, "style": "american", "strike": 110, "price": 60.0}]  # fmt: skip
    assert run("options.no_arbitrage_bounds", quotes=amer).vertical_violations == 0
    euro = [{**v, "style": "european"} for v in amer]
    assert run("options.no_arbitrage_bounds", quotes=euro).vertical_violations == 1


def test_taylor_error_grows_with_move() -> None:
    leg = {"kind": "call", "quantity": -10, "strike": 100, "time_to_expiry": 0.1, "vol": 0.3,
           "entry_price": 4.0}  # fmt: skip
    out = run("options.taylor_vs_full_reval", legs=[leg], spot=100, moves=[0.01, 0.2])
    small, big = out.rows
    assert (small.first_order_error_share or 0) < (big.first_order_error_share or 0)
    assert (big.second_order_error_share or 0) < (big.first_order_error_share or 0)


# --- statistics ----------------------------------------------------------------------------


def test_wilson_matches_statsmodels() -> None:
    from statsmodels.stats.proportion import proportion_confint

    out = run("stats.wilson_interval", successes=37, trials=52)
    lo, hi = proportion_confint(37, 52, method="wilson")
    assert (out.lower, out.upper) == pytest.approx((lo, hi), abs=1e-10)


@pytest.mark.parametrize(("method", "sm_method"), [("holm", "holm"), ("fdr_bh", "fdr_bh")])
def test_multiple_testing_matches_statsmodels(method: str, sm_method: str) -> None:
    from statsmodels.stats.multitest import multipletests

    p = [0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216]
    out = run("stats.multiple_testing_correction", p_values=p, method=method)
    expected = multipletests(p, method=sm_method)[1]
    assert out.adjusted_p_values == pytest.approx(list(expected), abs=1e-12)


def test_newey_west_matches_statsmodels_hac() -> None:
    import statsmodels.api as sm

    g = np.random.default_rng(3)
    e = g.normal(size=400)
    x = np.convolve(e, np.ones(5) / 5, mode="valid") + 0.05
    out = run("stats.newey_west_tstat", values=x.tolist(), lags=6)
    res = sm.OLS(x, np.ones_like(x)).fit(cov_type="HAC", cov_kwds={"maxlags": 6})
    assert out.newey_west_se == pytest.approx(float(res.bse[0]), rel=1e-6)


def test_simpsons_paradox_kidney_stones() -> None:
    # Charig et al. (1986): treatment A wins in both strata but loses pooled
    out = run("stats.stratified_comparison", rows=[
        {"stratum": "small", "arm": "a", "successes": 81, "trials": 87},
        {"stratum": "small", "arm": "b", "successes": 234, "trials": 270},
        {"stratum": "large", "arm": "a", "successes": 192, "trials": 263},
        {"stratum": "large", "arm": "b", "successes": 55, "trials": 80},
    ])  # fmt: skip
    assert out.reversal
    assert out.subgroups_reversed == 2


def test_power_matches_cohen_table() -> None:
    # d = 0.5, two-sided alpha 5%, one-sample t: n = 34 gives power just over 0.80
    out = run("stats.power_analysis", test="one_sample_t", n=34, effect_size=0.5)
    assert out.power == pytest.approx(0.808, abs=0.005)
    assert out.n_needed == 34


def test_power_minimum_detectable_effect_at_any_n() -> None:
    # statsmodels returns a one-element array for some n; the output must still be a float
    out = run("stats.power_analysis", test="one_sample_t", n=120, effect_size=0.45,
              effect_that_matters=0.45, observed_p_value=0.5721)  # fmt: skip
    assert 0.2 < out.minimum_detectable_effect < 0.3
    assert out.can_rule_out_effect_that_matters is True


def test_clt_error_shrinks_with_n() -> None:
    small = run("stats.clt_approximation_error", distribution="lognormal", sigma=1.0, n=5,
                replications=40_000)  # fmt: skip
    big = run("stats.clt_approximation_error", distribution="lognormal", sigma=1.0, n=500,
              replications=40_000)  # fmt: skip
    assert small.relative_error > big.relative_error
    assert small.skewness == pytest.approx(6.1849, abs=1e-3)


def test_markov_stationary_distribution() -> None:
    out = run("stats.markov_chain_stats", counts=[[900, 100], [600, 400]])
    shares = [s.stationary_share for s in out.state_stats]
    assert shares == pytest.approx([6 / 7, 1 / 7], abs=1e-12)
    assert out.state_stats[0].expected_duration == pytest.approx(10.0)


def test_gamblers_ruin_closed_form() -> None:
    fair = run("stats.gamblers_ruin", mode="classic", win_probability=0.5, start_units=3,
               target_units=10)  # fmt: skip
    assert fair.prob_ruin == pytest.approx(0.7)
    r = 0.4 / 0.6
    out = run("stats.gamblers_ruin", mode="classic", win_probability=0.6, start_units=5,
              target_units=10)  # fmt: skip
    assert out.prob_ruin == pytest.approx((r**5 - r**10) / (1 - r**10), rel=1e-12)


def test_martingale_ruin_matches_simulation() -> None:
    out = run("stats.gamblers_ruin", mode="martingale", win_probability=0.48, base_stake=1,
              capital=63, rounds=300)  # fmt: skip
    assert out.max_losing_streak_affordable == 6
    g = np.random.default_rng(0)
    busts = 0
    trials = 20_000
    for _ in range(trials):
        streak = 0
        for w in g.random(300) < 0.48:
            streak = 0 if w else streak + 1
            if streak == 6:
                busts += 1
                break
    assert out.prob_ruin == pytest.approx(busts / trials, abs=0.015)


def test_tail_dependence_identifies_t_copula() -> None:
    g = np.random.default_rng(11)
    n, rho, nu = 4000, 0.5, 3
    z = g.multivariate_normal([0, 0], [[1, rho], [rho, 1]], n)
    w = np.sqrt(nu / g.chisquare(nu, n))
    t = z * w[:, None]
    out = run("stats.tail_dependence", x=t[:, 0].tolist(), y=t[:, 1].tolist())
    assert out.best_copula == "student_t"
    gauss = run("stats.tail_dependence", x=z[:, 0].tolist(), y=z[:, 1].tolist())
    assert gauss.best_copula == "gaussian"


def test_prior_share() -> None:
    out = run("stats.prior_sensitivity", model="beta_binomial", successes=12, trials=20,
              prior_alpha=30, prior_beta=10, decision_threshold=0.65)  # fmt: skip
    assert out.prior_share_of_posterior == pytest.approx(40 / 60)
    assert out.posterior.posterior_mean == pytest.approx(42 / 60)
    assert out.decision_flips_with_weak_prior  # 13/22 < 0.65 < 0.7


# --- linear algebra, optimisation, rates -------------------------------------------------


def test_higham_nearest_correlation() -> None:
    # Higham (2002), section 4: the nearest correlation matrix to [[1,1,0],[1,1,1],[0,1,1]]
    out = run("linalg.nearest_correlation", matrix=[[1, 1, 0], [1, 1, 1], [0, 1, 1]])
    expected = [[1, 0.7607, 0.1573], [0.7607, 1, 0.7607], [0.1573, 0.7607, 1]]
    assert np.allclose(out.matrix, expected, atol=1e-4)


def test_ledoit_wolf_matches_direct_formula() -> None:
    g = np.random.default_rng(5)
    x = g.normal(0, 0.01, (40, 6))
    out = run("linalg.covariance_shrinkage", returns=x.tolist())
    xc = x - x.mean(0)
    t, n = xc.shape
    s = xc.T @ xc / t
    mu = np.trace(s) / n
    d2 = np.sum((s - mu * np.eye(n)) ** 2)
    b2 = min(sum(np.sum((np.outer(r, r) - s) ** 2) for r in xc) / t**2, d2)
    assert out.shrinkage_intensity == pytest.approx(b2 / d2, rel=1e-10)


def test_hessian_classifies_double_well() -> None:
    poly = {"terms": [{"coefficient": 1, "powers": [4, 0]}, {"coefficient": -2, "powers": [2, 0]},
                      {"coefficient": 1, "powers": [0, 2]}]}  # fmt: skip
    out = run("numerics.hessian_analysis", objective=poly, search_lower=-2, search_upper=2)
    kinds = sorted((round(p.x[0], 6), p.classification) for p in out.points)
    assert kinds == [(-1.0, "minimum"), (0.0, "saddle"), (1.0, "minimum")]


def test_qp_unconstrained_matches_closed_form() -> None:
    cov = np.array([[0.04, 0.006, 0.004], [0.006, 0.09, 0.012], [0.004, 0.012, 0.0225]])
    out = run("optimize.qp_portfolio", covariance=cov.tolist(), long_only=False)
    inv1 = np.linalg.solve(cov, np.ones(3))
    assert list(out.weights.values()) == pytest.approx(list(inv1 / inv1.sum()), abs=1e-6)
    # the budget multiplier is d(min variance)/d(budget) = 2 * budget / (1' S^-1 1)
    budget = next(p for p in out.shadow_prices if p.constraint == "budget")
    assert budget.shadow_price == pytest.approx(2 / inv1.sum(), rel=1e-4)


def test_qp_cap_binds_with_positive_shadow_price() -> None:
    cov = [[0.04, 0.0, 0.0], [0.0, 0.09, 0.0], [0.0, 0.0, 0.0225]]
    out = run("optimize.qp_portfolio", covariance=cov, max_weight=0.4)
    assert out.weights["asset_2"] == pytest.approx(0.4, abs=1e-7)
    cap = next(p for p in out.shadow_prices if p.constraint == "cap:asset_2")
    assert cap.binding
    assert cap.shadow_price > 0


def test_kelly_and_log_growth() -> None:
    assert run("optimize.kelly_fraction", mode="binary", win_probability=0.6,
               payoff_ratio=1.0).full_kelly == pytest.approx(0.2)  # fmt: skip
    out = run("optimize.log_growth", fraction=0.1, outcomes=[
        {"ret": 1.0, "probability": 0.6}, {"ret": -1.0, "probability": 0.4}])  # fmt: skip
    assert out.growth_optimal_fraction == pytest.approx(0.2, abs=1e-6)
    assert out.expected_log_growth == pytest.approx(0.6 * math.log(1.1) + 0.4 * math.log(0.9))


def test_bond_price_and_shocks() -> None:
    out = run("rates.bond_analytics", coupon_rate=0.05, years_to_maturity=10,
              yield_to_maturity=0.06)  # fmt: skip
    assert out.price == pytest.approx(92.5613, abs=1e-4)
    up = next(r for r in out.shocks if r.shock_bp == 100)
    # convexity makes the second-order estimate closer than duration alone
    assert up.second_order_error_share < up.first_order_error_share  # type: ignore[operator]


def test_rate_conversion() -> None:
    out = run("rates.rate_conversion", rate=0.05,
              quoted={"compounding": "simple", "day_count": "act/360"},
              target={"compounding": "continuous", "day_count": "act/365"}, days=180)  # fmt: skip
    df = 1 / (1 + 0.05 * 180 / 360)
    assert out.discount_factor == pytest.approx(df)
    assert out.equivalent_rate == pytest.approx(-math.log(df) / (180 / 365))


def test_curve_bootstrap_reprices_par_bonds() -> None:
    ins = [{"kind": "deposit", "tenor_years": 0.5, "rate": 0.03},
           {"kind": "par_bond", "tenor_years": 1, "rate": 0.032},
           {"kind": "par_bond", "tenor_years": 2, "rate": 0.035},
           {"kind": "par_bond", "tenor_years": 3, "rate": 0.037}]  # fmt: skip
    out = run("rates.curve_bootstrap", instruments=ins, schemes=["linear_zero"],
              output_tenors=[0.5, 1.0, 1.5, 2.0, 2.5, 3.0])  # fmt: skip
    df = {p.tenor: p.discount_factor for p in out.schemes[0].points}
    for tenor, c in ((2.0, 0.035), (3.0, 0.037)):
        times = [k / 2 for k in range(1, int(tenor * 2) + 1)]
        assert sum(c / 2 * df[s] for s in times) + df[tenor] == pytest.approx(1.0, abs=1e-10)


def test_monte_carlo_within_standard_error_of_black_scholes() -> None:
    out = run("montecarlo.european_option", spot=100, strike=100, time_to_expiry=0.5, rate=0.04,
              vol=0.25, option_type="call", paths=200_000)  # fmt: skip
    assert abs(out.price - out.closed_form) < 3 * out.standard_error


def test_variance_reduction_reduces_variance() -> None:
    out = run("numerics.monte_carlo_error", estimate=1.0, standard_error=0.1, option={
        "spot": 100, "strike": 100, "time_to_expiry": 0.5, "rate": 0.04, "vol": 0.25,
        "option_type": "call", "paths": 100_000})  # fmt: skip
    ratios = {v.method: v.variance_ratio for v in out.variance_reduction}
    assert ratios["plain"] == pytest.approx(1.0)
    assert ratios["antithetic"] > 1.5
    assert ratios["control_variate"] > 2
    for v in out.variance_reduction:
        assert abs(v.estimate - out.option_exact_value) < 4 * v.standard_error  # type: ignore[operator]


# --- risk and time series ------------------------------------------------------------------


def test_kupiec_at_expected_count() -> None:
    pnl = [-2.0 if k % 100 == 0 else 0.1 for k in range(1000)]  # 10 exceedances, 10 expected
    out = run("risk.var_backtest", pnl=pnl, var_forecasts=[1.0] * 1000, confidence=0.99)
    assert out.exceedances == 10
    assert out.kupiec_pvalue == pytest.approx(1.0)
    many = run("risk.var_backtest", pnl=[-2.0 if k % 20 == 0 else 0.1 for k in range(1000)],
               var_forecasts=[1.0] * 1000, confidence=0.99)  # fmt: skip
    assert many.kupiec_pvalue < 1e-6


def test_evt_recovers_pareto_shape() -> None:
    g = np.random.default_rng(2)
    losses = (g.pareto(2.0, 20_000) + 1).tolist()  # tail index 2 -> GPD shape 0.5
    out = run("risk.evt_pot_fit", losses=losses, threshold_quantile=0.95, n_boot=60)
    assert out.shape_xi == pytest.approx(0.5, abs=0.1)
    true_q = (1 - 0.999) ** (-1 / 2.0)
    assert out.pot_quantile == pytest.approx(true_q, rel=0.15)


def test_cointegration_on_constructed_pair() -> None:
    g = np.random.default_rng(8)
    x = np.cumsum(g.normal(size=1500)) + 100
    spread = [0.0]
    for e in g.normal(size=1499):
        spread.append(0.9 * spread[-1] + e)
    y = 2 * x + np.array(spread)
    out = run("timeseries.cointegration", y=y.tolist(), x=x.tolist())
    assert out.residual_adf_pvalue < 0.01
    assert out.hedge_ratio == pytest.approx(2.0, abs=0.02)
    assert out.half_life_days == pytest.approx(math.log(2) / -math.log(0.9), rel=0.25)


def test_realised_vol_of_simulated_gbm() -> None:
    g = np.random.default_rng(4)
    r = g.normal(0, 0.2 / math.sqrt(252), 5000)
    closes = (100 * np.exp(np.cumsum(r))).tolist()
    out = run("timeseries.realised_volatility", closes=closes)
    assert out.close_to_close_full == pytest.approx(0.2, abs=0.006)


def test_cross_validation_exposes_overfitting() -> None:
    g = np.random.default_rng(9)
    n = 120
    y = (g.random(n) < 0.5).astype(int).tolist()
    x = {f"noise_{k}": g.normal(size=n).tolist() for k in range(30)}
    out = run("regression.cross_validation", y=y, x=x, scheme="kfold")
    assert out.out_of_sample_score is not None
    assert out.in_sample_score - out.out_of_sample_score > 0.1


def test_residual_diagnostics_robust_t_on_autocorrelated_errors() -> None:
    g = np.random.default_rng(1)
    n = 600
    x = np.cumsum(g.normal(size=n)) * 0.1
    e = [0.0]
    for v in g.normal(size=n - 1):
        e.append(0.8 * e[-1] + v)
    y = 0.0 * x + np.array(e)
    out = run("regression.residual_diagnostics", y=y.tolist(), x={"x": x.tolist()})
    assert out.ljung_box_pvalue < 0.01
    assert abs(out.robust_tstat or 0) < abs(out.naive_tstat or 0)


# --- money and code scans ------------------------------------------------------------------


def test_decimal_reconciliation_catches_float_equality() -> None:
    out = run("numerics.decimal_reconciliation", amounts=["0.1"] * 10, comparisons=[
        {"name": "tenth", "amounts": ["0.1", "0.2"], "expected": "0.3"}])  # fmt: skip
    assert out.exact_total == "1.0"
    assert out.float_total != 1.0
    assert out.comparisons[0].exact_equal
    assert not out.comparisons[0].float_equal


def test_float_scan() -> None:
    code = "\n".join([
        "if price == 0.3: pass",
        "if name == 'abc': pass",
        "if x == None: pass",
        "if a / b != c: pass",
        "if math.isclose(a, b): pass",
    ])  # fmt: skip
    out = run("numerics.float_comparison_scan", code=code)
    assert out.float_equality_comparisons == 2
    assert [f.line for f in out.findings] == [1, 4]
    assert out.tolerant_comparisons == 1


def test_drawdown_refuses_levels_sent_as_returns() -> None:
    """An equity curve near 1.0 sent as returns (the default kind) used to give a finite,
    plausible and wrong drawdown."""
    from questionme.calc._framework import CalcError

    dd = registry().get("risk.drawdown")
    curve = [1.0, 1.02, 0.97, 1.05, 0.9, 1.1]
    with pytest.raises(CalcError, match="kind='equity'"):
        dd({"values": curve})
    with pytest.raises(CalcError, match="below -100%"):
        dd({"values": [0.1, -1.5]})
    as_equity = dd({"values": curve, "kind": "equity"})
    assert as_equity.model_dump()["max_drawdown"] == pytest.approx(1 - 0.9 / 1.05)
    as_returns = dd({"values": [0.02, -0.05, 0.08]})
    assert as_returns.model_dump()["max_drawdown"] == pytest.approx(0.05)


def test_bond_yield_from_a_clean_price_between_coupons() -> None:
    # Focused audit: a price given between coupon dates was solved as if it were the full
    # price, so a quoted (clean) price gave the wrong yield. At 2.25 years the next
    # semi-annual coupon is 0.25 years away, so half the period has passed: accrued is half
    # of the 3.00 coupon, 1.5 per 100.
    full = run("rates.bond_analytics", coupon_rate=0.06, years_to_maturity=2.25,
               yield_to_maturity=0.05)  # fmt: skip
    assert full.accrued_interest == pytest.approx(1.5)
    assert full.clean_price == pytest.approx(full.price - 1.5)
    back = run("rates.bond_analytics", coupon_rate=0.06, years_to_maturity=2.25,
               price=full.clean_price)  # fmt: skip
    assert back.yield_to_maturity == pytest.approx(0.05, abs=1e-10)
    # On a coupon date there is nothing accrued and clean equals full.
    on = run("rates.bond_analytics", coupon_rate=0.06, years_to_maturity=2, price=101.0)
    assert on.accrued_interest == 0.0
    assert on.price == pytest.approx(101.0)


def test_bond_yield_solves_for_long_monthly_bonds_and_rejects_unreachable_prices() -> None:
    # Focused audit, pass 2: the yield search started at -99% per period, where a 30-year
    # monthly bond's discount factors underflow to zero, so the solver crashed with a Python
    # error instead of returning a yield.
    from questionme.calc._framework import CalcError

    out = run("rates.bond_analytics", coupon_rate=0.05, years_to_maturity=30, frequency=12,
              price=95.0)  # fmt: skip
    back = run("rates.bond_analytics", coupon_rate=0.05, years_to_maturity=30, frequency=12,
               yield_to_maturity=out.yield_to_maturity)  # fmt: skip
    assert back.clean_price == pytest.approx(95.0, abs=1e-9)
    assert 0.05 < out.yield_to_maturity < 0.06
    with pytest.raises(CalcError, match="no yield between -50% and 500%"):
        run("rates.bond_analytics", coupon_rate=0.05, years_to_maturity=30, frequency=12,
            price=1e-6)  # fmt: skip


def test_conditional_rate_refuses_counts_that_stall_fishers_test() -> None:
    # Focused audit, pass 2: a cell count near 1e13 kept scipy's Fisher exact test running
    # for minutes (the fuzz run stopped there). Counts are capped well below that.
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="less than or equal to 100000000"):
        run("stats.conditional_vs_base_rate", both=30 * 10**12, condition_only=20,
            outcome_only=100, neither=150)  # fmt: skip
    out = run("stats.conditional_vs_base_rate", both=100_000_000, condition_only=20,
              outcome_only=100, neither=150)  # fmt: skip
    assert 0 <= out.fisher_p <= 1


_DEGENERATE = [
    ("options.expected_move", {"spot": 100, "time_to_expiry": 0.1, "implied_vol": 0.3,
                               "strikes": [0.0, 90.0]}, "strikes must be positive"),
    ("options.tree_convergence", {"spot": 100, "strike": 100, "time_to_expiry": 0.5,
                                  "rate": 0.03, "vol": 0.3, "option_type": "put",
                                  "step_counts": [0, 50]}, "at least 2"),
    ("risk.stress_correlation", {"returns": [[0.01, 0.02]] * 19 + [[0.01]],
                                 "market": [0.01 * k for k in range(20)]}, "one value per asset"),
    ("stats.tail_dependence", {"x": [0.0] * 100, "y": [0.01 * (k % 7) for k in range(100)]},
     "need some variation"),
    ("stats.window_sensitivity", {"returns": [0.01] * 60, "window_lengths": [20],
                                  "metric": "sharpe"}, "undefined in every 20-period window"),
    ("timeseries.arima", {"values": [0.01 * (k % 5) for k in range(80)], "order": [1, -1, 0]},
     "cannot be negative"),
    ("timeseries.cointegration", {"y": [float(k) for k in range(40)], "x": [0.0] * 40},
     "need some variation"),
]  # fmt: skip


@pytest.mark.parametrize(("name", "inputs", "message"), _DEGENERATE)
def test_degenerate_inputs_get_a_message_a_person_can_act_on(
    name: str, inputs: dict[str, Any], message: str
) -> None:
    # Focused audit, pass 2: a fuzz run of every calculation found these raising bare Python
    # errors (ZeroDivisionError, "math domain error", numpy shape errors) instead of a
    # CalcError that says what to change.
    from questionme.calc._framework import CalcError

    with pytest.raises(CalcError, match=message):
        R.get(name)(inputs)


def test_touch_probability_survives_a_tiny_vol() -> None:
    # The reflection term multiplied exp(2 nu b / vol^2), which overflowed below about 1e-4
    # vol, by a normal tail that underflowed to zero; it is now added in logs.
    out = run("options.risk_neutral_probability", spot=100, strike=110, time_to_expiry=0.5,
              rate=0.04, vol=1e-9)  # fmt: skip
    assert out.prob_touch_risk_neutral == pytest.approx(0.0, abs=1e-12)
    up = run("options.risk_neutral_probability", spot=100, strike=101, time_to_expiry=0.5,
             rate=0.04, vol=1e-9)  # fmt: skip
    assert up.prob_touch_risk_neutral == pytest.approx(1.0)
    normal = run("options.risk_neutral_probability", spot=100, strike=110, time_to_expiry=0.5,
                 rate=0.04, vol=0.3)  # fmt: skip
    assert 0 < normal.prob_touch_risk_neutral < 1


def test_power_analysis_with_an_undetectable_effect_says_so() -> None:
    out = run("stats.power_analysis", test="one_sample_t", n=60, effect_size=1e-9)
    assert out.n_needed is None
    assert any("too small to detect" in w for w in out.warnings)


def test_equal_values_give_no_t_statistic_rather_than_one_near_1e16() -> None:
    # Focused audit, pass 2: a constant series (a fixed daily accrual, a stale feed) has a
    # rounding-error spread, which gave t-statistics around 1e16 that a check would read as
    # overwhelming significance.
    flat = [0.0003] * 60
    nw = run("stats.newey_west_tstat", values=flat)
    assert nw.naive_t is None
    assert nw.newey_west_t is None
    fit = run("regression.ols", y=flat, x={"m": [0.001 * (k % 9) for k in range(60)]})
    assert all(c.t_stat is None for c in fit.coefficients)
    assert any("fitted exactly" in w for w in fit.warnings)
    regimes = run("regimes.regime_split", returns=flat, labels=["a", "b"] * 30)
    assert all(r.t_stat is None for r in regimes.regimes)
    noisy = run("regression.ols", y=[0.0003 + 0.001 * ((7 * k) % 5) for k in range(60)],
                x={"m": [0.001 * (k % 9) for k in range(60)]})  # fmt: skip
    assert all(c.t_stat is not None for c in noisy.coefficients)
