"""Exam generators for the software engineering and security pack (domain 22).

Each item plants one defect in generated code, tests, docs or a lockfile. Answer keys are
computed by running the generated functions and tests, tracing the generated data flow,
or comparing version tuples, never typed in by hand.
"""

from __future__ import annotations

from collections.abc import Callable

from questionme.exams import GenContext, ItemDraft, choice, generator, pick

# A small library of functions with source text and a callable that matches it.
_FUNCS: list[tuple[str, str, Callable[[float, float], float]]] = [
    (
        "fee",
        "def fee(notional, bps):\n    return notional * bps / 10000",
        lambda a, b: a * b / 10000,
    ),
    (
        "spread_pct",
        "def spread_pct(bid, ask):\n    return (ask - bid) / ((ask + bid) / 2)",
        lambda a, b: (b - a) / ((a + b) / 2),
    ),
    (
        "breakeven",
        "def breakeven(strike, premium):\n    return strike + premium",
        lambda a, b: a + b,
    ),
    (
        "capped_size",
        "def capped_size(equity, cap):\n    return min(equity * 0.02, cap)",
        lambda a, b: min(a * 0.02, b),
    ),
]

_EMPTY_ASSERTS = [
    "assert result is not None",
    "assert isinstance(result, float)",
    "assert True",
    "result  # no assertion",
]


@generator("SW-EX-01")
def test_that_cannot_fail(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    name, src, fn = rng.choice(_FUNCS)
    tests: dict[str, str] = {}
    n = 4
    planted = rng.randrange(n)
    for i in range(n):
        a = round(rng.uniform(90, 110), 2)
        b = round(rng.uniform(1, 20), 2)
        expected = round(fn(a, b), 6)
        body = f"result = {name}({a}, {b})\n    "
        if i == planted:
            body += rng.choice(_EMPTY_ASSERTS)
        else:
            body += f"assert abs(result - {expected}) < 1e-6"
        tests[f"test_{name}_{i + 1}"] = f"def test_{name}_{i + 1}():\n    {body}"
    names = list(tests)
    return ItemDraft(
        prompt=(
            "Here is a function and its tests. One test would still pass if the function "
            "returned a wrong number."
        ),
        data={"function": src, "tests": tests},
        answers=[
            choice(
                "test_that_cannot_fail",
                names[planted],
                names,
                describe="the test whose assertion cannot fail on a wrong result",
            )
        ],
    )


# Mutants: (label, source line, callable) for clamp(x, lo, hi).
def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(x, hi))


_MUTANTS: list[tuple[str, str, Callable[[float, float, float], float]]] = [
    ("M1", "return max(lo, min(x, lo))", lambda x, lo, hi: max(lo, min(x, lo))),
    ("M2", "return min(lo, min(x, hi))", lambda x, lo, hi: min(lo, min(x, hi))),
    ("M3", "return max(lo, max(x, hi))", lambda x, lo, hi: max(lo, max(x, hi))),
    ("M4", "return max(hi, min(x, hi))", lambda x, lo, hi: max(hi, min(x, hi))),
    (
        "M5",
        "return max(lo, min(x, hi)) if x != hi else hi",
        lambda x, lo, hi: max(lo, min(x, hi)) if x != hi else hi,
    ),
    ("M6", "return min(x, hi)", lambda x, lo, hi: min(x, hi)),
    ("M7", "return max(lo, x)", lambda x, lo, hi: max(lo, x)),
]


@generator("SW-EX-02")
def surviving_mutants(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    lo = float(rng.randint(0, 5))
    hi = lo + float(rng.randint(5, 20))
    # Tests cover a random subset of the regions: below, inside, above, at the bounds.
    regions = {
        "below": lo - rng.randint(1, 5),
        "inside": round(rng.uniform(lo + 0.5, hi - 0.5), 1),
        "above": hi + rng.randint(1, 5),
        "at_low": lo,
        "at_high": hi,
    }
    chosen = rng.sample(list(regions), rng.randint(1, 3))
    cases = [(regions[r], lo, hi, _clamp(regions[r], lo, hi)) for r in chosen]
    mutants = rng.sample(_MUTANTS, 5)
    survivors = [
        label for label, _, m in mutants if all(m(x, a, b) == want for x, a, b, want in cases)
    ]
    return ItemDraft(
        prompt=(
            "The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests "
            "call clamp with the listed arguments and assert the listed result exactly. "
            "Each mutant replaces the function body with the line shown."
        ),
        data={
            "tests": [{"args": [x, a, b], "expected": want} for x, a, b, want in cases],
            "mutants": {label: line for label, line, _ in mutants},
        },
        answers=[
            pick(
                "surviving_mutants",
                survivors,
                [m[0] for m in mutants],
                describe="every mutant that passes all the tests",
            )
        ],
    )


_INPUTS = {
    "ticker_param": 'ticker = request.args["ticker"]',
    "uploaded_name": "name = upload.filename",
    "feed_headline": 'headline = feed_item["title"]',
    "config_path": 'path = CONFIG["export_dir"]  # from the user\'s own settings file',
}
_UNSAFE = {
    "sql_string": (
        'cur.execute("SELECT * FROM picks WHERE t = \'" + {v} + "\'")',
        'cur.execute("SELECT * FROM picks WHERE t = ?", ({v},))',
    ),
    "shell_string": (
        'subprocess.run("zip out.zip " + {v}, shell=True)',
        'subprocess.run(["zip", "out.zip", {v}])',
    ),
    "eval_call": ("score = eval({v})", "score = float({v})"),
}
_VAR = {
    "ticker_param": "ticker",
    "uploaded_name": "name",
    "feed_headline": "headline",
    "config_path": "path",
}


@generator("SW-EX-03")
def taint_path(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    untrusted = ["ticker_param", "uploaded_name", "feed_headline"]
    sinks = list(_UNSAFE)
    bad_input = rng.choice(untrusted)
    bad_sink = rng.choice(sinks)
    lines = [_INPUTS[k] for k in _INPUTS]
    used_inputs = [k for k in _INPUTS if k != bad_input]
    rng.shuffle(used_inputs)
    flows: list[tuple[str, str, bool]] = [(bad_input, bad_sink, True)]
    for sink, inp in zip([s for s in sinks if s != bad_sink], used_inputs, strict=False):
        flows.append((inp, sink, False))
    rng.shuffle(flows)
    for inp, sink, unsafe in flows:
        unsafe_line, safe_line = _UNSAFE[sink]
        lines.append((unsafe_line if unsafe else safe_line).format(v=_VAR[inp]))
    # The key is traced from the generated flows, not from the planted choice.
    tainted = [(i, s) for i, s, u in flows if u and i in untrusted]
    inp, sink = tainted[0]
    return ItemDraft(
        prompt=(
            "Read this handler. Request arguments, uploaded file names and feed text are "
            "untrusted; the settings file is the owner's own. Find the untrusted input that "
            "reaches a call which runs it as code or a command."
        ),
        data={"code": "\n".join(lines)},
        answers=[
            choice(
                "input", inp, list(_INPUTS), describe="the untrusted input on the dangerous path"
            ),
            choice("sink", sink, sinks, describe="the kind of call it reaches"),
        ],
    )


_PARAMS = [
    ("max_positions", "int", (5, 30)),
    ("stop_loss_pct", "pct", (5, 25)),
    ("min_volume", "int", (100_000, 2_000_000)),
    ("refresh_minutes", "int", (5, 60)),
    ("min_score", "int", (50, 90)),
    ("max_spread_pct", "pct", (2, 15)),
]


@generator("SW-EX-04")
def doc_mismatch(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    params = rng.sample(_PARAMS, 4)
    code: dict[str, float | int] = {}
    docs: dict[str, str] = {}
    for name, kind, (lo, hi) in params:
        v = rng.randint(lo, hi)
        if kind == "pct":
            code[name] = round(v / 100, 2)
            docs[name] = f"defaults to {v}%"
        else:
            code[name] = v
            docs[name] = f"defaults to {v:,}"
    victim = rng.choice(params)
    name, kind, (lo, hi) = victim
    new = rng.choice(
        [v for v in range(lo, hi + 1) if (round(v / 100, 2) if kind == "pct" else v) != code[name]]
    )
    code[name] = round(new / 100, 2) if kind == "pct" else new
    # Recompute the mismatch from the rendered texts so the key matches what is shown.
    mismatched = []
    for p, k, _ in params:
        doc_val = float(docs[p].split()[-1].rstrip("%").replace(",", ""))
        code_val = float(code[p]) * (100 if k == "pct" else 1)
        if abs(doc_val - code_val) > 1e-9:
            mismatched.append(p)
    return ItemDraft(
        prompt=(
            "The README lists the defaults below. The code's defaults are also shown "
            "(percentages in code are decimals, 0.05 = 5%)."
        ),
        data={"readme": docs, "code_defaults": code},
        answers=[
            pick(
                "contradicted",
                mismatched,
                [p[0] for p in params],
                describe="every parameter whose README default differs from the code",
            )
        ],
    )


def _v(s: str) -> tuple[int, ...]:
    return tuple(int(x) for x in s.split("."))


@generator("SW-EX-05")
def affected_versions(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    pkgs = rng.sample(["httplib", "yamlparse", "numcore", "tablekit", "authlite", "zipstream"], 5)
    lock: dict[str, str] = {}
    advisories: list[dict[str, str]] = []
    for p in pkgs:
        major, minor, patch = rng.randint(1, 4), rng.randint(0, 9), rng.randint(0, 9)
        lock[p] = f"{major}.{minor}.{patch}"
    for p in rng.sample(pkgs, 3):
        major = int(lock[p].split(".")[0])
        intro = f"{major}.{rng.randint(0, 5)}.0"
        fixed = f"{major}.{rng.randint(int(intro.split('.')[1]) + 1, 10)}.{rng.randint(0, 3)}"
        advisories.append({"package": p, "introduced": intro, "fixed": fixed})
    affected = sorted(
        {
            a["package"]
            for a in advisories
            if _v(a["introduced"]) <= _v(lock[a["package"]]) < _v(a["fixed"])
        }
    )
    return ItemDraft(
        prompt=(
            "A lockfile pins these versions. Each advisory affects versions from "
            "'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers."
        ),
        data={"lockfile": lock, "advisories": advisories},
        answers=[
            pick(
                "affected",
                affected,
                pkgs,
                describe="every installed package that falls inside an advisory's affected range",
            )
        ],
    )
