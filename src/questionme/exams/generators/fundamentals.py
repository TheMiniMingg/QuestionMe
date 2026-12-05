"""Exam generators for the fundamentals and accounting pack (domain 12)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require, tickers

_ONE_OFFS = ("restructuring", "impairment", "litigation", "integration_costs", "severance")


@generator("FA-EX-01")
def recurring_one_off(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(4, 8)
    cats = rng.sample(_ONE_OFFS, 3)
    recurring = cats[0]
    add_sbc = rng.random() < 0.6
    periods = []
    for i in range(n):
        reported = round(rng.uniform(20, 120), 1)
        adj = [{"category": recurring, "amount": round(rng.uniform(4, 25), 1)}]
        # The other categories appear once or twice only.
        for other in cats[1:]:
            if rng.random() < 0.25:
                adj.append({"category": other, "amount": round(rng.uniform(2, 15), 1)})
        if add_sbc:
            adj.append(
                {"category": "stock_based_compensation", "amount": round(rng.uniform(5, 20), 1)}
            )
        rng.shuffle(adj)
        periods.append({"label": f"Q{i + 1}", "reported": reported, "adjustments": adj})
    out = ctx.calc(
        "fundamentals.adjusted_vs_reported",
        {"periods": periods, "recurring_min_periods": 3},
    )
    one_off_recurring = [c for c in out["recurring_categories"] if c in _ONE_OFFS]
    require(one_off_recurring == [recurring], "exactly one 'one-time' category recurs")
    gap = defined(out["gap_share_total"], "a defined gap")
    return ItemDraft(
        prompt=(
            "A company reports adjusted earnings and calls every adjustment except stock-based "
            "pay 'one-time'. Below are reported earnings and the adjustments added back each "
            "quarter. Over all quarters together, what share of adjusted earnings do the "
            "adjustments make up, which 'one-time' category is not one-time (it recurs in three "
            "or more quarters), and is stock-based pay added back?"
        ),
        data={"periods": periods},
        answers=[
            number(
                "adjustment_share",
                gap,
                rel_tol=0.01,
                describe="(total adjusted - total reported) / total adjusted, decimal",
            ),
            choice(
                "recurring_category",
                recurring,
                sorted(cats),
                describe="the 'one-time' category that recurs",
            ),
            flag("adds_back_stock_pay", bool(out["excludes_sbc"]), describe="true if it does"),
        ],
    )


@generator("FA-EX-02")
def stock_pay_cost(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    years = rng.randint(3, 6)
    shares = rng.uniform(100, 900)
    absorbed = rng.random() < 0.6
    periods = [{"label": "Y0", "diluted_shares": round(shares, 2), "sbc": 0, "free_cash_flow": 0}]
    for y in range(1, years + 1):
        fcf = round(rng.uniform(200, 900), 1)
        sbc = round(fcf * rng.uniform(0.1, 0.45), 1)
        bb = round(sbc * rng.uniform(0.6, 1.4), 1)
        drift = rng.uniform(0.003, 0.02) if absorbed else -rng.uniform(0.005, 0.03)
        shares *= 1 + drift
        periods.append(
            {
                "label": f"Y{y}",
                "diluted_shares": round(shares, 2),
                "sbc": sbc,
                "free_cash_flow": fcf,
                "buyback_spend": bb,
            }
        )
    out = ctx.calc("fundamentals.sbc_dilution", {"periods": periods})
    share = defined(out["sbc_share_of_fcf"], "positive free cash flow")
    return ItemDraft(
        prompt=(
            "Below are a company's diluted share counts, stock-based pay, free cash flow and "
            "buyback spending by year (Y0 is the starting share count only). Over Y1 onward, "
            "what is stock-based pay as a share of free cash flow, what is free cash flow after "
            "stock-based pay, and did the buybacks only absorb dilution (money spent, yet the "
            "share count did not fall from Y0)?"
        ),
        data={"years": periods},
        answers=[
            number("sbc_share_of_fcf", share, rel_tol=0.01, describe="decimal"),
            number(
                "fcf_after_sbc",
                out["fcf_after_sbc"],
                rel_tol=0.01,
                describe="total free cash flow minus total stock-based pay",
            ),
            flag(
                "buybacks_only_absorbed_dilution",
                bool(out["buybacks_absorbed_by_dilution"]),
                describe="true if the share count did not fall despite buybacks",
            ),
        ],
    )


@generator("FA-EX-03")
def least_cash_backed(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = tickers(rng, rng.randint(3, 5))
    rows = []
    for name in names:
        assets0 = round(rng.uniform(500, 5000), 0)
        assets1 = round(assets0 * rng.uniform(0.95, 1.25), 0)
        ni = round(assets1 * rng.uniform(0.03, 0.12), 1)
        cfo = round(ni * rng.uniform(0.3, 1.6), 1)
        rows.append(
            {
                "company": name,
                "net_income": ni,
                "operating_cash_flow": cfo,
                "total_assets_start": assets0,
                "total_assets_end": assets1,
            }
        )
    out = ctx.calc(
        "fundamentals.accruals",
        {
            "periods": [
                {
                    "label": r["company"],
                    "net_income": r["net_income"],
                    "operating_cash_flow": r["operating_cash_flow"],
                    "total_assets_start": r["total_assets_start"],
                    "total_assets_end": r["total_assets_end"],
                }
                for r in rows
            ]
        },
    )
    ratios = sorted(out["rows"], key=lambda r: r["accruals_ratio"], reverse=True)
    best = ratios[0]
    require(best["accruals_ratio"] - ratios[1]["accruals_ratio"] > 0.005, "a clear leader")
    return ItemDraft(
        prompt=(
            "For each company below, take accruals as net income minus operating cash flow, "
            "scaled by average total assets (start and end of year). Which company's profit is "
            "least backed by cash, and what is its accruals ratio?"
        ),
        data={"companies": rows},
        answers=[
            choice("company", best["label"], names, describe="the company's name"),
            number(
                "accruals_ratio",
                best["accruals_ratio"],
                rel_tol=0.01,
                abs_tol=0.0005,
                describe="(net income - operating cash flow) / average total assets, decimal",
            ),
        ],
    )


@generator("FA-EX-04")
def receivables_outgrow_sales(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    rev0 = round(rng.uniform(500, 5000), 0)
    growth = rng.uniform(-0.05, 0.25)
    rev1 = round(rev0 * (1 + growth), 0)
    cogs0 = round(rev0 * rng.uniform(0.4, 0.75), 0)
    cogs1 = round(cogs0 * (1 + growth + rng.uniform(-0.03, 0.03)), 0)
    rec0 = round(rev0 * rng.uniform(0.08, 0.2), 0)
    planted = rng.random() < 2 / 3
    extra = rng.uniform(0.15, 0.5) if planted else rng.uniform(-0.05, 0.05)
    rec1 = round(rec0 * (1 + growth + extra), 0)
    inv0 = round(cogs0 * rng.uniform(0.1, 0.25), 0)
    inv1 = round(inv0 * (1 + growth + rng.uniform(-0.05, 0.05)), 0)
    pay0 = round(cogs0 * rng.uniform(0.08, 0.15), 0)
    pay1 = round(pay0 * (1 + growth), 0)
    periods = [
        {
            "label": "last year",
            "revenue": rev0,
            "cost_of_goods_sold": cogs0,
            "receivables": rec0,
            "inventory": inv0,
            "payables": pay0,
        },
        {
            "label": "this year",
            "revenue": rev1,
            "cost_of_goods_sold": cogs1,
            "receivables": rec1,
            "inventory": inv1,
            "payables": pay1,
        },
    ]
    out = ctx.calc("fundamentals.working_capital", {"periods": periods})
    gap = defined(out["receivables_minus_revenue_growth"], "receivables to compare")
    require(abs(gap - 0.1) > 0.02, "clearly on one side of 10 points")
    return ItemDraft(
        prompt=(
            "Management says this year's revenue growth was 'high quality'. Below are two years "
            "of revenue, cost of sales, receivables, inventory and payables (balances are at "
            "year end; DSO = year-end receivables / revenue x 365). How "
            "many days did days sales outstanding change by, how many points faster (or slower, "
            "negative) did receivables grow than revenue, and did receivables outgrow revenue by "
            "more than 10 points?"
        ),
        data={"years": periods},
        answers=[
            number(
                "dso_change_days",
                out["dso_change"],
                rel_tol=0.02,
                abs_tol=0.3,
                describe="this year's DSO minus last year's, in days",
            ),
            number(
                "receivables_minus_revenue_growth",
                gap,
                rel_tol=0.02,
                abs_tol=0.003,
                describe="receivables growth minus revenue growth, decimal",
            ),
            flag("outgrew_by_10_points", gap > 0.1, describe="true if the gap is above 0.10"),
        ],
    )


@generator("FA-EX-05")
def m_score(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng

    def year(sales: float) -> dict[str, float]:
        ta = round(sales * rng.uniform(0.8, 1.6), 0)
        return {
            "receivables": round(sales * rng.uniform(0.08, 0.2), 0),
            "sales": round(sales, 0),
            "cost_of_goods_sold": round(sales * rng.uniform(0.45, 0.7), 0),
            "current_assets": round(ta * rng.uniform(0.25, 0.4), 0),
            "net_ppe": round(ta * rng.uniform(0.3, 0.45), 0),
            "securities": 0.0,
            "total_assets": ta,
            "depreciation": round(ta * rng.uniform(0.03, 0.06), 0),
            "sga": round(sales * rng.uniform(0.1, 0.2), 0),
            "income_continuing_ops": round(sales * rng.uniform(0.04, 0.12), 0),
            "operating_cash_flow": round(sales * rng.uniform(0.02, 0.14), 0),
            "current_liabilities": round(ta * rng.uniform(0.1, 0.2), 0),
            "long_term_debt": round(ta * rng.uniform(0.1, 0.3), 0),
        }

    s0 = rng.uniform(800, 8000)
    prior = year(s0)
    current = year(s0 * rng.uniform(0.95, 1.5))
    out = ctx.calc("fundamentals.beneish_m_score", {"prior": prior, "current": current})
    m = out["m_score"]
    require(abs(m + 1.78) > 0.1, "clearly on one side of the cut-off")
    keys = ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]
    contrib = sorted((_W[k] * (out[k] - (0 if k == "tata" else 1)), k) for k in keys)
    require(contrib[-1][0] - contrib[-2][0] > 0.02, "one index clearly leads")
    return ItemDraft(
        prompt=(
            "Compute the Beneish (1999) eight-variable M-score from the two years of statements "
            "below (securities are zero; income is from continuing operations). Is it above the "
            "-1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) "
            "contributes most, measured as its weight times its deviation from neutral (1 for "
            "the ratios, 0 for tata), signed so that it pushes the score up?"
        ),
        data={"prior_year": prior, "current_year": current},
        answers=[
            number("m_score", m, rel_tol=0.02, abs_tol=0.03, describe="the M-score"),
            flag("above_cutoff", bool(out["above_threshold"]), describe="true if above -1.78"),
            choice(
                "largest_contributor",
                str(out["largest_contributor"]),
                keys,
                describe="index name",
            ),
        ],
    )


_W = {
    "dsri": 0.920,
    "gmi": 0.528,
    "aqi": 0.404,
    "sgi": 0.892,
    "depi": 0.115,
    "sgai": -0.172,
    "tata": 4.679,
    "lvgi": -0.327,
}
