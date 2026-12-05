"""Exam generators for the sector and industry dynamics pack (domain 16)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require, tickers


@generator("SI-EX-01")
def customer_concentration(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    total = round(rng.uniform(500, 20_000), 0)
    names = [f"customer {c}" for c in "ABCDEFG"[: rng.randint(4, 7)]]
    concentrated = rng.random() < 2 / 3
    items = []
    left = total * rng.uniform(0.5, 0.85)
    for i, n in enumerate(names):
        top = rng.uniform(0.12, 0.35) if concentrated and i < 2 else rng.uniform(0.02, 0.09)
        v = round(min(total * top, left * 0.9), 0)
        left -= v
        items.append({"name": n, "value": v})
    out = ctx.calc("sector.concentration", {"items": items, "total": total, "threshold": 0.1})
    shares = sorted(out["shares"].values())
    require(all(abs(s - 0.1) > 0.003 for s in shares), "no share sits on the 10% line")
    return ItemDraft(
        prompt=(
            f"Management calls its customer base 'well diversified'. Revenue was {total:,.0f}; "
            "the named customers below bought the amounts shown and the rest came from many "
            "small buyers. What is the largest customer's share of revenue, what is the "
            "Herfindahl index of the named customers' shares of total revenue (sum of their "
            "squared shares, as decimals; the small buyers are left out), and how many "
            "customers are at or above 10% of revenue?"
        ),
        data={"revenue": total, "customers": items},
        answers=[
            number("top_customer_share", out["top1_share"], rel_tol=0.01, describe="decimal"),
            number("hhi", out["hhi"], rel_tol=0.02, describe="sum of squared shares, 0-1"),
            number(
                "customers_above_10pct",
                out["above_threshold"],
                abs_tol=0.4,
                describe="count",
            ),
        ],
    )


@generator("SI-EX-02")
def customer_loss(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    rev = round(rng.uniform(500, 20_000), 0)
    oi = round(rev * rng.uniform(0.05, 0.2), 0)
    lost = round(rev * rng.uniform(0.08, 0.3), 0)
    cm = round(rng.uniform(0.25, 0.6), 2)
    savings = round(lost * rng.uniform(0.0, 0.05), 0)
    inputs = {
        "revenue": rev,
        "operating_income": oi,
        "lost_revenue": lost,
        "contribution_margin": cm,
        "cost_savings": savings,
    }
    out = ctx.calc("sector.revenue_at_risk", inputs)
    change = defined(out["operating_income_change"], "income is not zero")
    return ItemDraft(
        prompt=(
            f"A company has revenue of {rev:,.0f} and operating income of {oi:,.0f}. Its largest "
            f"customer buys {lost:,.0f} a year at a {cm:.0%} contribution margin (revenue less "
            f"variable costs). If the customer leaves, fixed costs stay except {savings:,.0f} of "
            "savings. What would operating income be, and by what share would it change?"
        ),
        data=inputs,
        answers=[
            number(
                "operating_income_after",
                out["operating_income_after"],
                rel_tol=0.01,
                abs_tol=1.0,
                describe="operating income after the loss",
            ),
            number("income_change", change, rel_tol=0.01, describe="relative change, decimal"),
        ],
    )


@generator("SI-EX-03")
def operating_leverage(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    rev = round(rng.uniform(500, 20_000), 0)
    vc = round(rev * rng.uniform(0.3, 0.6), 0)
    fc = round((rev - vc) * rng.uniform(0.5, 0.9), 0)
    change = round(rng.choice([-1, 1]) * rng.uniform(0.03, 0.2), 3)
    inputs = {"revenue": rev, "variable_costs": vc, "fixed_costs": fc, "revenue_change": change}
    out = ctx.calc("sector.operating_leverage", inputs)
    return ItemDraft(
        prompt=(
            f"A business has revenue of {rev:,.0f}, variable costs of {vc:,.0f} (they scale with "
            f"revenue) and fixed costs of {fc:,.0f}. A forecast holds the operating margin "
            f"constant while revenue changes by {change:+.1%}. What is the degree of operating "
            "leverage, and by what share would operating income actually change?"
        ),
        data=inputs,
        answers=[
            number(
                "degree_of_operating_leverage",
                defined(out["degree_of_operating_leverage"], "income not zero"),
                rel_tol=0.01,
                describe="contribution / operating income",
            ),
            number(
                "income_change",
                defined(out["operating_income_change"], "income not zero"),
                rel_tol=0.01,
                describe="relative change in operating income, decimal",
            ),
        ],
    )


@generator("SI-EX-04")
def peak_margins(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(10, 20)
    mean = rng.uniform(0.05, 0.15)
    hist = [round(max(0.005, rng.gauss(mean, mean * 0.35)), 4) for _ in range(n)]
    peak = rng.random() < 2 / 3
    cur = round(max(hist) * rng.uniform(1.0, 1.15), 4) if peak else round(mean, 4)
    rev = round(rng.uniform(1_000, 50_000), 0)
    out = ctx.calc("sector.margin_cycle", {"margins": [*hist, cur], "current_revenue": rev})
    pct = out["percentile"]
    require(abs(pct - 0.9) > 0.03, "clearly on one side of the 90th percentile")
    return ItemDraft(
        prompt=(
            f"A cyclical company is valued at 12 times this year's earnings. This year's "
            f"operating margin is {cur:.2%} on revenue of {rev:,.0f}; its margins in past "
            "years are below. What share of past margins are at or below this year's, what "
            "would earnings be at the average past margin, and is this year a peak (at or above "
            "the 90th percentile)?"
        ),
        data={"past_margins": hist, "current_margin": cur, "revenue": rev},
        answers=[
            number("percentile", pct, rel_tol=0.01, abs_tol=0.01, describe="decimal"),
            number(
                "normalized_earnings",
                out["normalized_earnings"],
                rel_tol=0.01,
                describe="revenue x mean past margin",
            ),
            flag("at_peak", bool(out["at_peak"]), describe="true if at or above 0.9"),
        ],
    )


@generator("SI-EX-05")
def peer_overlap(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    segs = rng.sample(["chips", "software", "services", "devices", "cloud", "networking"], 4)

    def mix(k: int) -> dict[str, float]:
        chosen = rng.sample(segs, k)
        w = [rng.uniform(0.1, 1) for _ in chosen]
        s = sum(w)
        raw = [round(x / s, 2) for x in w]
        raw[-1] = round(1 - sum(raw[:-1]), 2)
        return {c: v for c, v in zip(chosen, raw, strict=True) if v > 0}

    company = mix(rng.randint(2, 3))
    names = tickers(rng, rng.randint(3, 5))
    peers = [{"name": n, "mix": mix(rng.randint(1, 3))} for n in names]
    for p in [{"name": "company", "mix": company}, *peers]:
        require(abs(sum(p["mix"].values()) - 1) < 1e-9 and min(p["mix"].values()) > 0, "valid")
    out = ctx.calc(
        "sector.segment_overlap", {"company": {"name": "company", "mix": company}, "peers": peers}
    )
    ov = sorted(r["overlap"] for r in out["rows"])
    require(ov[-1] - ov[-2] > 0.03 and ov[1] - ov[0] > 0.03, "clear closest and weakest")
    return ItemDraft(
        prompt=(
            "Below are revenue shares by segment for a company and its listed peers. Measure "
            "each peer's overlap as the sum over segments of the smaller of the two shares. "
            "Which peer is closest, which is weakest, and what is the average overlap?"
        ),
        data={"company": company, "peers": peers},
        answers=[
            choice("closest_peer", str(out["closest_peer"]), names, describe="peer name"),
            choice("weakest_peer", str(out["weakest_peer"]), names, describe="peer name"),
            number(
                "mean_overlap",
                out["mean_overlap"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="decimal",
            ),
        ],
    )
