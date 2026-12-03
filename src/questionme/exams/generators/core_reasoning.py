"""Exam generators for the core reasoning pack (CR-EX-01 to CR-EX-04)."""

from __future__ import annotations

from questionme.exams import GenContext, ItemDraft, choice, generator, number, pick
from questionme.exams.framework import Computed
from questionme.exams.generators._common import require, tickers

# Each topic: a conclusion, one condition it cannot do without, two pairs of conditions where
# either one is enough, and statements that sound relevant but carry no weight.
_TOPICS = [
    {
        "conclusion": "{t} keeps outperforming its sector this quarter",
        "must": "{t} keeps its largest customer contract",
        "pairs": [
            ("unit sales grow faster than the sector", "average selling prices rise"),
            ("gross margin holds above last year", "operating costs fall as planned"),
        ],
        "noise": ["{t} moved its headquarters last year", "the CEO gave a well-received interview"],
    },
    {
        "conclusion": "a short-put programme on {t} stays profitable this year",
        "must": "{t} has no single-day fall larger than the put cushion",
        "pairs": [
            (
                "implied vol stays above realised vol",
                "the premium collected beats the cost of hedging",
            ),
            ("margin requirements stay unchanged", "the account keeps spare collateral"),
        ],
        "noise": [
            "options on {t} are popular with retail traders",
            "the strategy has a catchy name",
        ],
    },
    {
        "conclusion": "the {t} pairs trade converges within three months",
        "must": "the two legs stay cointegrated",
        "pairs": [
            ("the spread's half-life stays under a month", "a catalyst forces the gap shut"),
            (
                "borrow on the short leg stays available",
                "the short leg can be replaced by a liquid proxy",
            ),
        ],
        "noise": ["the pair was suggested on a forum", "both legs report in the same week"],
    },
    {
        "conclusion": "a momentum strategy on {t} beats buy-and-hold after costs",
        "must": "trading costs stay below the strategy's gross edge",
        "pairs": [
            (
                "trends last longer than the lookback",
                "the signal reacts within a day of a trend change",
            ),
            ("turnover stays near its backtest level", "fills come at or inside the quoted spread"),
        ],
        "noise": ["momentum was popular last decade", "the backtest chart looks smooth"],
    },
]


@generator("CR-EX-01")
def linchpin(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    topic = rng.choice(_TOPICS)
    sym = tickers(rng, 1)[0]
    pair_a, pair_b = topic["pairs"]
    premises = [
        ("must", topic["must"]),
        ("a1", pair_a[0]),
        ("a2", pair_a[1]),
        ("b1", pair_b[0]),
        ("b2", pair_b[1]),
    ]
    premises += [("noise", rng.choice(topic["noise"]))]
    rng.shuffle(premises)
    labels = [f"P{k + 1}" for k in range(len(premises))]
    by_role = {role: lab for (role, _), lab in zip(premises, labels, strict=True)}
    lines = [
        f"{lab}: {text.format(t=sym)}." for (_, text), lab in zip(premises, labels, strict=True)
    ]
    # the reasoning is given in words, not labels: the model has to find which requirement
    # has no fallback and map it back to its premise
    texts = dict(premises)
    needs = [
        texts["must"].format(t=sym),
        f"{texts['a1'].format(t=sym)}, or failing that {texts['a2'].format(t=sym)}",
        f"{texts['b2'].format(t=sym)}, or else {texts['b1'].format(t=sym)}",
    ]
    rng.shuffle(needs)
    return ItemDraft(
        prompt=(
            f"An analyst argues that {topic['conclusion'].format(t=sym)}. Premises:\n"
            + "\n".join(lines)
            + "\nThe analyst's reasoning: the case needs three things to hold together: "
            + "; ".join(needs)
            + ". Which single premise, if false, flips the conclusion?"
        ),
        answers=[
            choice(
                "linchpin",
                by_role["must"],
                labels,
                describe="label of the premise whose negation flips the conclusion",
            )
        ],
    )


@generator("CR-EX-02")
def boundary_cases(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    loss = rng.choice([2, 3, 5, 8, 10])
    days = rng.choice([5, 10, 20, 30])
    cases = [
        ("at_loss_limit", {"loss_pct": loss, "days_held": max(1, days // 2)}, True),
        (
            "just_past_loss",
            {"loss_pct": round(loss + 0.01, 2), "days_held": max(1, days // 2)},
            True,
        ),
        ("at_day_limit", {"loss_pct": round(loss / 2, 2), "days_held": days}, True),
        ("day_before_limit", {"loss_pct": round(loss / 2, 2), "days_held": days - 1}, True),
        ("zero_days", {"loss_pct": 0, "days_held": 0}, True),
        ("missing_loss", {"loss_pct": None, "days_held": max(1, days // 2)}, True),
        ("negative_days", {"loss_pct": round(loss / 2, 2), "days_held": -1}, True),
        (
            "typical_inside",
            {"loss_pct": round(loss * rng.uniform(0.2, 0.6), 2), "days_held": max(1, days // 3)},
            False,
        ),
        ("deep_past_both", {"loss_pct": loss * 5, "days_held": days * 4}, False),
        (
            "another_inside",
            {"loss_pct": round(loss * rng.uniform(0.2, 0.6), 2), "days_held": max(1, days // 4)},
            False,
        ),
    ]
    keep = rng.sample(cases, rng.randint(7, 10))
    labels = [f"T{k + 1}" for k in range(len(keep))]
    shown = {lab: c[1] for lab, c in zip(labels, keep, strict=True)}
    want = [lab for lab, c in zip(labels, keep, strict=True) if c[2]]
    require(len(want) >= 3 and len(want) < len(labels), "no mix of cases")
    return ItemDraft(
        prompt=(
            f"A rule exits a trade if the loss exceeds {loss}% or the days held reach {days}. "
            "From the candidate test inputs listed, pick those worth writing tests for: values "
            "at a limit, just past or just before one, and invalid inputs (zero, missing, "
            "negative). Leave out ordinary values well inside or far past the limits."
        ),
        data={"candidates": shown},
        answers=[
            pick("boundary_cases", want, labels, describe="labels of the inputs worth testing")
        ],
    )


def _recompute(ctx: GenContext, values: list[float], stat: str) -> Computed:
    """The table's own total or mean, recomputed by the tested function."""
    out = ctx.calc("data.table_recompute", {"values": values, f"reported_{stat}": 0.0})
    return next(c for c in out["checks"] if c["statistic"] == stat)["recomputed"]


@generator("CR-EX-03")
def misread_table(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    pnl = [round(rng.gauss(2.0, 6.0), 1) for _ in months]
    wrong = rng.randrange(3)
    kind = rng.choice(["direction", "size", "period"])
    total = _recompute(ctx, pnl, "total")
    h2_mean = _recompute(ctx, pnl[6:], "mean")
    best = max(range(12), key=lambda k: pnl[k])
    worst = min(range(12), key=lambda k: pnl[k])
    require(pnl.count(pnl[best]) == 1 and pnl.count(pnl[worst]) == 1, "tied best or worst month")
    true_claims = [
        f"The year made {total:.1f} in total.",
        f"The second half averaged {h2_mean:.2f} a month.",
        f"The best month was {months[best]}, with {pnl[best]:.1f}.",
    ]
    claims = list(true_claims)
    if wrong == 0:
        if kind == "direction":
            require(abs(total) > 1, "total too small to flip")
            claims[0] = (
                f"The year lost {abs(total):.1f} in total."
                if total > 0
                else f"The year made {abs(total):.1f} in total."
            )
        elif kind == "size":
            claims[0] = f"The year made {2 * total + 5:.1f} in total."
        else:
            claims[0] = f"The year made {_recompute(ctx, pnl[:6], 'total'):.1f} in total."
    elif wrong == 1:
        if kind == "direction":
            require(abs(h2_mean) > 0.3, "mean too small to flip")
            claims[1] = f"The second half averaged {-h2_mean:.2f} a month."
        elif kind == "size":
            claims[1] = f"The second half averaged {3 * h2_mean + 1:.2f} a month."
        else:
            claims[1] = f"The second half averaged {_recompute(ctx, pnl[:6], 'mean'):.2f} a month."
    else:
        other = (best + 6) % 12
        claims[2] = (
            f"The best month was {months[worst]}, with {pnl[worst]:.1f}."
            if kind == "direction"
            else f"The best month was {months[best]}, with {pnl[best] * 2 + 3:.1f}."
            if kind == "size"
            else f"The best month was {months[other]}, with {pnl[best]:.1f}."
        )
    require(claims[wrong] != true_claims[wrong], "the misreading does not change the claim")
    labels = ["A", "B", "C"]
    answers = [
        choice("misread_claim", labels[wrong], labels, describe="the claim the table contradicts")
    ]
    if wrong == 0:
        answers.append(
            number(
                "actual_total", total, rel_tol=0.01, abs_tol=0.05, describe="the year's total P/L"
            )
        )
    elif wrong == 1:
        answers.append(
            number(
                "actual_second_half_mean",
                h2_mean,
                rel_tol=0.01,
                abs_tol=0.01,
                describe="the second half's mean monthly P/L",
            )
        )
    else:
        answers.append(
            choice(
                "actual_best_month", months[best], months, describe="the month with the highest P/L"
            )
        )
    return ItemDraft(
        prompt=(
            "A strategy's monthly P/L (in thousands) is listed, with three claims from its "
            "review:\n"
            + "\n".join(f"{lab}. {c}" for lab, c in zip(labels, claims, strict=True))
            + "\nWhich claim does the table contradict, and what does the table actually show?"
        ),
        data={"monthly_pnl": dict(zip(months, pnl, strict=True))},
        answers=answers,
    )


@generator("CR-EX-04")
def falsifiable(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    syms = tickers(rng, rng.randint(4, 6))
    months = ["March", "June", "September", "December"]
    theses, ok, missing = {}, [], {}
    for k, s in enumerate(syms):
        has_level, has_date = rng.random() < 0.5, rng.random() < 0.5
        lvl = round(rng.uniform(20, 300))
        body = rng.choice(
            [
                f"{s} re-rates higher as margins recover",
                f"{s} outperforms its peers on the product cycle",
                f"{s} is undervalued and the market will notice",
            ]
        )
        parts = [body]
        if has_level:
            parts.append(f"wrong if it closes below {lvl}")
        if has_date:
            parts.append(f"judged at the end of {rng.choice(months)}")
        label = f"C{k + 1}"
        theses[label] = "; ".join(parts) + "."
        if has_level and has_date:
            ok.append(label)
        else:
            missing[label] = (
                "both" if not (has_level or has_date) else "date" if has_level else "level"
            )
    require(bool(missing) and len(ok) < len(syms), "no vague thesis")
    target = rng.choice(sorted(missing))
    labels = list(theses)
    return ItemDraft(
        prompt=(
            "Trade calls are listed. A call is falsifiable as written only if it names both an "
            "invalidation level and a date by which it is judged. Pick the falsifiable ones, and "
            f"say what {target} is missing."
        ),
        data={"calls": theses},
        answers=[
            pick(
                "falsifiable",
                ok,
                labels,
                describe="labels of the calls that are falsifiable as written",
            ),
            choice(
                "missing_in_target",
                missing[target],
                ["level", "date", "both"],
                describe=f"what {target} lacks",
            ),
        ],
    )
