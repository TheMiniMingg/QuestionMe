"""Exam generators for the game theory and behavioral finance pack (domain 11)."""

from __future__ import annotations

import random

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require

_TK = (
    "Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value "
    "v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), "
    "and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and "
    "0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x "
    "gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - "
    "w(P(outcome < x)))."
)


def _cpt_part(ctx: GenContext, outcomes: list[dict[str, float]], sign: int) -> float:
    """The prospect value of only the gains (sign 1) or only the losses (sign -1).

    The other outcomes are replaced by a zero outcome, which adds nothing to the value and
    leaves every cumulative weight on the kept side as it is.
    """
    kept = [o for o in outcomes if o["value"] * sign > 0]
    rest = 1 - sum(o["probability"] for o in kept)
    part = ctx.calc(
        "behavior.prospect_value", {"outcomes": [*kept, {"value": 0, "probability": rest}]}
    )
    return float(part["prospect_value"])


@generator("GB-EX-01")
def prospect(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    scale = rng.choice([100, 500, 1000, 5000])
    win = round(scale * rng.uniform(0.5, 3.0))
    loss = -round(scale * rng.uniform(0.3, 1.5))
    p_win = round(rng.uniform(0.2, 0.7), 2)
    outcomes = [{"value": win, "probability": p_win}]
    if rng.random() < 0.5:
        small = round(scale * rng.uniform(0.05, 0.3)) * rng.choice([1, -1])
        p_small = round(rng.uniform(0.05, 1 - p_win - 0.05), 2)
        outcomes.append({"value": small, "probability": p_small})
        outcomes.append({"value": loss, "probability": round(1 - p_win - p_small, 2)})
    else:
        outcomes.append({"value": loss, "probability": round(1 - p_win, 2)})
    require(all(o["probability"] > 0 for o in outcomes), "valid probabilities")
    require(len({o["value"] for o in outcomes}) == len(outcomes), "distinct outcomes")
    out = ctx.calc("behavior.prospect_value", {"outcomes": outcomes})
    ev = out["expected_value"]
    pv = out["prospect_value"]
    require(ev > 0.02 * scale, "a positive expected value")
    # The value is the net of a gain part and a loss part. Size the tolerance to those parts
    # (a few significant figures on each is enough) and keep the net well clear of zero.
    terms = _cpt_part(ctx, outcomes, 1) - _cpt_part(ctx, outcomes, -1)
    require(abs(pv) >= 0.10 * terms, "a clear prospect-theory answer")
    return ItemDraft(
        prompt=(
            "A trade has the outcomes below (dollar profit or loss and probability). "
            f"{_TK} What is the expected value, what is the prospect-theory value, and would a "
            "trader who decides by prospect theory take the trade (value above 0)?"
        ),
        data={"outcomes": outcomes},
        answers=[
            number("expected_value", ev, rel_tol=0.01, abs_tol=0.5, describe="dollars"),
            number(
                "prospect_value",
                pv,
                rel_tol=0.03,
                abs_tol=round(0.01 * terms, 2),
                abs_tol_note="1% of the weighted gain part plus the size of the weighted loss part",
                describe="cumulative prospect theory value",
            ),
            flag("takes_trade", pv > 0, describe="true if the prospect value is above 0"),
        ],
    )


@generator("GB-EX-02")
def disposition(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    bias = rng.uniform(-0.05, 0.25)
    base = rng.uniform(0.08, 0.3)
    gains = rng.randint(80, 600)
    losses = rng.randint(80, 600)
    rg = sum(rng.random() < min(0.95, base + bias) for _ in range(gains))
    rl = sum(rng.random() < base for _ in range(losses))
    counts = {
        "realized_gains": rg,
        "paper_gains": gains - rg,
        "realized_losses": rl,
        "paper_losses": losses - rl,
    }
    out = ctx.calc("behavior.disposition_effect", counts)
    z = defined(out["disposition_z"], "a defined z")
    require(out["realizations_counted"] >= 30, "enough sales")
    require(abs(z - 1.96) > 0.3, "not on the boundary")
    return ItemDraft(
        prompt=(
            "On every day a trader sold something, each holding in the account was counted as "
            "a realized gain or loss (sold that day) or a paper gain or loss (still held). "
            "Using Odean's measure, what are the proportion of gains realized (PGR) and of "
            "losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard "
            "error), and is there a significant disposition effect (z above 1.96)?"
        ),
        data=counts,
        answers=[
            number("pgr", out["pgr"], rel_tol=0.01, describe="realized gains / all gains"),
            number("plr", out["plr"], rel_tol=0.01, describe="realized losses / all losses"),
            number("z", z, rel_tol=0.03, abs_tol=0.05, describe="z-statistic of PGR - PLR"),
            flag("disposition_effect", z > 1.96, describe="true if z is above 1.96"),
        ],
    )


_GAMES = (
    ("Two funds hold the same crowded position", ("hold", "exit"), ("hold", "exit")),
    ("Two market makers quote the same stock", ("tight", "wide"), ("tight", "wide")),
    (
        "Two traders could front-run a known large seller",
        ("sell first", "wait"),
        ("sell first", "wait"),
    ),
    (
        "A buyer and a seller each choose how hard to push in an auction",
        ("aggressive", "patient"),
        ("aggressive", "patient"),
    ),
)


def _distinct_pair(rng: random.Random, lo: int, hi: int) -> tuple[int, int]:
    a, b = rng.sample(range(lo, hi + 1), 2)
    return a, b


def _strict_pure_count(a: list[list[int]], b: list[list[int]]) -> int:
    """Cells where neither player gains by switching (used only to steer the draw)."""
    return sum(a[i][j] > a[1 - i][j] and b[i][j] > b[i][1 - j] for i in range(2) for j in range(2))


@generator("GB-EX-03")
def two_trader_game(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    story, rows, cols = rng.choice(_GAMES)
    # Random games have one pure equilibrium three times in four. Aim for a mix: half with
    # one, a quarter with none (only the mixed equilibrium) and a quarter with two.
    target = rng.choice([1, 1, 0, 2])
    for _ in range(60):
        # Row payoffs differ down each column; column payoffs differ across each row (no ties).
        a = [[0, 0], [0, 0]]
        b = [[0, 0], [0, 0]]
        for j in range(2):
            a[0][j], a[1][j] = _distinct_pair(rng, -5, 10)
        for i in range(2):
            b[i][0], b[i][1] = _distinct_pair(rng, -5, 10)
        if _strict_pure_count(a, b) == target:
            break
    row_labels = [f"A {rows[0]}", f"A {rows[1]}"]
    col_labels = [f"B {cols[0]}", f"B {cols[1]}"]
    out = ctx.calc(
        "game.bimatrix_2x2",
        {"row_payoffs": a, "col_payoffs": b, "row_labels": row_labels, "col_labels": col_labels},
    )
    count = out["pure_equilibrium_count"]
    require(count == target, "the game has the planned number of pure equilibria")
    cells = [f"{r} / {c}" for r in row_labels for c in col_labels]
    data = {
        "players": ["A (rows)", "B (columns)"],
        "rows": row_labels,
        "columns": col_labels,
        "payoffs_A": a,
        "payoffs_B": b,
    }
    if count == 1:
        eq = out["pure_equilibria"][0]
        return ItemDraft(
            prompt=(
                f"{story}. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] "
                "are the payoffs when A plays row i and B plays column j. How many pure-strategy "
                "Nash equilibria are there, and which cell is the equilibrium?"
            ),
            data=data,
            answers=[
                number(
                    "pure_equilibria", out["pure_equilibrium_count"], abs_tol=0.4, describe="count"
                ),
                choice(
                    "equilibrium",
                    f"{eq['row']} / {eq['col']}",
                    cells,
                    describe="the equilibrium cell as 'row / column'",
                ),
            ],
        )
    p = defined(out["mixed_row_first_prob"], "a mixed equilibrium")
    q = defined(out["mixed_col_first_prob"], "a mixed equilibrium")
    return ItemDraft(
        prompt=(
            f"{story}. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are "
            "the payoffs when A plays row i and B plays column j. How many pure-strategy Nash "
            "equilibria are there, and in the fully mixed equilibrium, with what probability "
            f"does A play '{row_labels[0]}' and B play '{col_labels[0]}'?"
        ),
        data=data,
        answers=[
            number("pure_equilibria", out["pure_equilibrium_count"], abs_tol=0.4, describe="count"),
            number("a_first_prob", p, rel_tol=0.01, abs_tol=0.002, describe="decimal"),
            number("b_first_prob", q, rel_tol=0.01, abs_tol=0.002, describe="decimal"),
        ],
    )


def _clear_of_band_edges(level: float, entry: float, tol: float, step: float) -> bool:
    """True if the level's distance to its nearest round number and to its entry each sit
    at least a tenth of the band away from the band's edge, so no level is 'at' or not 'at'
    an anchor by a cent."""
    nearest = round(level / step) * step
    to_round = abs(abs(level - nearest) - tol * level) / (tol * level)
    to_entry = abs(abs(level - entry) - tol * entry) / (tol * entry)
    return min(to_round, to_entry) > 0.1


@generator("GB-EX-04")
def anchors(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # Steps of 10 and 25 keep the chance share well below one half. With a step of 1, every
    # level of 100 or more is within 0.5% of a whole number, so the chance share is 1 and the
    # flag below is false by design.
    step = rng.choice([10.0, 25.0])
    tol = 0.005
    at_entry = rng.uniform(0.0, 0.5)
    at_round = rng.uniform(0.0, 0.5)
    levels = []
    # 15 to 25 levels: each needs two band checks, so 40 made the item over 150 steps by hand.
    for _ in range(rng.randint(15, 25)):
        for _ in range(50):
            entry = round(rng.uniform(20, 300), 2)
            u = rng.random()
            if u < at_entry:
                level = round(entry * (1 + rng.uniform(-0.002, 0.002)), 2)
            elif u < at_entry + (1 - at_entry) * at_round:
                level = round(round(entry * rng.uniform(0.85, 1.2) / step) * step, 2)
            else:
                level = round(
                    entry * rng.choice([rng.uniform(0.8, 0.97), rng.uniform(1.03, 1.3)]), 2
                )
            level = max(level, 0.01)
            if _clear_of_band_edges(level, entry, tol, step):
                break
        require(_clear_of_band_edges(level, entry, tol, step), "a level on a band edge")
        levels.append({"level": level, "entry_price": entry})
    out = ctx.calc("behavior.anchor_scan", {"levels": levels, "tolerance": tol, "round_step": step})
    share_round = out["share_at_round_numbers"]
    chance = out["expected_share_by_chance"]
    require(abs(share_round - 2 * chance) > 0.04, "not on the boundary")
    return ItemDraft(
        prompt=(
            "Below are a trader's stop and target levels with each position's entry price. A "
            f"level is 'at' an anchor when it is within {tol:.1%} of it (relative to the level "
            f"for round numbers, to the entry for entries); round numbers are multiples of "
            f"{step:g}. Chance of landing at a round number is min(1, 2 x {tol} x level / "
            f"{step:g}), averaged over levels. What share of levels sit at the entry price, "
            "what share at round numbers, and is the round-number share more than twice chance?"
        ),
        data={"levels": levels, "tolerance": tol, "round_step": step},
        answers=[
            number(
                "share_at_entry",
                out["share_at_entry"],
                abs_tol=0.001,
                describe="decimal",
            ),
            number("share_at_round_numbers", share_round, abs_tol=0.001, describe="decimal"),
            flag(
                "round_above_twice_chance",
                share_round > 2 * chance,
                describe="true if above twice the chance share",
            ),
        ],
    )


@generator("GB-EX-05")
def risk_after(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    equity = rng.randint(20, 200) * 1000
    base = equity * rng.uniform(0.005, 0.02)
    dd_mult = rng.choice([1.0, rng.uniform(1.3, 2.2)])
    win_mult = rng.choice([1.0, rng.uniform(1.3, 2.0)])
    trades = []
    eq = peak = float(equity)
    prev = None
    # 20 to 24 trades: each needs an equity update, a drawdown check and two running sums
    # (about five steps a trade), which keeps the item well under 150 steps by hand.
    for _ in range(rng.randint(20, 24)):
        risk = base * rng.uniform(0.8, 1.2)
        if eq < peak:
            risk *= dd_mult
        if prev is not None and prev > 0:
            risk *= win_mult
        risk = round(risk, 2)
        pnl = round(risk * rng.choice([rng.uniform(0.5, 2.0), -rng.uniform(0.6, 1.0)]), 2)
        if pnl == 0:
            pnl = 0.01
        trades.append({"risk": risk, "pnl": pnl})
        eq += pnl
        peak = max(peak, eq)
        prev = pnl
    out = ctx.calc("behavior.risk_after_outcomes", {"trades": trades, "equity_start": equity})
    dd = defined(out["risk_ratio_in_drawdown"], "trades in and out of drawdown")
    wins = defined(out["risk_ratio_after_gains"], "wins and losses")
    require(out["trades_in_drawdown"] >= 10, "enough drawdown trades")
    require(abs(dd - 1.2) > 0.05 and abs(wins - 1.25) > 0.05, "not on the boundary")
    return ItemDraft(
        prompt=(
            f"An account starts at ${equity:,}. Each row is a trade in order: dollars at risk "
            "and the result. A trade is 'in drawdown' if equity before it is below the highest "
            "equity reached so far (including the start), and 'after a win' if the previous "
            "trade's result was positive. What is mean risk in drawdown divided by mean risk "
            "otherwise, what is mean risk after a win divided by mean risk after a loss, and "
            "does risk rise by more than 20% in drawdowns?"
        ),
        data={"equity_start": equity, "trades": trades},
        answers=[
            number("risk_ratio_in_drawdown", dd, rel_tol=0.01, describe="ratio"),
            number("risk_ratio_after_wins", wins, rel_tol=0.01, describe="ratio"),
            flag("raises_risk_in_drawdown", dd > 1.2, describe="true if the first ratio > 1.2"),
        ],
    )
