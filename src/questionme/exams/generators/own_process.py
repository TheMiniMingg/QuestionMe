"""Exam generators for the your-own-process pack (domain 6)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require


@generator("OP-EX-01")
def score_overrides(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(20, 30)
    p_after_loss = rng.uniform(0.3, 0.65)
    p_after_win = rng.uniform(0.05, 0.2)
    skill = rng.uniform(-40, 25)
    decisions = []
    prev_loss = None
    for _ in range(n):
        rule_pnl = round(rng.gauss(10, 80), 2)
        p = p_after_loss if prev_loss else p_after_win
        overridden = prev_loss is not None and rng.random() < p
        pnl = round(rule_pnl + rng.gauss(skill, 60), 2) if overridden else rule_pnl
        row: dict[str, object] = {"pnl": pnl, "overridden": overridden, "after_loss": prev_loss}
        if overridden:
            row["rule_pnl"] = rule_pnl
        decisions.append(row)
        prev_loss = pnl < 0
    out = ctx.calc("process.override_analysis", {"decisions": decisions})
    require(out["overrides_total"] >= 5, "enough overrides")
    ratio = defined(out["override_rate_ratio"], "both rates defined")
    mean = defined(out["mean_value_added"], "overrides with a counterfactual")
    require(abs(mean) > 2, "a clear sign")
    return ItemDraft(
        prompt=(
            "A trader follows a rule but sometimes overrides it. Each row is one decision in "
            "order: the result taken, whether the rule was overridden, what the rule would "
            "have made on overridden trades, and whether the previous trade lost (null for "
            "the first). How much more often does the trader override after a loss than after "
            "a win, how much did each override add or cost on average against the rule, and "
            "did overriding help?"
        ),
        data={"decisions": decisions},
        answers=[
            number(
                "override_rate_ratio",
                ratio,
                rel_tol=0.02,
                describe="override rate after losses divided by override rate after wins",
            ),
            number(
                "mean_value_added",
                mean,
                rel_tol=0.02,
                abs_tol=0.5,
                describe="mean of (result taken - rule's result) per override, in dollars",
            ),
            flag(
                "overrides_helped", mean > 0, describe="true if overrides beat the rule on average"
            ),
        ],
    )


@generator("OP-EX-02")
def outcome_bias(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    by_outcome = rng.random() < 0.5
    decisions = []
    for _ in range(rng.randint(16, 30)):
        ev = round(rng.gauss(5, 20), 1)
        outcome = round(ev + rng.gauss(0, 60), 1)
        follow_outcome = rng.random() < (0.85 if by_outcome else 0.15)
        basis = outcome if follow_outcome else ev
        decisions.append(
            {"expected_value": ev, "outcome": outcome, "grade": "good" if basis > 0 else "bad"}
        )
    out = ctx.calc("process.decision_quality", {"decisions": decisions})
    share = defined(out["reviews_following_outcome_share"], "some disagreeing cases")
    require(abs(share - 0.5) > 0.15, "a clear pattern")
    return ItemDraft(
        prompt=(
            "Each call below has the expected value written down before the trade, the "
            "result, and the grade a later review gave it. Look only at calls where the "
            "expected value and the result have opposite signs. What share of those were "
            "graded in line with the result, and do the reviews mainly grade the outcome or "
            "the decision?"
        ),
        data={"calls": decisions},
        answers=[
            number(
                "share_graded_by_outcome",
                share,
                rel_tol=0.01,
                abs_tol=0.005,
                describe="share of disagreeing calls whose grade matches the result, decimal",
            ),
            choice(
                "reviews_grade",
                "outcome" if share > 0.5 else "decision",
                ["outcome", "decision"],
                describe="what the reviews mainly follow",
            ),
        ],
    )


@generator("OP-EX-03")
def short_record(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    trades = rng.randint(15, 150)
    true_rate = rng.uniform(0.4, 0.75)
    wins = sum(rng.random() < true_rate for _ in range(trades))
    require(0 < wins < trades, "not degenerate")
    breakeven = round(rng.uniform(0.35, 0.6), 2)
    out = ctx.calc("stats.wilson_interval", {"successes": wins, "trials": trades})
    require(abs(out["lower"] - breakeven) > 0.01, "not on the boundary")
    return ItemDraft(
        prompt=(
            f"After {trades} trades a trader has won {wins} and wants to double size. The "
            f"strategy breaks even at a {breakeven:.0%} win rate. Using a 95% Wilson score "
            "interval on the win rate (z = 1.96, no continuity correction), what are its "
            "bounds, and does the record show a win rate above break-even?"
        ),
        data={"wins": wins, "trades": trades, "breakeven_win_rate": breakeven},
        answers=[
            # Tight enough that the Wald interval (p +/- 1.96 se) fails: Wilson from z = 1.96
            # passes both bounds on every draw, Wald on about 2%.
            number("lower", out["lower"], rel_tol=0.003, describe="lower bound, decimal"),
            number("upper", out["upper"], rel_tol=0.003, describe="upper bound, decimal"),
            flag(
                "edge_shown",
                out["lower"] > breakeven,
                describe="true if the lower bound is above break-even",
            ),
        ],
    )


@generator("OP-EX-04")
def calibration(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(20, 30)
    overconfidence = rng.uniform(0.0, 0.3)
    probs: list[float] = []
    outcomes: list[int] = []
    for _ in range(n):
        p = round(rng.uniform(0.55, 0.95), 2)
        true_p = max(0.05, p - overconfidence)
        probs.append(p)
        outcomes.append(int(rng.random() < true_p))
    require(0 < sum(outcomes) < n, "both outcomes present")
    out = ctx.calc("stats.brier_score", {"probabilities": probs, "outcomes": outcomes})
    skill = defined(out["brier_skill_score"], "a defined skill score")
    require(abs(skill) > 0.02, "a clear answer")
    return ItemDraft(
        prompt=(
            "A trader attaches a probability to every call. Below are the stated "
            "probabilities and whether each call came true (1) or not (0). What is the Brier "
            "score, and do these probabilities beat simply forecasting the overall hit rate "
            "every time?"
        ),
        data={"stated_probabilities": probs, "outcomes": outcomes},
        answers=[
            number("brier_score", out["brier_score"], rel_tol=0.01, describe="mean squared error"),
            flag("beats_base_rate", skill > 0, describe="true if the Brier skill score is above 0"),
        ],
    )


@generator("OP-EX-05")
def trading_more(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    k = rng.randint(4, 8) * 2
    ramp = rng.uniform(1.0, 3.0)
    periods = []
    for i in range(k):
        trades = int(rng.randint(15, 30) * (1 + (ramp - 1) * i / (k - 1)))
        per_trade_cost = rng.uniform(5, 15)
        gross = round(trades * rng.uniform(5, 40) + rng.gauss(0, 200), 2)
        periods.append(
            {"gross_pnl": gross, "costs": round(trades * per_trade_cost, 2), "trades": trades}
        )
    out = ctx.calc("process.cost_drag", {"periods": periods})
    share = defined(out["cost_share_of_gross"], "gross profit positive")
    first, second = out["net_pnl_first_half"], out["net_pnl_second_half"]
    require(
        abs(second - first) >= 0.02 * max(abs(first), abs(second)),
        "the two halves' net profit differ clearly",
    )
    fell = second < first
    return ItemDraft(
        prompt=(
            "Each row is one month: gross trading profit, costs paid (commissions, fees and "
            "spread) and the number of trades. Over the whole record, what share of gross "
            "profit did costs take, and was net profit (gross minus costs) lower in the "
            "second half of the months than in the first half?"
        ),
        data={"months": periods},
        answers=[
            number("cost_share_of_gross", share, rel_tol=0.01, describe="costs / gross, decimal"),
            flag("net_fell", fell, describe="true if second-half net profit is lower"),
        ],
    )
