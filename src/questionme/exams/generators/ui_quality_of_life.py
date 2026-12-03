"""Exam generators for the UI design and quality of life pack (domain 26)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require


def _hex(rgb: tuple[int, ...]) -> str:
    return "#" + "".join(f"{c:02x}" for c in rgb)


@generator("UI-EX-01")
def contrast(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    dark_bg = rng.random() < 0.5
    bg = tuple(rng.randint(0, 40) if dark_bg else rng.randint(225, 255) for _ in range(3))
    base = rng.randint(70, 170)
    fg = tuple(min(max(base + rng.randint(-25, 25), 0), 255) for _ in range(3))
    inputs = {"foreground": _hex(fg), "background": _hex(bg)}
    out = ctx.calc("display.contrast_ratio", inputs)
    r = out["ratio"]
    require(abs(r - 4.5) > 0.1 and abs(r - 3) > 0.1, "clear of the thresholds")
    return ItemDraft(
        prompt=(
            f"A screen shows body text in {inputs['foreground']} on {inputs['background']}. The "
            "designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, "
            "what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for "
            "large text (3:1)?"
        ),
        data=inputs,
        answers=[
            number("contrast_ratio", r, rel_tol=0.01, describe="ratio, e.g. 4.5 for 4.5:1"),
            flag("passes_aa_text", bool(out["passes_aa_text"]), describe="true if at least 4.5"),
            flag(
                "passes_aa_large_text",
                bool(out["passes_aa_large_text"]),
                describe="true if at least 3",
            ),
        ],
    )


@generator("UI-EX-02")
def baseline(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    vals = [round(rng.uniform(50, 500), 1) for _ in range(rng.randint(3, 6))]
    base = round(min(vals) * rng.uniform(0.5, 0.97), 0)
    out = ctx.calc("display.axis_exaggeration", {"values": vals, "axis_min": base})
    actual = defined(out["actual_ratio"], "positive values")
    require(actual > 1.03, "bars differ")
    return ItemDraft(
        prompt=(
            f"A bar chart shows the values below with its axis starting at {base:g}, so each bar "
            "is drawn from there. What is the ratio of the longest drawn bar to the shortest, "
            "and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest "
            "and smallest values)?"
        ),
        data={"values": vals, "axis_min": base},
        answers=[
            number(
                "shown_ratio",
                defined(out["shown_ratio"], "bars above the baseline"),
                rel_tol=0.005,
                describe="ratio",
            ),
            number(
                "lie_factor",
                defined(out["lie_factor"], "a real difference"),
                rel_tol=0.01,
                describe="ratio",
            ),
        ],
    )


_OPS = ["K", "P", "B", "H", "M"]


@generator("UI-EX-03")
def keystrokes(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = rng.sample(["menu", "shortcut", "toolbar", "search", "context menu", "form"], 3)
    flows = [
        {"name": n, "operators": " ".join(rng.choice(_OPS) for _ in range(rng.randint(3, 14)))}
        for n in names
    ]
    ks = rng.choice([0.12, 0.2, 0.28])
    inputs = {"flows": flows, "keystroke_seconds": ks}
    out = ctx.calc("display.steps_to_act", inputs)
    secs = sorted(r["seconds"] for r in out["rows"])
    require(secs[1] - secs[0] > 0.1, "a clear fastest flow")
    return ItemDraft(
        prompt=(
            "Below are three ways to act on an alert, written as keystroke-level operators: "
            f"K (keystroke, {ks} s), P (point with the mouse, 1.1 s), B (press or release a "
            "button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally "
            "prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against "
            "the slowest?"
        ),
        data=inputs,
        answers=[
            choice("fastest", str(out["fastest"]), names, describe="flow name"),
            number(
                "saving_seconds",
                out["saving_vs_slowest"],
                rel_tol=0.01,
                abs_tol=0.02,
                describe="seconds",
            ),
        ],
    )


@generator("UI-EX-04")
def points_or_percent(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    metric = rng.choice(["win rate", "default rate", "yield", "margin", "hit rate"])
    before = round(rng.uniform(0.01, 0.2), 4)
    after = round(before + rng.choice([-1, 1]) * rng.uniform(0.002, 0.04), 4)
    require(after > 0.001, "a positive rate")
    out = ctx.calc("display.change_framing", {"before": before, "after": after})
    pts = after - before
    return ItemDraft(
        prompt=(
            f"The {metric} moved from {before:.2%} to {after:.2%}. A headline says it "
            f"{'rose' if pts > 0 else 'fell'} {abs(pts) * 100:.2f}%. What is the change in "
            "percentage points (as a decimal, 0.01 for one point), in basis points, and as a "
            "relative change (after / before - 1)?"
        ),
        data={"metric": metric, "before": before, "after": after},
        answers=[
            number(
                "point_change",
                out["point_change"],
                rel_tol=0.005,
                abs_tol=0.00005,
                describe="decimal",
            ),
            number("basis_points", out["basis_points"], rel_tol=0.005, abs_tol=0.5, describe="bp"),
            number(
                "relative_change",
                defined(out["relative_change"], "a starting rate"),
                rel_tol=0.005,
                describe="decimal",
            ),
        ],
    )


_STEMS = [
    "Momentum long-short",
    "Carry trade basket",
    "Earnings drift",
    "Volatility selling",
    "Pairs reversion",
]
_ENDINGS = [" US", " EU", " Asia", " 2025", " 2026", " v2", " (paper)"]


@generator("UI-EX-05")
def truncation(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    labels: list[str] = []
    for stem in rng.sample(_STEMS, rng.randint(2, 3)):
        for end in rng.sample(_ENDINGS, rng.randint(1, 3)):
            labels.append(stem + end)
    width = rng.randint(8, 22)
    out = ctx.calc("display.label_truncation", {"labels": labels, "max_chars": width})
    return ItemDraft(
        prompt=(
            f"A table column fits {width} characters. Longer strategy names are cut to "
            f"{width - 1} characters plus an ellipsis. How many of the names below become "
            "indistinguishable from another name once cut, and what is the narrowest column "
            "width (in characters) at which no two names read the same?"
        ),
        data={"labels": labels, "max_chars": width},
        answers=[
            number(
                "labels_in_collisions",
                out["labels_in_collisions"],
                abs_tol=0.4,
                describe="count of names",
            ),
            number(
                "min_chars_unique",
                out["min_chars_unique"],
                abs_tol=0.4,
                describe="characters",
            ),
        ],
    )
