"""Exam generators for the core reasoning pack (CR-EX-01 to CR-EX-04)."""

from __future__ import annotations

from questionme.exams import GenContext, ItemDraft, choice, generator, number, pick
from questionme.exams.framework import Computed
from questionme.exams.generators._common import require, tickers

# Each topic: a conclusion, one condition it cannot do without, two pairs of conditions where
# either one is enough, and statements that sound relevant but carry no weight. The linchpin
# also has a fallback, written in the same "X, or failing that Y" shape as the pairs, but a
# listed premise rules the fallback out: finding the linchpin means noticing that, not
# spotting the one requirement written without an "or". The reasoning also restates some
# pair conditions in other words, so "the fallback that is not a listed premise" is not a
# shortcut either: the model has to read what each premise means.
_TOPICS = [
    {
        "conclusion": "{t} keeps outperforming its sector this quarter",
        "must": "{t} keeps its largest customer contract",
        "fallback": "a new customer of similar size signs on this quarter",
        "blocked": "no customer of similar size is in talks with {t}",
        "pairs": [
            ("unit sales grow faster than the sector", "average selling prices rise"),
            ("gross margin holds above last year", "operating costs fall as planned"),
        ],
        "noise": ["{t} moved its headquarters last year", "the CEO gave a well-received interview"],
        "aliases": {
            "average selling prices rise": "the price per unit sold goes up",
            "operating costs fall as planned": "the planned cost cuts land",
            "unit sales grow faster than the sector": "{t} sells more units than its sector adds",
        },
    },
    {
        "conclusion": "a short-put programme on {t} stays profitable this year",
        "must": "{t} has no single-day fall larger than the put cushion",
        "fallback": "a stop-loss order closes the puts before a large fall runs its course",
        "blocked": "the programme runs without stop-loss orders",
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
        "aliases": {
            "implied vol stays above realised vol": (
                "options keep pricing in more movement than the stock delivers"
            ),
            "the account keeps spare collateral": "there is collateral to spare in the account",
        },
    },
    {
        "conclusion": "the {t} pairs trade converges within three months",
        "must": "the two legs stay cointegrated",
        "fallback": "a takeover bid pulls the two prices together",
        "blocked": "a founder holds voting control of each company, so neither can be taken over",
        "pairs": [
            ("the spread's half-life stays under a month", "a catalyst forces the gap shut"),
            (
                "borrow on the short leg stays available",
                "the short leg can be replaced by a liquid proxy",
            ),
        ],
        "noise": ["the pair was suggested on a forum", "both legs report in the same week"],
        "aliases": {
            "a catalyst forces the gap shut": "some event forces the gap to close",
            "borrow on the short leg stays available": "the short leg can still be borrowed",
        },
    },
    {
        "conclusion": "a momentum strategy on {t} beats buy-and-hold after costs",
        "must": "trading costs stay below the strategy's gross edge",
        "fallback": "the broker rebates enough of the costs to close the gap",
        "blocked": "the broker offers no cost rebates on this account",
        "pairs": [
            (
                "trends last longer than the lookback",
                "the signal reacts within a day of a trend change",
            ),
            ("turnover stays near its backtest level", "fills come at or inside the quoted spread"),
        ],
        "noise": ["momentum was popular last decade", "the backtest chart looks smooth"],
        "aliases": {
            "trends last longer than the lookback": "trends outlast the lookback window",
            "fills come at or inside the quoted spread": (
                "orders fill no worse than the quoted bid or ask"
            ),
        },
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
    premises += [("blocked", topic["blocked"]), ("noise", rng.choice(topic["noise"]))]
    rng.shuffle(premises)
    labels = [f"P{k + 1}" for k in range(len(premises))]
    by_role = {role: lab for (role, _), lab in zip(premises, labels, strict=True)}
    lines = [
        f"{lab}: {text.format(t=sym)}." for (_, text), lab in zip(premises, labels, strict=True)
    ]
    # the reasoning is given in words, not labels, and every requirement has the same
    # "X, or failing that Y" shape: the model has to see that one fallback is ruled out by a
    # listed premise and map that requirement back to its premise
    texts = dict(premises)
    aliases = topic["aliases"]
    # at least one pair condition is restated in other words; the rest are restated sometimes
    always = rng.choice(sorted(aliases))

    def said(text: str) -> str:
        if text in aliases and (text == always or rng.random() < 0.3):
            return aliases[text]
        return text

    def either(first: str, second: str) -> str:
        a, b = (first, second) if rng.random() < 0.5 else (second, first)
        return f"{a.format(t=sym)}, {rng.choice(['or failing that', 'or else'])} {b.format(t=sym)}"

    needs = [
        either(texts["must"], topic["fallback"]),
        either(said(texts["a1"]), said(texts["a2"])),
        either(said(texts["b1"]), said(texts["b2"])),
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
            {"loss_pct": round(loss * rng.uniform(0.2, 0.6), 2), "days_held": max(2, days // 3)},
            False,
        ),
        ("deep_past_both", {"loss_pct": loss * 5, "days_held": days * 4}, False),
        (
            "another_inside",
            {"loss_pct": round(loss * rng.uniform(0.2, 0.6), 2), "days_held": max(2, days // 4)},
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
    # Year-month labels: the data is shown with its keys sorted, and month names would come
    # out alphabetically (Apr, Aug, Dec, ...), not in calendar order.
    months = [f"2025-{k:02d}" for k in range(1, 13)]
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
            planted = -total
        elif kind == "size":
            planted = round(2 * total + 5, 1)
            claims[0] = f"The year made {planted:.1f} in total."
        else:
            planted = round(_recompute(ctx, pnl[:6], "total"), 1)
            claims[0] = f"The year made {planted:.1f} in total."
        # The misreading must be plainly wrong, not a rounding of the true total.
        require(
            abs(planted - total) >= max(0.05 * abs(total), 1.0), "misread total too near the truth"
        )
    elif wrong == 1:
        if kind == "direction":
            require(abs(h2_mean) > 0.3, "mean too small to flip")
            planted = -h2_mean
        elif kind == "size":
            planted = round(3 * h2_mean + 1, 2)
        else:
            planted = round(_recompute(ctx, pnl[:6], "mean"), 2)
        claims[1] = f"The second half averaged {planted:.2f} a month."
        require(
            abs(planted - h2_mean) >= max(0.05 * abs(h2_mean), 0.2),
            "misread mean too near the truth",
        )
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
            "A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims "
            "from its review:\n"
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
        # each part is real, a vague stand-in that uses the same words but names no level or
        # date, or absent; only a real level and a real date make the call falsifiable
        level_kind = rng.choices(["real", "vague", "none"], weights=[0.45, 0.2, 0.35])[0]
        date_kind = rng.choices(["real", "vague", "none"], weights=[0.45, 0.2, 0.35])[0]
        has_level, has_date = level_kind == "real", date_kind == "real"
        lvl = round(rng.uniform(20, 300))
        body = rng.choice(
            [
                f"{s} re-rates higher as margins recover",
                f"{s} outperforms its peers on the product cycle",
                f"{s} is undervalued and the market will notice",
            ]
        )
        parts = [body]
        if level_kind == "real":
            parts.append(f"wrong if it closes below {lvl}")
        elif level_kind == "vague":
            parts.append(
                rng.choice(["wrong if it falls a long way", "wrong if the story clearly breaks"])
            )
        if date_kind == "real":
            parts.append(f"judged at the end of {rng.choice(months)}")
        elif date_kind == "vague":
            parts.append(rng.choice(["judged over the coming quarters", "judged in due course"]))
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
