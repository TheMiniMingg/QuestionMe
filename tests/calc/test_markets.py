"""Wave 2 market calculations against hand-worked values."""

from __future__ import annotations

import math

import pytest

from questionme.calc import registry

REG = registry(plugins=False)


def run(name: str, inputs: dict) -> dict:
    return REG.get(name)(inputs).model_dump()


def test_leveraged_etf_two_day_example() -> None:
    # Index +10% then -10%: index -1%, 2x target -2%, daily-reset 2x fund 1.2 * 0.8 - 1 = -4%.
    out = run("portfolio.leveraged_etf_decay", {"underlying_returns": [0.1, -0.1], "leverage": 2})
    assert out["underlying_return"] == pytest.approx(-0.01)
    assert out["target_return"] == pytest.approx(-0.02)
    assert out["fund_return"] == pytest.approx(-0.04)
    assert out["decay_vs_target"] == pytest.approx(-0.02)


def test_inverse_etf_wipe_out_is_flagged() -> None:
    out = run("portfolio.leveraged_etf_decay", {"underlying_returns": [0.4, 0.01], "leverage": -3})
    assert out["fund_return"] == -1.0
    assert out["warnings"]


def test_risk_contributions_add_up_to_portfolio_vol() -> None:
    out = run(
        "portfolio.risk_contribution",
        {"weights": [0.6, 0.4], "covariance": [[0.04, 0.0], [0.0, 0.01]]},
    )
    assert sum(r["contribution"] for r in out["rows"]) == pytest.approx(out["portfolio_vol"])
    # 0.6^2*0.04 = 0.0144, 0.4^2*0.01 = 0.0016: risk shares 0.9 and 0.1.
    assert out["max_risk_share"] == pytest.approx(0.9)
    assert out["capital_share_of_max_risk"] == pytest.approx(0.6)


def test_book_exposure_finds_same_and_opposite_bets() -> None:
    out = run(
        "portfolio.book_exposure",
        {
            "positions": [
                {"name": "a", "engine": "e1", "underlying": "X", "delta_dollars": 100},
                {"name": "b", "engine": "e2", "underlying": "X", "delta_dollars": 100},
                {"name": "c", "engine": "e1", "underlying": "Y", "delta_dollars": 100},
                {"name": "d", "engine": "e3", "underlying": "Y", "delta_dollars": -50,
                 "theta_per_day": -10},
            ],
            "equity": 1000,
        },
    )  # fmt: skip
    assert out["same_bet_underlyings"] == 1
    assert out["opposite_bet_underlyings"] == 1
    assert out["largest_underlying"] == "X"
    assert out["book_decay_share_per_day"] == pytest.approx(0.01)
    # shares 200/250 and 50/250 -> 1 / (0.64 + 0.04)
    assert out["effective_number_of_bets"] == pytest.approx(1 / 0.68)


def test_lee_ready_quote_rule_and_tick_test() -> None:
    out = run(
        "flow.classify_trades",
        {
            "trades": [
                {"price": 1.08, "size": 10, "bid": 1.0, "ask": 1.1},
                {"price": 1.02, "size": 10, "bid": 1.0, "ask": 1.1},
                {"price": 1.05, "size": 10, "bid": 1.0, "ask": 1.1, "previous_price": 1.02},
                {"price": 1.05, "size": 10, "bid": 1.0, "ask": 1.1},
            ],
            "open_interest_before": 100,
            "open_interest_after": 90,
        },
    )
    assert [t["side"] for t in out["trades"]] == ["buy", "sell", "buy", "unknown"]
    assert out["share_at_mid"] == pytest.approx(0.5)
    assert out["could_all_be_closing"] is True
    assert out["opening_volume_lower_bound"] == 0


def test_dealer_gamma_sign_flips_with_the_holder_assumption() -> None:
    base = {
        "spot": 100,
        "strikes": [{"strike": 100, "time_to_expiry": 0.1, "call_open_interest": 1000,
                     "call_iv": 0.2}],
    }  # fmt: skip
    a = run("options.dealer_gamma_exposure", base)
    b = run(
        "options.dealer_gamma_exposure", {**base, "convention": "dealers_short_calls_long_puts"}
    )
    assert a["gamma_exposure_per_1pct"] == pytest.approx(-b["gamma_exposure_per_1pct"])
    assert a["gamma_exposure_opposite_convention"] == pytest.approx(-a["gamma_exposure_per_1pct"])
    bs = run(
        "options.black_scholes",
        {
            "spot": 100,
            "strike": 100,
            "time_to_expiry": 0.1,
            "rate": 0,
            "vol": 0.2,
            "option_type": "call",
        },
    )
    assert a["gamma_exposure_per_1pct"] == pytest.approx(bs["gamma"] * 1000 * 100 * 100**2 * 0.01)


def test_prospect_theory_rejects_a_fair_coin_flip() -> None:
    # Tversky and Kahneman (1992): w+(.5) = .421, w-(.5) = .454, 100^.88 = 57.54.
    out = run(
        "behavior.prospect_value",
        {"outcomes": [{"value": 100, "probability": 0.5}, {"value": -100, "probability": 0.5}]},
    )
    assert out["prospect_value"] == pytest.approx(0.421 * 57.54 - 2.25 * 0.454 * 57.54, rel=0.01)
    assert not out["accepts"]
    sure = run("behavior.prospect_value", {"outcomes": [{"value": 50, "probability": 1}]})
    assert sure["certainty_equivalent"] == pytest.approx(50)


def test_disposition_effect_matches_odean_style_counts() -> None:
    out = run(
        "behavior.disposition_effect",
        {"realized_gains": 30, "paper_gains": 70, "realized_losses": 15, "paper_losses": 85},
    )
    assert out["pgr"] == pytest.approx(0.3)
    assert out["plr"] == pytest.approx(0.15)
    se = math.sqrt(0.3 * 0.7 / 100 + 0.15 * 0.85 / 100)
    assert out["disposition_z"] == pytest.approx(0.15 / se)


def test_matching_pennies_has_only_a_mixed_equilibrium() -> None:
    out = run(
        "game.bimatrix_2x2",
        {"row_payoffs": [[1, -1], [-1, 1]], "col_payoffs": [[-1, 1], [1, -1]]},
    )
    assert out["pure_equilibrium_count"] == 0
    assert out["mixed_row_first_prob"] == pytest.approx(0.5)
    assert out["mixed_col_first_prob"] == pytest.approx(0.5)


def test_coordination_game_has_two_pure_equilibria() -> None:
    out = run(
        "game.bimatrix_2x2",
        {"row_payoffs": [[2, 0], [0, 1]], "col_payoffs": [[1, 0], [0, 2]]},
    )
    assert out["pure_equilibrium_count"] == 2
    assert out["mixed_row_first_prob"] == pytest.approx(2 / 3)
    assert out["mixed_col_first_prob"] == pytest.approx(1 / 3)


def test_override_rates_and_value_added() -> None:
    ds = [{"pnl": 0, "after_loss": True, "overridden": i < 3, "rule_pnl": 10} for i in range(4)]
    ds += [{"pnl": 0, "after_loss": False, "overridden": i < 1} for i in range(4)]
    out = run("process.override_analysis", {"decisions": ds})
    assert out["override_rate_after_losses"] == pytest.approx(0.75)
    assert out["override_rate_after_wins"] == pytest.approx(0.25)
    assert out["override_rate_ratio"] == pytest.approx(3)
    assert out["overrides_with_counterfactual"] == 3
    assert out["override_value_added"] == pytest.approx(-30)


def test_supply_shock_from_index_weight() -> None:
    out = run(
        "events.supply_demand_shock",
        {"float_shares": 1e8, "average_daily_volume": 2e6, "index_weight_change": 0.001,
         "indexed_assets": 1e12, "price": 100},
    )  # fmt: skip
    assert out["shares"] == pytest.approx(1e7)
    assert out["days_of_volume"] == pytest.approx(5)
    assert out["shock_share_of_float"] == pytest.approx(0.1)


# --- audit regressions -----------------------------------------------------------------


def test_cost_drag_compares_equal_halves_when_the_count_is_odd() -> None:
    periods = [{"gross_pnl": 100, "costs": 10, "trades": 10} for _ in range(3)]
    out = run("process.cost_drag", {"periods": periods})
    assert out["turnover_change_ratio"] == pytest.approx(1.0)
    assert out["net_pnl_first_half"] == pytest.approx(out["net_pnl_second_half"])


def test_override_only_after_losses_is_flagged() -> None:
    ds = [{"pnl": -1, "overridden": False, "after_loss": None}]
    ds += [{"pnl": -1, "overridden": i % 2 == 0, "after_loss": True} for i in range(10)]
    ds += [{"pnl": 1, "overridden": False, "after_loss": False} for _ in range(10)]
    out = run("process.override_analysis", {"decisions": ds})
    assert out["override_rate_ratio"] is None
    assert out["overrides_only_after_losses"] is True


def test_decision_quality_ignores_zero_signs() -> None:
    ds = [
        {"expected_value": 0.0, "outcome": 30, "grade": "good"},
        {"expected_value": 5, "outcome": -20, "grade": "bad"},
    ]
    out = run("process.decision_quality", {"decisions": ds})
    assert out["reviews_following_outcome_share"] == pytest.approx(1.0)
    assert out["reviews_disagreeing"] == 1


def test_decision_quality_reports_the_share_denominator() -> None:
    # One graded call out of 20 where outcome and process disagree gives a share of 1.0;
    # the count lets a check ask for enough such calls before reading the share.
    ds = [{"expected_value": 5, "outcome": 10, "grade": "good"} for _ in range(19)]
    ds.append({"expected_value": 5, "outcome": -10, "grade": "bad"})
    out = run("process.decision_quality", {"decisions": ds})
    assert out["reviews_total"] == 20
    assert out["reviews_disagreeing"] == 1
    assert out["reviews_following_outcome_share"] == pytest.approx(1.0)


def test_tail_ratio_undefined_when_median_move_is_zero() -> None:
    out = run(
        "events.historical_event_moves", {"past_moves": [0, 0, 0, 0.15], "implied_move": 0.05}
    )
    assert out["tail_ratio"] is None
    assert any("median" in w for w in out["warnings"])


def test_scratch_trades_count_as_neither_win_nor_loss() -> None:
    trades = [
        {"risk": 1, "pnl": 1},
        {"risk": 1, "pnl": 0},
        {"risk": 5, "pnl": -1},
        {"risk": 1, "pnl": -1},
        {"risk": 1, "pnl": 1},
    ]
    out = run("behavior.risk_after_outcomes", {"trades": trades, "equity_start": 100})
    # trade 3 follows a scratch and is skipped; trade 2 follows a win, 4 and 5 follow losses
    assert out["mean_risk_after_gains"] == pytest.approx(1.0)
    assert out["mean_risk_after_losses"] == pytest.approx(1.0)


def test_supply_shock_rejects_both_input_forms() -> None:
    with pytest.raises(ValueError, match="not both"):
        run(
            "events.supply_demand_shock",
            {
                "float_shares": 1e8,
                "average_daily_volume": 1e6,
                "shares": 1e6,
                "index_weight_change": 0.001,
                "indexed_assets": 1e10,
                "price": 50,
            },
        )
