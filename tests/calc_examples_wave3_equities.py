"""Example inputs for the wave 3 equity calculations (fundamentals, valuation, flows,
sectors, currency).

Merged into ``calc_examples.EXAMPLES``. Generated fake data only.
"""

from __future__ import annotations

import numpy as np

_g = np.random.default_rng(1303)
_PRICES = [float(v) for v in 100 * np.cumprod(1 + _g.normal(0.0004, 0.012, 300))]

_BENEISH_YEAR = {
    "receivables": 120.0,
    "sales": 1000.0,
    "cost_of_goods_sold": 600.0,
    "current_assets": 400.0,
    "net_ppe": 500.0,
    "total_assets": 1200.0,
    "depreciation": 50.0,
    "sga": 150.0,
    "income_continuing_ops": 90.0,
    "operating_cash_flow": 110.0,
    "current_liabilities": 200.0,
    "long_term_debt": 300.0,
}

EXAMPLES: dict[str, dict] = {
    "fundamentals.sbc_dilution": {
        "periods": [
            {"label": "Y1", "diluted_shares": 100, "sbc": 0, "free_cash_flow": 0},
            {
                "label": "Y2",
                "diluted_shares": 102,
                "sbc": 30,
                "free_cash_flow": 120,
                "buyback_spend": 40,
            },
            {
                "label": "Y3",
                "diluted_shares": 104,
                "sbc": 35,
                "free_cash_flow": 130,
                "buyback_spend": 50,
            },
        ]
    },
    "fundamentals.adjusted_vs_reported": {
        "periods": [
            {
                "label": f"Q{i}",
                "reported": 50 + i,
                "adjustments": [
                    {"category": "restructuring", "amount": 8},
                    {"category": "stock_based_compensation", "amount": 12},
                ],
            }
            for i in range(1, 5)
        ]
    },
    "fundamentals.accruals": {
        "periods": [
            {
                "label": "Y1",
                "net_income": 100,
                "operating_cash_flow": 120,
                "total_assets_start": 900,
                "total_assets_end": 1000,
            },
            {
                "label": "Y2",
                "net_income": 130,
                "operating_cash_flow": 70,
                "total_assets_start": 1000,
                "total_assets_end": 1150,
            },
        ]
    },
    "fundamentals.working_capital": {
        "periods": [
            {
                "label": "Y1",
                "revenue": 1000,
                "cost_of_goods_sold": 600,
                "receivables": 120,
                "inventory": 90,
                "payables": 70,
            },
            {
                "label": "Y2",
                "revenue": 1100,
                "cost_of_goods_sold": 650,
                "receivables": 170,
                "inventory": 130,
                "payables": 75,
            },
        ]
    },
    "fundamentals.organic_growth": {
        "prior_revenue": 1000,
        "current_revenue": 1180,
        "acquired_revenue": 120,
        "fx_effect": 25,
        "divested_revenue": 20,
    },
    "fundamentals.beneish_m_score": {
        "prior": _BENEISH_YEAR,
        "current": {
            **_BENEISH_YEAR,
            "receivables": 190.0,
            "sales": 1250.0,
            "income_continuing_ops": 160.0,
            "operating_cash_flow": 60.0,
        },
    },
    "fundamentals.cash_runway": {
        "cash": 48_000_000,
        "monthly_net_burn": [2.1e6, 2.4e6, 2.6e6, 3.0e6],
        "undrawn_credit": 10_000_000,
        "minimum_cash": 5_000_000,
    },
    "valuation.dcf": {
        "cash_flows": [100, 110, 120, 130, 140],
        "discount_rate": 0.09,
        "terminal_growth": 0.03,
    },
    "valuation.dcf_sensitivity": {
        "cash_flows": [100, 110, 120, 130, 140],
        "discount_rate": 0.09,
        "terminal_growth": 0.03,
    },
    "valuation.reverse_dcf": {
        "target_value": 3000,
        "base_cash_flow": 100,
        "years": 10,
        "discount_rate": 0.09,
        "terminal_growth": 0.03,
        "historical_growth": 0.06,
    },
    "valuation.ev_bridge": {
        "enterprise_value": 10_000,
        "debt": 2_000,
        "cash": 500,
        "leases": 300,
        "minority_interest": 100,
        "basic_shares": 200,
        "share_price": 40,
        "options": [{"count": 10, "strike": 25}, {"count": 5, "strike": 60}],
        "rsus": 4,
        "convertibles": [{"shares_if_converted": 20, "face_value": 600}],
    },
    "valuation.wacc": {
        "risk_free": 0.042,
        "beta": 1.2,
        "equity_risk_premium": 0.05,
        "pre_tax_cost_of_debt": 0.065,
        "tax_rate": 0.21,
        "equity_market_value": 8000,
        "debt_market_value": 2000,
        "equity_book_value": 2500,
        "debt_book_value": 2100,
    },
    "valuation.justified_multiple": {
        "peers": [
            {"name": "AA1", "roe": 0.25, "growth": 0.06, "observed_pe": 22},
            {"name": "BB2", "roe": 0.10, "growth": 0.04, "observed_pe": 14},
            {"name": "CC3", "roe": 0.18, "growth": 0.05, "observed_pe": 16},
        ],
        "cost_of_equity": 0.09,
    },
    "valuation.scenario_value": {
        "scenarios": [
            {"name": "bear", "probability": 0.25, "value": 30},
            {"name": "base", "probability": 0.5, "value": 55},
            {"name": "bull", "probability": 0.25, "value": 90},
        ],
        "price": 50,
    },
    "flows.vol_target_rebalance": {
        "aum": 300e9,
        "target_vol": 0.10,
        "realized_vol_before": 0.11,
        "realized_vol_after": 0.22,
        "adv_dollars": 450e9,
    },
    "flows.trend_signal": {"prices": _PRICES, "lookbacks": [20, 60, 120, 250]},
    "flows.rebalance_flow": {
        "aum": 1e9,
        "target_equity_weight": 0.6,
        "equity_return": 0.08,
        "bond_return": -0.02,
        "band": 0.01,
        "equity_adv_dollars": 2e8,
    },
    "flows.buyback_blackout": {
        "fiscal_quarter_end": "2026-03-31",
        "earnings_date": "2026-04-28",
        "check_date": "2026-04-10",
        "remaining_authorization_dollars": 5e8,
        "average_daily_volume_shares": 2e6,
        "price": 50,
    },
    "flows.leveraged_etf_rebalance": {
        "aum": 2e9,
        "leverage": 3,
        "index_return": -0.04,
        "adv_dollars": 5e8,
    },
    "flows.report_lag": {
        "reports": [
            {
                "name": "futures positioning",
                "as_of": "2026-03-03",
                "published": "2026-03-06",
                "max_age_days": 10,
            },
            {
                "name": "short interest",
                "as_of": "2026-02-27",
                "published": "2026-03-10",
                "max_age_days": 14,
            },
        ],
        "decision_date": "2026-03-09",
    },
    "sector.concentration": {
        "items": [
            {"name": "C1", "value": 220},
            {"name": "C2", "value": 150},
            {"name": "C3", "value": 60},
        ],
        "total": 1000,
    },
    "sector.revenue_at_risk": {
        "revenue": 1000,
        "operating_income": 120,
        "lost_revenue": 220,
        "contribution_margin": 0.35,
        "cost_savings": 10,
    },
    "sector.operating_leverage": {
        "revenue": 1000,
        "variable_costs": 450,
        "fixed_costs": 420,
        "revenue_change": -0.1,
    },
    "sector.margin_cycle": {
        "margins": [0.08, 0.11, 0.06, 0.09, 0.12, 0.07, 0.10, 0.15],
        "current_revenue": 2000,
    },
    "sector.input_cost_sensitivity": {
        "revenue": 1000,
        "operating_income": 100,
        "input_spend": 300,
        "input_price_change": 0.2,
        "pass_through": 0.5,
        "hedged_share": 0.25,
    },
    "sector.segment_overlap": {
        "company": {"name": "us", "mix": {"chips": 0.7, "software": 0.3}},
        "peers": [
            {"name": "P1", "mix": {"chips": 0.9, "services": 0.1}},
            {"name": "P2", "mix": {"software": 0.8, "services": 0.2}},
        ],
    },
    "fx.return_decomposition": {
        "price_start_local": 100,
        "price_end_local": 108,
        "fx_start": 1.10,
        "fx_end": 1.04,
    },
    "fx.hedge_cost": {
        "spot": 1.10,
        "home_rate": 0.045,
        "foreign_rate": 0.025,
        "tenor_years": 0.25,
        "market_forward": 1.1052,
    },
    "fx.adr_parity": {
        "adr_price": 41.0,
        "ordinary_price": 1350.0,
        "ordinary_per_adr": 4,
        "fx": 0.0075,
        "fee_per_adr": 0.02,
    },
    "fx.currency_exposure": {
        "reporting_currency": "USD",
        "lines": [
            {"currency": "USD", "revenue": 400, "costs": 500},
            {"currency": "EUR", "revenue": 350, "costs": 150},
            {"currency": "JPY", "revenue": 250, "costs": 50},
        ],
        "reporting_currency_move": 0.1,
    },
    "fx.ownership_structure": {
        "classes": [
            {"name": "A", "shares": 800, "votes_per_share": 1, "insider_shares": 20},
            {"name": "B", "shares": 200, "votes_per_share": 10, "insider_shares": 180},
        ],
        "contract_revenue_share": 0.4,
    },
    "fx.dividend_withholding": {
        "gross_yield": 0.04,
        "withholding_rate": 0.35,
        "reclaimable_to_rate": 0.15,
        "adr_fee_per_share": 0.03,
        "price": 25,
    },
    "fx.session_overlap": {
        "home": {
            "name": "New York",
            "timezone": "America/New_York",
            "open": "09:30",
            "close": "16:00",
        },
        "foreign": {
            "name": "Frankfurt",
            "timezone": "Europe/Berlin",
            "open": "09:00",
            "close": "17:30",
        },
        "on": "2026-03-16",
    },
}
