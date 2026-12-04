"""Wave 3 operations calculations (tax, accounts, betting, crypto, operations, display)
against hand-worked values."""

from __future__ import annotations

import pytest

from calc_examples_wave3_ops import EXAMPLES
from questionme.calc import CalcError, registry

REG = registry(plugins=False)


def run(name: str, inputs: dict) -> dict:
    return REG.get(name)(inputs).model_dump()


def ex(name: str) -> dict:
    return run(name, EXAMPLES[name])


# --- tax -------------------------------------------------------------------------------


def test_wash_sale_disallows_the_replaced_shares_across_accounts() -> None:
    out = ex("tax.wash_sale_scan")
    assert out["total_loss"] == 1000
    assert out["disallowed_loss"] == pytest.approx(600)
    assert out["allowed_loss"] == pytest.approx(400)
    assert out["disallowed_share"] == pytest.approx(0.6)
    assert out["cross_account_wash_sales"] == 1
    assert out["warnings"]


def test_wash_sale_ignores_buys_outside_the_window_and_the_lot_sold() -> None:
    trades = [
        {"date": "2026-01-02", "symbol": "X", "side": "buy", "quantity": 10, "price": 10},
        {"date": "2026-01-20", "symbol": "X", "side": "sell", "quantity": 10, "price": 8},
        {"date": "2026-02-20", "symbol": "X", "side": "buy", "quantity": 10, "price": 8},
    ]
    out = run("tax.wash_sale_scan", {"trades": trades})
    # The 2 January buy is the lot sold; the 20 February buy is 31 days later.
    assert out["total_loss"] == 20
    assert out["disallowed_loss"] == 0
    assert out["wash_sales"] == 0


def test_wash_sale_refuses_selling_more_than_held() -> None:
    with pytest.raises(CalcError):
        run(
            "tax.wash_sale_scan",
            {
                "trades": [
                    {"date": "2026-01-02", "symbol": "X", "side": "sell", "quantity": 1, "price": 1}
                ]
            },
        )


def test_lot_relief_compares_methods() -> None:
    out = ex("tax.lot_relief")
    rows = {r["method"]: r for r in out["rows"]}
    assert rows["fifo"]["long_term_gain"] == 1000
    assert rows["fifo"]["tax"] == pytest.approx(200)
    assert out["sale_tax_fifo"] == pytest.approx(200)
    assert rows["hifo"]["short_term_gain"] == -250
    assert out["tax_saved_vs_fifo"] == pytest.approx(200)


def test_sale_on_the_anniversary_is_still_short_term() -> None:
    base = {"gain": 100, "short_term_rate": 0.3, "long_term_rate": 0.15}
    on = run("tax.after_tax_return", {**base, "acquired": "2025-03-10", "sell_date": "2026-03-10"})
    after = run(
        "tax.after_tax_return", {**base, "acquired": "2025-03-10", "sell_date": "2026-03-11"}
    )
    assert on["long_term"] is False
    assert on["days_to_long_term"] == 1
    assert after["long_term"] is True
    assert after["tax"] == pytest.approx(15)


def test_after_tax_return_values_waiting() -> None:
    out = ex("tax.after_tax_return")
    assert out["first_long_term_date"].isoformat() == "2026-06-11"
    assert out["days_to_long_term"] == 41
    assert out["tax_saved_by_waiting"] == pytest.approx(2000)
    assert out["breakeven_gain_drop_share"] == pytest.approx(0.2 / 0.85)


def test_section_1256_blends_sixty_forty() -> None:
    out = ex("tax.section_1256")
    assert out["blended_rate"] == pytest.approx(0.6 * 0.2 + 0.4 * 0.37)
    assert out["difference"] == pytest.approx(20_000 * (0.37 - 0.268))


def test_qualified_dividend_window_counts_from_the_day_after_purchase() -> None:
    out = ex("tax.qualified_dividend")
    assert out["window_start"].isoformat() == "2026-03-16"
    assert out["window_end"].isoformat() == "2026-07-14"
    assert out["held_days_in_window"] == 40
    assert out["qualified"] is False
    assert out["earliest_qualifying_sale"].isoformat() == "2026-07-01"


def test_qualified_dividend_cannot_qualify_when_bought_late() -> None:
    out = run(
        "tax.qualified_dividend",
        {"ex_dividend_date": "2026-05-15", "buy_date": "2026-06-01"},
    )
    assert out["qualified"] is False
    assert out["earliest_qualifying_sale"] is None
    assert out["warnings"]


# --- accounts --------------------------------------------------------------------------


def test_margin_call_price() -> None:
    out = ex("account.margin_call_price")
    assert out["call_price"] == pytest.approx(25_000 / (500 * 0.7))
    assert out["in_call"] is False
    deep = run("account.margin_call_price", {"shares": 100, "price": 30, "loan": 2500})
    assert deep["in_call"] is True
    assert deep["deposit_to_meet_call"] == pytest.approx(0.25 * 3000 - 500)


def test_pattern_day_trader_window() -> None:
    out = ex("account.pattern_day_trader")
    assert out["max_in_five_days"] == 4
    assert out["restricted"] is True
    # A week later the window has rolled past every trade.
    later = run(
        "account.pattern_day_trader",
        {**EXAMPLES["account.pattern_day_trader"], "as_of": "2026-03-13"},
    )
    assert later["count_in_window_now"] == 0
    assert later["day_trades_left"] == 3


def test_pattern_day_trader_skips_holidays_when_counting_days() -> None:
    trades = ["2026-03-02", "2026-03-03", "2026-03-04", "2026-03-09"]
    plain = run(
        "account.pattern_day_trader",
        {"day_trades": trades, "account_equity": 1000, "as_of": "2026-03-09"},
    )
    with_holiday = run(
        "account.pattern_day_trader",
        {
            "day_trades": trades,
            "account_equity": 1000,
            "as_of": "2026-03-09",
            "holidays": ["2026-03-05"],
        },
    )
    assert plain["max_in_five_days"] == 3
    assert with_holiday["max_in_five_days"] == 4


def test_settlement_flags_a_good_faith_violation() -> None:
    out = ex("account.settlement_check")
    assert out["good_faith_violations"] == 1
    assert out["rows"][0]["symbol"] == "BBB"
    # Selling after the proceeds settle is fine.
    trades = [dict(t) for t in EXAMPLES["account.settlement_check"]["trades"]]
    trades[3]["date"] = "2026-03-04"
    ok = run("account.settlement_check", {"starting_settled_cash": 1000, "trades": trades})
    assert ok["good_faith_violations"] == 0


def test_settlement_counts_violations_in_the_trailing_twelve_months() -> None:
    """A broker's limit looks back twelve months from today; an old cluster of violations
    shows in the worst window but no longer counts."""
    out = ex("account.settlement_check")
    assert out["violations_in_last_12_months"] == 1
    later = run(
        "account.settlement_check",
        {**EXAMPLES["account.settlement_check"], "as_of": "2027-06-01"},
    )
    assert later["max_violations_in_12_months"] == 1
    assert later["violations_in_last_12_months"] == 0


def test_settlement_counts_unfunded_buys() -> None:
    out = run(
        "account.settlement_check",
        {
            "starting_settled_cash": 100,
            "trades": [
                {"date": "2026-03-02", "symbol": "A", "side": "buy", "quantity": 2, "price": 100}
            ],
        },
    )
    assert out["unfunded_buys"] == 1


def test_assignment_cash_need() -> None:
    out = ex("account.assignment_cash_need")
    assert out["cash_if_all_assigned"] == 27_000
    assert out["shortfall"] == 7000
    assert out["in_the_money_need"] == 15_000


def test_short_option_margin_matches_the_rule() -> None:
    out = ex("account.short_option_margin")
    assert [r["requirement"] for r in out["rows"]] == pytest.approx([3300, 1080])
    assert out["premium_only"] == pytest.approx(380)


# --- betting and crypto ----------------------------------------------------------------


def test_implied_probability_removes_the_margin() -> None:
    out = ex("betting.implied_probability")
    assert out["implied"] == pytest.approx([0.6, 100 / 230])
    total = 0.6 + 100 / 230
    assert out["fair"] == pytest.approx([0.6 / total, (100 / 230) / total])
    assert out["hold"] == pytest.approx(1 - 1 / total)


def test_american_odds_between_minus_and_plus_100_are_refused() -> None:
    with pytest.raises(CalcError):
        run("betting.implied_probability", {"odds": [50, -110], "format": "american"})


def test_parlay_margin_compounds() -> None:
    out = ex("betting.parlay_pricing")
    assert out["fair_odds"] == pytest.approx(8)
    assert out["expected_value"] == pytest.approx(0.125 * 6 - 1)


def test_prediction_market_return() -> None:
    out = ex("betting.prediction_market_return")
    win = 0.38 * 0.98
    assert out["expected_profit"] == pytest.approx(0.68 * win - 0.32 * 0.62)
    assert out["breakeven_probability"] == pytest.approx(0.62 / (win + 0.62))
    assert out["annualized_return"] == pytest.approx(
        (1 + out["expected_return"]) ** (365 / 120) - 1
    )


def test_closing_line_value() -> None:
    out = ex("betting.closing_line_value")
    assert out["mean_clv"] == pytest.approx((2.1 / 1.95 + 1.8 / 1.9 + 3.0 / 2.7 - 3) / 3)
    assert out["share_beating_close"] == pytest.approx(2 / 3)


def test_perp_funding_sign_follows_the_side() -> None:
    long = ex("crypto.perp_funding")
    short = run("crypto.perp_funding", {**EXAMPLES["crypto.perp_funding"], "side": "short"})
    assert long["funding_paid"] == pytest.approx(0.0012 * 50_000)
    assert short["funding_paid"] == pytest.approx(-long["funding_paid"])
    assert long["annualized_rate"] == pytest.approx(0.0002 * 3 * 365)
    # The side-signed rate: a short receives what longs pay.
    assert long["annualized_cost_to_side"] == pytest.approx(long["annualized_rate"])
    assert short["annualized_cost_to_side"] == pytest.approx(-long["annualized_rate"])


def test_prediction_market_variance_fee_rounds_up_per_order() -> None:
    """A 0.07 x C x P x (1 - P) fee at 50 cents: one contract pays 1.75 cents rounded up to 2;
    100 contracts pay exactly $1.75, so 1.75 cents each."""
    base = {"price": 0.5, "probability": 0.55, "days_to_resolution": 30, "variance_fee_rate": 0.07}
    one = run("betting.prediction_market_return", base)
    many = run("betting.prediction_market_return", {**base, "contracts": 100})
    assert one["fee_per_contract_total"] == pytest.approx(0.02)
    assert many["fee_per_contract_total"] == pytest.approx(0.0175)
    assert one["breakeven_probability"] == pytest.approx(0.52)


def test_liquidation_price_long_and_short() -> None:
    out = ex("crypto.liquidation_price")
    assert out["liquidation_price"] == pytest.approx(60_000 * 0.9 / 0.995)
    short = run(
        "crypto.liquidation_price",
        {"side": "short", "entry": 100, "leverage": 5, "maintenance_margin_rate": 0.01},
    )
    assert short["liquidation_price"] == pytest.approx(100 * 1.2 / 1.01)
    one_x = run(
        "crypto.liquidation_price",
        {"side": "long", "entry": 100, "leverage": 1, "maintenance_margin_rate": 0.0},
    )
    assert one_x["liquidation_price"] == 0
    assert one_x["warnings"]


# --- operations ------------------------------------------------------------------------


def test_utc_schedule_runs_before_the_close_in_winter() -> None:
    out = ex("ops.schedule_audit")
    assert out["market_local_times"] == ["15:30", "16:30"]
    assert out["runs_on_closed_days"] == 3
    assert out["runs_before_data_ready"] > 0
    assert out["first_bad_date"].isoformat() == "2026-01-01"


def test_schedule_in_market_time_is_stable() -> None:
    out = run(
        "ops.schedule_audit",
        {
            **EXAMPLES["ops.schedule_audit"],
            "run_time": "16:30",
            "run_timezone": "America/New_York",
            "market_holidays": [],
        },
    )
    assert out["market_local_times"] == ["16:30"]
    assert out["runs_before_data_ready"] == 0
    assert out["trading_days_without_good_run"] == 0


def test_schedule_counts_the_spring_forward_gap() -> None:
    out = run(
        "ops.schedule_audit",
        {
            "run_time": "02:30",
            "run_timezone": "America/New_York",
            "run_weekdays": [6],
            "market_timezone": "America/New_York",
            "start": "2026-03-01",
            "end": "2026-03-31",
        },
    )
    assert out["runs_in_clock_gap"] == 1


def test_unknown_time_zone_is_refused() -> None:
    with pytest.raises(CalcError):
        run("ops.schedule_audit", {**EXAMPLES["ops.schedule_audit"], "run_timezone": "Mars/Base"})


def test_missed_runs() -> None:
    out = ex("ops.missed_runs")
    assert out["missed_runs"] == 2
    assert out["duplicate_runs"] == 1
    assert out["longest_gap_minutes"] == 180


def test_missed_runs_needs_time_zones() -> None:
    with pytest.raises(ValueError, match="time zone"):
        run(
            "ops.missed_runs",
            {"run_times": ["2026-03-02T09:00:00"], "expected_interval_minutes": 60},
        )


def test_cost_projection() -> None:
    out = ex("ops.cost_projection")
    assert out["month_totals"][0] == 500
    assert out["month_totals"][1] == pytest.approx(120 * 1.05 + 300 + 80 * 1.15)
    assert out["first_month_over_budget"] == 9
    assert out["largest_item_final"] == "model calls"


def test_rate_limit_budget() -> None:
    out = ex("ops.rate_limit_budget")
    assert out["peak_per_minute"] == pytest.approx(3 * 1.05 * 500 / 10)
    assert out["minute_utilization"] > 1
    assert out["max_items_per_run"] == 380


def test_retry_amplification() -> None:
    out = ex("ops.retry_amplification")
    e = 1 + 0.3 + 0.09 + 0.027
    assert out["expected_attempts_per_layer"] == pytest.approx(e)
    assert out["expected_load_multiplier"] == pytest.approx(e**3)
    assert out["worst_case_multiplier"] == 64


def test_service_availability() -> None:
    out = ex("ops.service_availability")
    assert out["availability"] == pytest.approx(0.999 * 0.995 * (1 - 0.01**2))
    assert out["weakest_component"] == "data vendor"
    assert out["meets_target"] is False


def test_run_durations_trend() -> None:
    out = ex("ops.run_durations")
    assert out["median"] == pytest.approx(15.25)
    assert out["trend_per_run"] > 0
    assert out["runs_until_deadline"] is not None


def test_expiry_scan() -> None:
    out = ex("ops.expiry_scan")
    assert out["expired"] == 1
    assert out["expiring_soon"] == 1
    assert out["soonest"] == "broker token"
    assert out["overdue_renewals"] == 0  # nothing renews automatically


def test_expiry_scan_sees_an_automatic_renewal_that_did_not_run() -> None:
    # A 45-day certificate should renew about two-thirds of the way through (Let's Encrypt).
    items = [
        {"name": "on time", "issued": "2026-11-25", "expires": "2027-01-09", "auto_renews": True},
        {"name": "stuck", "issued": "2026-10-28", "expires": "2026-12-12", "auto_renews": True},
        {"name": "manual", "issued": "2026-10-28", "expires": "2026-12-12"},
    ]
    out = run("ops.expiry_scan", {"items": items, "as_of": "2026-12-04"})
    assert out["overdue_renewals"] == 1  # 8 of 45 days left is under a quarter
    undated = run(
        "ops.expiry_scan",
        {
            "items": [{"name": "k", "expires": "2026-12-12", "auto_renews": True}],
            "as_of": "2026-12-04",
        },
    )
    assert undated["overdue_renewals"] is None
    assert undated["warnings"]


# --- display ---------------------------------------------------------------------------


def test_axis_exaggeration() -> None:
    out = ex("display.axis_exaggeration")
    assert out["shown_ratio"] == pytest.approx(5)
    assert out["lie_factor"] == pytest.approx(4 / (110 / 102 - 1))
    zero = run("display.axis_exaggeration", {"values": [2, 4], "axis_min": 0})
    assert zero["lie_factor"] == pytest.approx(1)


def test_precision_check() -> None:
    out = ex("display.precision_check")
    assert [r["justified_decimals"] for r in out["rows"]] == [2, 1]
    assert out["max_excess_decimals"] == 2


def test_contrast_ratio_known_values() -> None:
    assert run("display.contrast_ratio", {"foreground": "#000", "background": "#fff"})[
        "ratio"
    ] == pytest.approx(21)
    grey = ex("display.contrast_ratio")
    assert grey["ratio"] == pytest.approx(4.48, abs=0.01)
    assert grey["passes_aa_text"] is False
    assert grey["passes_aa_large_text"] is True


def test_label_truncation_collisions() -> None:
    out = ex("display.label_truncation")
    assert out["truncated"] == 2
    assert out["labels_in_collisions"] == 2
    assert out["min_chars_unique"] == 22


def test_steps_to_act() -> None:
    out = ex("display.steps_to_act")
    assert out["rows"][0]["seconds"] == pytest.approx(3 * 1.35 + 3 * 1.1 + 6 * 0.1)
    assert out["fastest"] == "shortcut"


def test_steps_to_act_refuses_unknown_operators() -> None:
    with pytest.raises(ValueError, match="unknown operators"):
        run("display.steps_to_act", {"flows": [{"name": "x", "operators": "M Z"}]})


def test_change_framing() -> None:
    out = ex("display.change_framing")
    assert out["point_change"] == pytest.approx(0.01)
    assert out["relative_change"] == pytest.approx(0.5)


def test_rounded_shares() -> None:
    out = ex("display.rounded_shares")
    assert out["rounded_sum"] == 99
    assert sum(out["largest_remainder_percent"]) == pytest.approx(100)


# --- audit fixes -----------------------------------------------------------------------


def test_wash_sale_uses_each_replacement_share_once_and_carries_basis() -> None:
    trades = [
        {"date": "2025-02-20", "symbol": "X", "side": "buy", "quantity": 100, "price": 50},
        {"date": "2025-03-01", "symbol": "X", "side": "buy", "quantity": 100, "price": 50},
        {"date": "2025-03-10", "symbol": "X", "side": "sell", "quantity": 100, "price": 40},
        {"date": "2025-03-12", "symbol": "X", "side": "sell", "quantity": 100, "price": 40},
    ]
    out = run("tax.wash_sale_scan", {"trades": trades})
    # The first sale is washed by the 1 March lot, whose basis rises by 10 a share; the
    # second sale sells that lot (loss 2,000) and has no replacement left.
    assert out["rows"][0]["disallowed_loss"] == pytest.approx(1000)
    assert out["rows"][1]["loss"] == pytest.approx(2000)
    assert out["rows"][1]["disallowed_loss"] == 0
    assert out["total_loss"] == pytest.approx(3000)
    assert out["allowed_loss"] == pytest.approx(2000)


def test_wash_sale_ira_replacement_gets_no_basis() -> None:
    trades = [
        {"date": "2025-01-02", "symbol": "X", "side": "buy", "quantity": 10, "price": 50},
        {"date": "2025-03-10", "symbol": "X", "side": "sell", "quantity": 10, "price": 40},
        {
            "date": "2025-03-15",
            "symbol": "X",
            "side": "buy",
            "quantity": 10,
            "price": 40,
            "account": "ira",
        },
        {
            "date": "2025-06-15",
            "symbol": "X",
            "side": "sell",
            "quantity": 10,
            "price": 39,
            "account": "ira",
        },
    ]
    out = run("tax.wash_sale_scan", {"trades": trades})
    assert out["disallowed_loss"] == pytest.approx(100)
    assert out["rows"][1]["loss"] == pytest.approx(10)


def test_availability_refuses_duplicate_names() -> None:
    with pytest.raises(ValueError, match="unique"):
        run(
            "ops.service_availability",
            {
                "components": [
                    {"name": "db", "availability": 0.9},
                    {"name": "db", "availability": 0.99},
                ]
            },
        )


def test_missed_runs_window_must_contain_the_runs() -> None:
    with pytest.raises(ValueError, match="window_end"):
        run(
            "ops.missed_runs",
            {
                "run_times": ["2026-03-02T00:00:00+00:00", "2026-03-02T01:00:00+00:00"],
                "expected_interval_minutes": 60,
                "window_end": "2026-03-02T00:30:00+00:00",
            },
        )


def test_schedule_gap_time_is_reported_as_the_real_fire_time() -> None:
    out = run(
        "ops.schedule_audit",
        {
            "run_time": "02:30",
            "run_timezone": "America/New_York",
            "run_weekdays": [6],
            "market_timezone": "America/New_York",
            "start": "2026-03-08",
            "end": "2026-03-08",
        },
    )
    assert out["market_local_times"] == ["03:30"]


def test_pattern_day_trader_applies_the_six_percent_test() -> None:
    base = EXAMPLES["account.pattern_day_trader"]
    busy = {d: 50 for d in ["2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06"]}
    out = run("account.pattern_day_trader", {**base, "total_trades": busy})
    assert out["max_in_five_days"] == 4
    assert out["flagged"] is False
    quiet = {d: 10 for d in busy}
    assert run("account.pattern_day_trader", {**base, "total_trades": quiet})["flagged"] is True


def test_wash_sale_rest_of_the_same_purchase_is_not_a_replacement() -> None:
    # Rev. Rul. 56-602: selling part of one purchase at a loss within 30 days of buying it
    # is not a wash sale on account of the shares kept from that purchase.
    trades = [
        {"date": "2025-01-02", "symbol": "X", "side": "buy", "quantity": 200, "price": 50},
        {"date": "2025-01-10", "symbol": "X", "side": "sell", "quantity": 100, "price": 40},
    ]
    out = run("tax.wash_sale_scan", {"trades": trades})
    assert out["total_loss"] == pytest.approx(1000)
    assert out["disallowed_loss"] == 0
    assert out["wash_sales"] == 0
    # A separate purchase inside the window still washes the loss.
    trades.insert(
        1, {"date": "2025-01-05", "symbol": "X", "side": "buy", "quantity": 100, "price": 45}
    )
    out = run("tax.wash_sale_scan", {"trades": trades})
    assert out["disallowed_loss"] == pytest.approx(1000)


def test_wash_sale_from_two_purchases_is_still_washed_by_the_second() -> None:
    # Selling across two purchases: the newer one, bought inside the window, still
    # replaces shares sold from the older one.
    trades = [
        {"date": "2025-01-02", "symbol": "X", "side": "buy", "quantity": 100, "price": 50},
        {"date": "2025-03-02", "symbol": "X", "side": "buy", "quantity": 100, "price": 40},
        {"date": "2025-03-10", "symbol": "X", "side": "sell", "quantity": 110, "price": 30},
    ]
    out = run("tax.wash_sale_scan", {"trades": trades})
    assert out["total_loss"] == pytest.approx(2100)
    assert out["disallowed_loss"] > 0
    assert out["wash_sales"] == 1


def test_pattern_day_trader_warns_once_finra_replaced_the_rule() -> None:
    before = ex("account.pattern_day_trader")
    assert before["warnings"] == []
    after = run(
        "account.pattern_day_trader",
        {**EXAMPLES["account.pattern_day_trader"], "as_of": "2026-06-04"},
    )
    assert any("26-10" in w for w in after["warnings"])
