"""Wave 3 equity calculations against hand-worked values."""

from __future__ import annotations

import pytest

from calc_examples_wave3_equities import EXAMPLES
from questionme.calc import CalcError, registry

REG = registry(plugins=False)


def run(name: str, inputs: dict) -> dict:
    return REG.get(name)(inputs).model_dump()


# --- fundamentals ----------------------------------------------------------------------


def test_sbc_dilution_counts_buybacks_that_only_offset_pay() -> None:
    out = run("fundamentals.sbc_dilution", EXAMPLES["fundamentals.sbc_dilution"])
    assert out["share_count_change"] == pytest.approx(0.04)
    assert out["net_dilution_per_period"] == pytest.approx(1.04**0.5 - 1)
    assert out["sbc_total"] == 65
    assert out["fcf_after_sbc"] == 250 - 65
    assert out["sbc_share_of_fcf"] == pytest.approx(65 / 250)
    assert out["buybacks_to_sbc"] == pytest.approx(90 / 65)
    assert out["buybacks_absorbed_by_dilution"] is True
    assert out["buyback_share_of_fcf"] == pytest.approx(90 / 250)
    # Yearly by default; quarters compound to a year.
    assert out["net_dilution_per_year"] == pytest.approx(out["net_dilution_per_period"])
    q = run(
        "fundamentals.sbc_dilution",
        {**EXAMPLES["fundamentals.sbc_dilution"], "periods_per_year": 4},
    )
    assert q["net_dilution_per_year"] == pytest.approx(1.04**2 - 1)


def test_adjusted_vs_reported_finds_recurring_one_offs() -> None:
    out = run("fundamentals.adjusted_vs_reported", EXAMPLES["fundamentals.adjusted_vs_reported"])
    # reported 51..54 (sum 210); +20 a quarter.
    assert out["reported_total"] == 210
    assert out["adjusted_total"] == 290
    assert out["gap_share_total"] == pytest.approx(80 / 290)
    # Stock pay recurs every quarter but is never claimed as one-time, so only
    # restructuring counts (8 of the 20 added back each quarter).
    assert out["recurring_categories"] == ["restructuring"]
    assert out["recurring_adjustment_share"] == pytest.approx(0.4)
    assert out["excludes_sbc"] is True


def test_amortization_and_label_spelling_do_not_make_a_one_off_recur() -> None:
    periods = [
        {
            "label": f"Q{i}",
            "reported": 10,
            "adjustments": [
                {"category": "Amortization of acquired intangibles", "amount": 5},
                {"category": ["Litigation", "litigation", "LITIGATION"][i % 3], "amount": 1},
            ],
        }
        for i in range(4)
    ]
    out = run("fundamentals.adjusted_vs_reported", {"periods": periods})
    # Amortization is not presented as one-time; litigation recurs however it is spelled.
    assert out["recurring_categories"] == ["litigation"]
    assert out["recurring_adjustment_share"] == pytest.approx(4 / 24)


def test_accruals_ratio_uses_average_assets() -> None:
    out = run("fundamentals.accruals", EXAMPLES["fundamentals.accruals"])
    assert out["rows"][0]["accruals_ratio"] == pytest.approx(-20 / 950)
    assert out["latest_accruals_ratio"] == pytest.approx(60 / 1075)
    assert out["latest_cash_conversion"] == pytest.approx(70 / 130)
    assert out["periods_income_above_cash"] == 1


def test_working_capital_days_and_growth_gap() -> None:
    out = run("fundamentals.working_capital", EXAMPLES["fundamentals.working_capital"])
    assert out["rows"][0]["dso"] == pytest.approx(120 / 1000 * 365)
    assert out["rows"][1]["dio"] == pytest.approx(130 / 650 * 365)
    assert out["receivables_minus_revenue_growth"] == pytest.approx(170 / 120 - 1.1)
    assert out["dso_change"] == pytest.approx(170 / 1100 * 365 - 43.8)


def test_working_capital_rejects_mixed_period_lengths() -> None:
    ex = EXAMPLES["fundamentals.working_capital"]
    bad = {"periods": [ex["periods"][0], {**ex["periods"][1], "days": 91}]}
    with pytest.raises(CalcError):
        run("fundamentals.working_capital", bad)


def test_organic_growth_strips_deals_and_currency() -> None:
    out = run("fundamentals.organic_growth", EXAMPLES["fundamentals.organic_growth"])
    assert out["reported_growth"] == pytest.approx(0.18)
    # (1180 - 120 - 25) / (1000 - 20) - 1
    assert out["organic_growth"] == pytest.approx(1035 / 980 - 1)


def test_beneish_neutral_company_scores_the_constant_plus_weights() -> None:
    year = EXAMPLES["fundamentals.beneish_m_score"]["prior"]
    out = run("fundamentals.beneish_m_score", {"prior": year, "current": year})
    for k in ("dsri", "gmi", "aqi", "sgi", "depi", "sgai", "lvgi"):
        assert out[k] == pytest.approx(1.0)
    tata = (90 - 110) / 1200
    expected = -4.84 + 0.920 + 0.528 + 0.404 + 0.892 + 0.115 - 0.172 + 4.679 * tata - 0.327
    assert out["m_score"] == pytest.approx(expected)
    assert out["above_threshold"] is False


def test_beneish_flags_receivables_and_accruals() -> None:
    out = run("fundamentals.beneish_m_score", EXAMPLES["fundamentals.beneish_m_score"])
    assert out["dsri"] == pytest.approx((190 / 1250) / (120 / 1000))
    assert out["above_threshold"] is True


def test_cash_runway() -> None:
    out = run("fundamentals.cash_runway", EXAMPLES["fundamentals.cash_runway"])
    assert out["average_burn"] == pytest.approx(2.525e6)
    # Burn rose from 2.1M to 3.0M a month: the runway is counted at the latest burn, not
    # averaged away, and a burn that keeps rising is warned about.
    assert out["months_of_runway"] == pytest.approx(43e6 / 3e6)
    assert out["months_of_runway_average"] == pytest.approx(43e6 / 2.525e6)
    assert out["months_of_runway_latest"] == pytest.approx(43e6 / 3e6)
    assert out["months_with_credit"] == pytest.approx(53e6 / 3e6)
    slope = out["burn_trend_per_month"]
    assert slope == pytest.approx(0.29e6)
    t = out["months_of_runway_trend"]
    assert 3e6 * t + slope * t * t / 2 == pytest.approx(43e6)
    assert 9 < t < 10
    assert any("Burn is rising" in w for w in out["warnings"])


def test_cash_runway_with_a_falling_burn_uses_the_average() -> None:
    out = run(
        "fundamentals.cash_runway",
        {"cash": 30e6, "monthly_net_burn": [3e6, 2.5e6, 2e6], "minimum_cash": 0},
    )
    assert out["months_of_runway"] == pytest.approx(30e6 / 2.5e6)
    assert out["months_of_runway_trend"] is None
    assert not any("Burn is rising" in w for w in out["warnings"])


# --- valuation -------------------------------------------------------------------------


def test_dcf_gordon_terminal_value() -> None:
    out = run("valuation.dcf", {"cash_flows": [100], "discount_rate": 0.1, "terminal_growth": 0.0})
    assert out["pv_explicit"] == pytest.approx(100 / 1.1)
    assert out["terminal_value"] == pytest.approx(1000)
    assert out["enterprise_value"] == pytest.approx(1100 / 1.1)
    assert out["terminal_share"] == pytest.approx(10 / 11)


def test_dcf_growth_must_be_paid_for_by_reinvestment() -> None:
    base = {"cash_flows": [100, 105], "discount_rate": 0.09, "terminal_growth": 0.03}
    assert run("valuation.dcf", base)["growth_paid_for"] is None
    # g = reinvestment rate x return on new capital (Damodaran; Mauboussin and Callahan).
    paid = run(
        "valuation.dcf",
        {**base, "terminal_reinvestment_rate": 0.25, "terminal_return_on_capital": 0.12},
    )
    assert paid["growth_paid_for"] == pytest.approx(0.03)
    assert paid["unfunded_growth"] == pytest.approx(0.0, abs=1e-12)
    assert not any("pays for" in w for w in paid["warnings"])
    unpaid = run(
        "valuation.dcf",
        {**base, "terminal_reinvestment_rate": 0.0, "terminal_return_on_capital": 0.12},
    )
    assert unpaid["unfunded_growth"] == pytest.approx(0.03)
    assert any("pays for" in w for w in unpaid["warnings"])
    # An exit multiple's implied growth is held to the same test.
    multiple = run(
        "valuation.dcf",
        {
            "cash_flows": [100],
            "discount_rate": 0.1,
            "terminal_multiple": 11,
            "terminal_reinvestment_rate": 0.0,
            "terminal_return_on_capital": 0.1,
        },
    )
    assert multiple["unfunded_growth"] == pytest.approx(0.1 / 12)


def test_dcf_refuses_growth_at_the_rate() -> None:
    with pytest.raises(CalcError):
        run("valuation.dcf", {"cash_flows": [100], "discount_rate": 0.05, "terminal_growth": 0.05})


def test_exit_multiple_implies_a_growth_rate() -> None:
    out = run("valuation.dcf", {"cash_flows": [100], "discount_rate": 0.1, "terminal_multiple": 11})
    # 11 = (1 + g) / (0.1 - g)  =>  g = 0.1 / 12 * ... = (11 * 0.1 - 1) / 12
    assert out["implied_terminal_growth"] == pytest.approx(0.1 / 12)


def test_dcf_sensitivity_duration_matches_the_bumps() -> None:
    ex = EXAMPLES["valuation.dcf_sensitivity"]
    out = run("valuation.dcf_sensitivity", ex)
    base = run("valuation.dcf", ex)["enterprise_value"]
    assert out["base_value"] == pytest.approx(base)
    up = run("valuation.dcf", {**ex, "discount_rate": 0.10})["enterprise_value"]
    assert out["change_rate_up"] == pytest.approx(up / base - 1)
    assert out["effective_duration"] > 10
    assert len(out["grid"]) == 9


def test_reverse_dcf_recovers_the_growth_it_was_built_with() -> None:
    cfs = [100 * 1.08**t for t in range(1, 11)]
    ev = run("valuation.dcf", {"cash_flows": cfs, "discount_rate": 0.09, "terminal_growth": 0.03})
    out = run(
        "valuation.reverse_dcf",
        {
            "target_value": ev["enterprise_value"],
            "base_cash_flow": 100,
            "years": 10,
            "discount_rate": 0.09,
            "terminal_growth": 0.03,
            "historical_growth": 0.05,
        },
    )
    assert out["implied_growth"] == pytest.approx(0.08, abs=1e-9)
    assert out["gap_to_history"] == pytest.approx(0.03, abs=1e-9)


def test_ev_bridge_treasury_stock_and_convertibles() -> None:
    out = run("valuation.ev_bridge", EXAMPLES["valuation.ev_bridge"])
    # options: 10 - 10*25/40 = 3.75 (the 60 strike is out of the money); rsus 4; convert
    # 20 * 40 = 800 > 600 face: +20 shares and debt falls to 1400.
    assert out["added_shares"] == pytest.approx(27.75)
    assert out["net_claims"] == pytest.approx(1400 + 300 + 100 - 500)
    assert out["equity_value"] == pytest.approx(8700)
    assert out["value_per_diluted_share"] == pytest.approx(8700 / 227.75)


def test_wacc_market_and_book_weights() -> None:
    out = run("valuation.wacc", EXAMPLES["valuation.wacc"])
    assert out["cost_of_equity"] == pytest.approx(0.102)
    assert out["after_tax_cost_of_debt"] == pytest.approx(0.065 * 0.79)
    assert out["wacc"] == pytest.approx(0.8 * 0.102 + 0.2 * 0.065 * 0.79)
    wb = 2500 / 4600 * 0.102 + 2100 / 4600 * 0.065 * 0.79
    assert out["wacc_book_weights"] == pytest.approx(wb)


def test_justified_pe_changes_who_looks_cheap() -> None:
    out = run("valuation.justified_multiple", EXAMPLES["valuation.justified_multiple"])
    aa = out["rows"][0]
    assert aa["payout"] == pytest.approx(1 - 0.06 / 0.25)
    assert aa["justified_pe"] == pytest.approx(0.76 / 0.03)
    assert out["cheapest_on_observed"] == "BB2"
    assert out["cheapest_on_justified"] == "AA1"
    assert out["same_answer"] is False


def test_scenario_value() -> None:
    out = run("valuation.scenario_value", EXAMPLES["valuation.scenario_value"])
    assert out["expected_value"] == pytest.approx(57.5)
    assert out["probability_below_price"] == pytest.approx(0.25)
    assert out["most_likely"] == "base"


# --- flows -----------------------------------------------------------------------------


def test_vol_target_halves_exposure_when_vol_doubles() -> None:
    out = run("flows.vol_target_rebalance", EXAMPLES["flows.vol_target_rebalance"])
    assert out["exposure_after"] == pytest.approx(out["exposure_before"] / 2)
    assert out["flow"] == pytest.approx(-300e9 * (0.10 / 0.11) / 2)


def test_trend_flip_price_is_the_close_that_drops_out() -> None:
    prices = [100.0, 90.0, 95.0, 97.0]
    out = run("flows.trend_signal", {"prices": prices, "lookbacks": [2, 3]})
    two = out["rows"][0]
    assert two["lookback_return"] == pytest.approx(97 / 90 - 1)
    assert two["flip_price"] == 95.0
    assert out["nearest_flip_lookback"] == 2


def test_rebalance_flow_sells_the_winner() -> None:
    out = run("flows.rebalance_flow", EXAMPLES["flows.rebalance_flow"])
    eq, bd = 600e6 * 1.08, 400e6 * 0.98
    assert out["drifted_equity_weight"] == pytest.approx(eq / (eq + bd))
    assert out["equity_flow"] == pytest.approx(0.6 * (eq + bd) - eq)
    assert out["equity_flow"] < 0


def test_buyback_blackout_window() -> None:
    out = run("flows.buyback_blackout", EXAMPLES["flows.buyback_blackout"])
    assert str(out["blackout_start"]) == "2026-03-17"
    assert str(out["blackout_end"]) == "2026-04-30"
    assert out["in_blackout"] is True
    assert out["discretionary_buying_paused"] is True
    assert out["days_to_complete_authorization"] == pytest.approx(5e8 / 50 / 5e5)


def test_leveraged_etf_flow_follows_the_move() -> None:
    out = run("flows.leveraged_etf_rebalance", EXAMPLES["flows.leveraged_etf_rebalance"])
    assert out["rebalance_dollars"] == pytest.approx(2e9 * 6 * -0.04)
    inverse = run(
        "flows.leveraged_etf_rebalance", {"aum": 1e9, "leverage": -2, "index_return": -0.03}
    )
    assert inverse["rebalance_dollars"] == pytest.approx(1e9 * 6 * -0.03)
    assert inverse["same_direction_as_move"] is True


def test_report_lag_flags_use_before_publication() -> None:
    out = run("flows.report_lag", EXAMPLES["flows.report_lag"])
    assert out["used_before_published"] == 1
    assert out["rows"][1]["publication_lag_days"] == 11


# --- sector ----------------------------------------------------------------------------


def test_concentration() -> None:
    out = run("sector.concentration", EXAMPLES["sector.concentration"])
    assert out["top1_share"] == pytest.approx(0.22)
    assert out["hhi"] == pytest.approx(0.22**2 + 0.15**2 + 0.06**2)
    assert out["above_threshold"] == 2
    assert out["unnamed_share"] == pytest.approx(0.57)


def test_revenue_at_risk_hits_income_harder() -> None:
    out = run("sector.revenue_at_risk", EXAMPLES["sector.revenue_at_risk"])
    assert out["operating_income_after"] == pytest.approx(120 - 77 + 10)
    assert out["operating_income_change"] == pytest.approx(-67 / 120)


def test_operating_leverage() -> None:
    out = run("sector.operating_leverage", EXAMPLES["sector.operating_leverage"])
    assert out["degree_of_operating_leverage"] == pytest.approx(550 / 130)
    assert out["operating_income_change"] == pytest.approx(-55 / 130)
    assert out["breakeven_revenue"] == pytest.approx(420 / 0.55)


def test_margin_cycle_peak() -> None:
    out = run("sector.margin_cycle", EXAMPLES["sector.margin_cycle"])
    assert out["percentile"] == 1.0
    assert out["at_peak"] is True
    assert out["normalized_earnings"] == pytest.approx(2000 * 0.09)


def test_input_cost() -> None:
    out = run("sector.input_cost_sensitivity", EXAMPLES["sector.input_cost_sensitivity"])
    assert out["cost_change"] == pytest.approx(45)
    assert out["operating_income_change"] == pytest.approx(-22.5)


def test_segment_overlap() -> None:
    out = run("sector.segment_overlap", EXAMPLES["sector.segment_overlap"])
    assert [r["overlap"] for r in out["rows"]] == pytest.approx([0.7, 0.3])
    assert out["peers_below_threshold"] == 1


# --- currency --------------------------------------------------------------------------


def test_fx_return_both_quote_conventions_agree() -> None:
    a = run("fx.return_decomposition", EXAMPLES["fx.return_decomposition"])
    assert a["home_return"] == pytest.approx(1.08 * 1.04 / 1.10 - 1)
    b = run(
        "fx.return_decomposition",
        {
            **EXAMPLES["fx.return_decomposition"],
            "fx_start": 1 / 1.10,
            "fx_end": 1 / 1.04,
            "fx_quote": "foreign_per_home",
        },
    )
    assert b["home_return"] == pytest.approx(a["home_return"])


def test_fx_hedge_cost_is_the_rate_gap() -> None:
    out = run("fx.hedge_cost", EXAMPLES["fx.hedge_cost"])
    assert out["forward"] == pytest.approx(1.10 * 1.01125 / 1.00625)
    assert out["hedge_return_annualized"] == pytest.approx((1.01125 / 1.00625 - 1) / 0.25)


def test_adr_parity() -> None:
    out = run("fx.adr_parity", EXAMPLES["fx.adr_parity"])
    assert out["parity_price"] == pytest.approx(40.5)
    assert out["premium"] == pytest.approx(41 / 40.5 - 1)


def test_currency_exposure_with_costs_at_home() -> None:
    out = run("fx.currency_exposure", EXAMPLES["fx.currency_exposure"])
    assert out["operating_income_before"] == pytest.approx(300)
    after = 400 - 500 + (600 - 200) / 1.1
    assert out["operating_income_after"] == pytest.approx(after)
    assert out["natural_hedge_share"] == pytest.approx(1 - 400 / 600)


def test_ownership_wedge() -> None:
    out = run("fx.ownership_structure", EXAMPLES["fx.ownership_structure"])
    assert out["insider_economic_share"] == pytest.approx(0.2)
    assert out["insider_voting_share"] == pytest.approx(1820 / 2800)
    assert out["insiders_control"] is True


def test_withholding() -> None:
    out = run("fx.dividend_withholding", EXAMPLES["fx.dividend_withholding"])
    assert out["net_yield"] == pytest.approx(0.04 * 0.85 - 0.03 / 25)


def test_withholding_counts_only_what_cannot_be_credited_as_lost() -> None:
    """35% withheld, 15% treaty rate, $0.03 fee on a $25 receipt (Treas. Reg. 1.901-2(e)(2):
    only tax up to the treaty rate is creditable)."""
    base = EXAMPLES["fx.dividend_withholding"]
    fee = 0.03 / 25
    filed = run("fx.dividend_withholding", base)
    assert filed["yield_lost_after_credit"] == pytest.approx(fee)
    unfiled = run("fx.dividend_withholding", {**base, "reclaim_filed": False})
    assert unfiled["effective_withholding"] == pytest.approx(0.35)
    assert unfiled["yield_lost_after_credit"] == pytest.approx(0.04 * 0.20 + fee)
    ira = run("fx.dividend_withholding", {**base, "tax_advantaged_account": True})
    assert ira["credit_usable"] is False
    assert ira["yield_lost_after_credit"] == pytest.approx(0.04 * 0.15 + fee)
    short_hold = run("fx.dividend_withholding", {**base, "credit_holding_period_met": False})
    assert short_hold["share_of_yield_lost_after_credit"] == pytest.approx(
        ira["share_of_yield_lost_after_credit"]
    )


def test_session_overlap_on_a_us_dst_gap_day() -> None:
    # 16 March 2026: New York is on daylight time, Frankfurt is not yet (until 29 March).
    out = run("fx.session_overlap", EXAMPLES["fx.session_overlap"])
    # NY 13:30-20:00 UTC; Frankfurt 08:00-16:30 UTC: overlap 13:30-16:30 = 180 minutes.
    assert out["overlap_minutes"] == pytest.approx(180)
    assert out["share_of_home_session_with_foreign_closed"] == pytest.approx(1 - 180 / 390)


# --- audit fixes -----------------------------------------------------------------------


def test_concentration_refuses_repeated_names() -> None:
    items = [{"name": "Acme", "value": 30}, {"name": "Acme", "value": 20}]
    with pytest.raises(CalcError):
        run("sector.concentration", {"items": items, "total": 100})


def test_input_cost_margin_undefined_when_revenue_goes_negative() -> None:
    out = run(
        "sector.input_cost_sensitivity",
        {
            "revenue": 100,
            "operating_income": 10,
            "input_spend": 300,
            "input_price_change": -0.5,
            "pass_through": 1,
        },
    )
    assert out["margin_after"] is None


def test_ev_bridge_with_zero_equity_still_reports_dilution() -> None:
    out = run(
        "valuation.ev_bridge",
        {
            "enterprise_value": 1000,
            "debt": 600,
            "leases": 400,
            "basic_shares": 100,
            "share_price": 5,
            "rsus": 10,
        },
    )
    assert out["equity_value"] == 0
    assert out["dilution_effect"] == pytest.approx(100 / 110 - 1)


def test_dcf_sensitivity_refuses_huge_shifts() -> None:
    with pytest.raises(ValueError, match="within"):
        run(
            "valuation.dcf_sensitivity",
            {**EXAMPLES["valuation.dcf_sensitivity"], "rate_shifts": [-1.08]},
        )


def test_mid_year_discounts_terminal_value_on_the_same_timing() -> None:
    end = run(
        "valuation.dcf", {"cash_flows": [100] * 5, "discount_rate": 0.1, "terminal_growth": 0.02}
    )
    mid = run(
        "valuation.dcf",
        {"cash_flows": [100] * 5, "discount_rate": 0.1, "terminal_growth": 0.02, "mid_year": True},
    )
    assert mid["enterprise_value"] == pytest.approx(end["enterprise_value"] * 1.1**0.5)
    assert mid["terminal_share"] == pytest.approx(end["terminal_share"])


def test_mid_year_exit_multiple_is_discounted_a_full_n_years() -> None:
    # Focused audit: an exit multiple prices a sale at the end of year n, so the mid-year
    # convention moves the flows half a year earlier but not the terminal value.
    base = {"cash_flows": [100] * 5, "discount_rate": 0.1, "terminal_multiple": 12}
    end = run("valuation.dcf", base)
    mid = run("valuation.dcf", {**base, "mid_year": True})
    assert mid["pv_terminal"] == pytest.approx(1200 / 1.1**5)
    assert mid["pv_terminal"] == pytest.approx(end["pv_terminal"])
    assert mid["pv_explicit"] == pytest.approx(end["pv_explicit"] * 1.1**0.5)


def test_leverage_between_zero_and_one_is_refused() -> None:
    with pytest.raises(ValueError, match="above 1 or negative"):
        run("flows.leveraged_etf_rebalance", {"aum": 1e9, "leverage": 0.5, "index_return": 0.02})


def test_session_weekend_days_are_configurable() -> None:
    # A market shut Friday and Saturday is open on a Sunday (2026-03-15).
    out = run(
        "fx.session_overlap",
        {
            "home": {
                "name": "Riyadh",
                "timezone": "Asia/Riyadh",
                "open": "10:00",
                "close": "15:00",
                "weekend_days": [4, 5],
            },
            "foreign": {
                "name": "Dubai",
                "timezone": "Asia/Dubai",
                "open": "10:00",
                "close": "15:00",
                "weekend_days": [5, 6],
            },
            "on": "2026-03-15",
        },
    )
    assert out["home_minutes"] == 300
    assert out["overlap_minutes"] == 0


def test_sbc_labels_match_loosely() -> None:
    out = run(
        "fundamentals.adjusted_vs_reported",
        {
            "periods": [
                {
                    "label": "Q1",
                    "reported": 10,
                    "adjustments": [{"category": "Stock-Based Compensation", "amount": 3}],
                }
            ]
        },
    )
    assert out["excludes_sbc"] is True
