"""Example inputs for the wave 3 operations calculations (broker and tax, other markets,
infrastructure and cost, UI).

Merged into ``calc_examples.EXAMPLES``. Generated fake data only.
"""

from __future__ import annotations

EXAMPLES: dict[str, dict] = {
    "tax.wash_sale_scan": {
        "trades": [
            {"date": "2026-01-05", "symbol": "ABC", "side": "buy", "quantity": 100, "price": 50},
            {"date": "2026-03-02", "symbol": "ABC", "side": "sell", "quantity": 100, "price": 40},
            {
                "date": "2026-03-20",
                "symbol": "ABC",
                "side": "buy",
                "quantity": 60,
                "price": 41,
                "account": "ira",
            },
        ]
    },
    "tax.lot_relief": {
        "lots": [
            {"acquired": "2024-02-01", "quantity": 50, "cost_per_share": 20},
            {"acquired": "2025-11-01", "quantity": 50, "cost_per_share": 45},
        ],
        "sell_quantity": 50,
        "sell_price": 40,
        "sell_date": "2026-03-01",
        "short_term_rate": 0.37,
        "long_term_rate": 0.2,
    },
    "tax.after_tax_return": {
        "gain": 10_000,
        "acquired": "2025-06-10",
        "sell_date": "2026-05-01",
        "short_term_rate": 0.35,
        "long_term_rate": 0.15,
    },
    "tax.section_1256": {"gain": 20_000, "short_term_rate": 0.37, "long_term_rate": 0.2},
    "tax.qualified_dividend": {
        "ex_dividend_date": "2026-05-15",
        "buy_date": "2026-05-01",
        "sell_date": "2026-06-10",
    },
    "account.margin_call_price": {"shares": 500, "price": 80, "loan": 25_000, "maintenance": 0.3},
    "account.pattern_day_trader": {
        "day_trades": ["2026-03-02", "2026-03-03", "2026-03-03", "2026-03-05"],
        "account_equity": 18_000,
        "as_of": "2026-03-06",
    },
    "account.settlement_check": {
        "starting_settled_cash": 1000,
        "trades": [
            {"date": "2026-03-02", "symbol": "AAA", "side": "buy", "quantity": 10, "price": 100},
            {"date": "2026-03-03", "symbol": "AAA", "side": "sell", "quantity": 10, "price": 101},
            {"date": "2026-03-03", "symbol": "BBB", "side": "buy", "quantity": 10, "price": 100},
            {"date": "2026-03-03", "symbol": "BBB", "side": "sell", "quantity": 10, "price": 102},
        ],
    },
    "account.assignment_cash_need": {
        "puts": [
            {"symbol": "AAA", "strike": 50, "contracts": 3, "underlying_price": 48},
            {"symbol": "BBB", "strike": 120, "contracts": 1, "underlying_price": 130},
        ],
        "cash": 20_000,
    },
    "account.short_option_margin": {
        "options": [
            {
                "kind": "put",
                "strike": 95,
                "underlying_price": 100,
                "premium": 1.5,
                "contracts": 2,
            },
            {
                "kind": "call",
                "strike": 110,
                "underlying_price": 100,
                "premium": 0.8,
                "contracts": 1,
            },
        ]
    },
    "betting.implied_probability": {"odds": [-150, 130], "format": "american"},
    "betting.parlay_pricing": {
        "legs": [
            {"decimal_odds": 1.91, "fair_probability": 0.5},
            {"decimal_odds": 1.91, "fair_probability": 0.5},
            {"decimal_odds": 1.91, "fair_probability": 0.5},
        ],
        "offered_decimal_odds": 6.0,
    },
    "betting.prediction_market_return": {
        "price": 0.62,
        "probability": 0.68,
        "fee_on_profit": 0.02,
        "days_to_resolution": 120,
        "cash_rate": 0.04,
    },
    "betting.closing_line_value": {
        "bets": [
            {
                "taken_decimal_odds": 2.1,
                "closing_decimal_odds": 1.95,
                "closing_fair_probability": 0.5,
            },
            {
                "taken_decimal_odds": 1.8,
                "closing_decimal_odds": 1.9,
                "closing_fair_probability": 0.51,
            },
            {
                "taken_decimal_odds": 3.0,
                "closing_decimal_odds": 2.7,
                "closing_fair_probability": 0.36,
            },
        ]
    },
    "crypto.perp_funding": {
        "funding_rates": [0.0001, 0.0003, 0.0002, -0.0001, 0.0004, 0.0003],
        "side": "long",
        "notional": 50_000,
    },
    "crypto.liquidation_price": {
        "side": "long",
        "entry": 60_000,
        "leverage": 10,
        "maintenance_margin_rate": 0.005,
        "daily_volatility": 0.03,
        "horizon_days": 7,
    },
    "ops.schedule_audit": {
        "run_time": "20:30",
        "run_timezone": "UTC",
        "market_timezone": "America/New_York",
        "start": "2026-01-01",
        "end": "2026-12-31",
        "market_holidays": ["2026-01-01", "2026-07-03", "2026-12-25"],
    },
    "ops.missed_runs": {
        "run_times": [
            "2026-03-02T09:00:00+00:00",
            "2026-03-02T10:00:00+00:00",
            "2026-03-02T13:00:00+00:00",
            "2026-03-02T13:10:00+00:00",
            "2026-03-02T14:00:00+00:00",
        ],
        "expected_interval_minutes": 60,
    },
    "ops.cost_projection": {
        "items": [
            {"name": "compute", "monthly_cost": 120, "monthly_growth": 0.05},
            {"name": "data feed", "monthly_cost": 300},
            {"name": "model calls", "monthly_cost": 80, "monthly_growth": 0.15},
        ],
        "months": 12,
        "monthly_budget": 700,
    },
    "ops.rate_limit_budget": {
        "calls_per_item": 3,
        "items_per_run": 500,
        "runs_per_day": 6,
        "run_minutes": 10,
        "retry_share": 0.05,
        "limit_per_minute": 120,
        "limit_per_day": 25_000,
    },
    "ops.retry_amplification": {
        "failure_probability": 0.3,
        "max_retries": 3,
        "layers": 3,
        "base_rate": 50,
    },
    "ops.service_availability": {
        "components": [
            {"name": "scheduler", "availability": 0.999},
            {"name": "data vendor", "availability": 0.995},
            {"name": "database", "availability": 0.99, "replicas": 2},
        ],
        "target": 0.995,
    },
    "ops.run_durations": {
        "durations_minutes": [12, 13, 12.5, 14, 15, 15.5, 17, 18, 18.5, 20],
        "deadline_minutes": 30,
    },
    "ops.expiry_scan": {
        "items": [
            {"name": "data vendor key", "expires": "2026-12-20"},
            {"name": "site certificate", "expires": "2027-02-01"},
            {"name": "broker token", "expires": "2026-11-30"},
        ],
        "as_of": "2026-12-03",
    },
    "display.axis_exaggeration": {"values": [102, 105, 110], "axis_min": 100},
    "display.precision_check": {
        "metrics": [
            {"name": "win rate", "value": 0.5634, "standard_error": 0.031, "shown_decimals": 4},
            {"name": "sharpe", "value": 1.23, "standard_error": 0.4, "shown_decimals": 2},
        ]
    },
    "display.contrast_ratio": {"foreground": "#777777", "background": "#ffffff"},
    "display.label_truncation": {
        "labels": ["Momentum long-short US", "Momentum long-short EU", "Carry"],
        "max_chars": 12,
    },
    "display.steps_to_act": {
        "flows": [
            {"name": "menu", "operators": "M P B B M P B B M P B B"},
            {"name": "shortcut", "operators": "M K K"},
        ]
    },
    "display.change_framing": {"before": 0.02, "after": 0.03},
    "display.rounded_shares": {"values": [1, 1, 1], "decimals": 0},
}
