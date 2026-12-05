"""Exam generators for the data engineering and data stack pack (domain 25).

Numeric keys come from the data-quality calculations (duplicate scans, carried-value scans,
table recomputes). Round-trip keys come from running the stated reader rules on the data.
"""

from __future__ import annotations

import json
import re

from questionme.exams import (
    ExamGenerationError,
    GenContext,
    ItemDraft,
    choice,
    generator,
    number,
    pick,
)

# Made-up symbols with a digit, so no item names a real listed company.
_TICKERS = ["AB1", "CD2", "EF3", "GH4", "JK5", "LM6", "NP7", "QR8"]


@generator("DE-EX-01")
def join_fanout(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    tickers = rng.sample(_TICKERS, 5)
    positions = [{"ticker": t, "qty": rng.randint(1, 20) * 10} for t in tickers]
    marks = [{"ticker": t, "pnl_per_share": round(rng.uniform(-3, 3), 2)} for t in tickers]
    dup = rng.choice(tickers)
    # The marks table was loaded twice for one ticker (a corrected row appended, not replaced).
    corrected = next(m for m in marks if m["ticker"] == dup)
    marks.append(
        {
            "ticker": dup,
            "pnl_per_share": round(float(corrected["pnl_per_share"]) + rng.uniform(-0.5, 0.5), 2),
        }
    )
    rng.shuffle(marks)
    joined = []
    for p in positions:
        for m in marks:
            if m["ticker"] == p["ticker"]:
                joined.append(
                    {"ticker": p["ticker"], "pnl": round(p["qty"] * float(m["pnl_per_share"]), 2)}
                )
    out = ctx.calc(
        "data.duplicate_scan", {"rows": joined, "key_fields": ["ticker"], "value_field": "pnl"}
    )
    if int(out["duplicate_keys"]) != 1:
        raise ExamGenerationError("expected one duplicated key")
    # The scan reports key parts as their repr ("'AAA'"); strip the quotes.
    dup_key = str(out["examples"][0]["key"][0]).strip("'\"")
    return ItemDraft(
        prompt=(
            "Daily P/L is computed by joining positions to per-share marks on ticker and "
            "summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed "
            "to. The joined rows are shown."
        ),
        data={"positions": positions, "marks": marks, "joined": joined},
        answers=[
            choice(
                "duplicated_ticker", dup_key, tickers, describe="the ticker the join duplicated"
            ),
            number(
                "reported_total",
                out["total_all_rows"],
                abs_tol=0.01,
                describe="the P/L total over all joined rows, in dollars",
            ),
            number(
                "total_first_mark",
                out["total_first_per_key"],
                abs_tol=0.01,
                describe="the total counting only the first joined row per ticker, in dollars",
            ),
        ],
    )


@generator("DE-EX-02")
def stale_cache(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(30, 50)
    price = rng.uniform(50, 200)
    served: list[float] = []
    for _ in range(n):
        price *= 1 + rng.gauss(0, 0.003)
        served.append(round(price, 2))
    start = rng.randint(3, n - 12)
    length = rng.randint(4, 9)
    for i in range(start + 1, start + length):
        served[i] = served[start]
    # Break any accidental repeats outside the planted run so the key is unambiguous.
    for i in range(1, n):
        if not (start < i < start + length) and served[i] == served[i - 1]:
            served[i] = round(served[i] + 0.01, 2)
    out = ctx.calc("data.carried_value_scan", {"values": served, "min_run": 3})
    runs = out["runs"]
    if len(runs) != 1:
        raise ExamGenerationError("expected one carried run")
    return ItemDraft(
        prompt=(
            "A price cache serves one value per minute for a liquid stock whose source price "
            "changes every minute. Find where the cache kept serving the same value. Index the "
            "minutes from 0."
        ),
        data={"served_prices": served},
        answers=[
            number(
                "stale_start",
                runs[0]["start_index"],
                abs_tol=0.5,
                describe="index of the first minute of the repeated run",
            ),
            number(
                "stale_length",
                runs[0]["length"],
                abs_tol=0.5,
                describe="number of consecutive minutes showing the same value",
            ),
        ],
    )


@generator("DE-EX-03")
def late_records(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    windows = ["W1", "W2", "W3"]
    allowed = rng.choice([30, 60, 120])
    records = []
    for wi, w in enumerate(windows):
        for _ in range(rng.randint(4, 7)):
            event = wi * 3600 + rng.randint(0, 3599)
            window_end = (wi + 1) * 3600
            if rng.random() < 0.25:  # arrives after the cut-off
                arrival = window_end + allowed + rng.randint(1, 900)
            else:
                arrival = min(event + rng.randint(1, allowed), window_end + allowed)
            records.append(
                {
                    "window": w,
                    "event_s": event,
                    "arrival_s": arrival,
                    "amount": round(rng.uniform(-500, 500), 2),
                }
            )
    published: dict[str, float] = {}
    for wi, w in enumerate(windows):
        close = (wi + 1) * 3600 + allowed
        published[w] = round(
            sum(r["amount"] for r in records if r["window"] == w and r["arrival_s"] <= close), 2
        )
    answers = []
    wrong = []
    for w in windows:
        vals = [r["amount"] for r in records if r["window"] == w]
        out = ctx.calc(
            "data.table_recompute",
            {"values": vals, "reported_total": published[w], "tolerance": 1e-9},
        )
        check = next(c for c in out["checks"] if c["statistic"] == "total")
        answers.append(
            number(
                f"total_{w.lower()}",
                check["recomputed"],
                abs_tol=0.01,
                describe=f"correct total for {w} including late records, in dollars",
            )
        )
        if not check["matches"]:
            wrong.append(w)
    if not wrong:
        raise ExamGenerationError("no late records past the cut-off in this draw")
    answers.append(
        pick(
            "wrong_windows", wrong, windows, describe="every window whose published total is wrong"
        )
    )
    return ItemDraft(
        prompt=(
            f"Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event "
            f"time). The job publishes a window's total {allowed} s after the window ends and "
            f"ignores records that arrive later."
        ),
        data={"records": records, "published_totals": published},
        answers=answers,
    )


@generator("DE-EX-04")
def lineage_break(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    raw = rng.sample(["quotes", "chains", "filings", "news", "rates"], 4)
    mids = ["clean_prices", "iv_table", "event_flags"]
    edges: dict[str, list[str]] = {
        "clean_prices": sorted(rng.sample(raw, 2)),
        "iv_table": sorted(rng.sample(raw, 2)),
        "event_flags": sorted(rng.sample(raw, 1)),
        "score": mids[:],
    }
    broken = rng.choice(mids)
    recorded = {k: v for k, v in edges.items() if k != broken}
    # Raw inputs reachable from the score through recorded edges only.
    reach: set[str] = set()
    stack = ["score"]
    while stack:
        node = stack.pop()
        for parent in recorded.get(node, []):
            if parent in raw:
                reach.add(parent)
            else:
                stack.append(parent)
    return ItemDraft(
        prompt=(
            "This lineage store records, for each derived table, the tables it was built "
            "from. Raw feeds have no parents. One derived table used by the score has no "
            "lineage record."
        ),
        data={"lineage_records": recorded, "raw_feeds": raw, "score_built_from": edges["score"]},
        answers=[
            choice(
                "missing_record", broken, mids, describe="the derived table with no lineage record"
            ),
            pick(
                "traceable_raw_inputs",
                sorted(reach),
                raw,
                describe="every raw feed the score can be traced to through the recorded links",
            ),
        ],
    )


_INT = re.compile(r"^-?\d+$")
_FLOAT = re.compile(r"^-?\d*\.\d+$")


def _csv_infer(text: str) -> object:
    """The stated CSV reader: blanks are missing, integers and decimals become numbers,
    timestamps are parsed as local time with any offset dropped, everything else stays text."""
    if text == "":
        return None
    if _INT.match(text):
        return int(text)
    if _FLOAT.match(text):
        return float(text)
    m = re.match(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)([+-]\d\d:\d\d|Z)$", text)
    if m:
        return m.group(1)
    return text


def _json_doubles(value: object) -> object:
    """The stated JSON reader: every number becomes an IEEE 754 double."""
    return json.loads(json.dumps(value), parse_int=float)


def _same(original: object, back: object) -> bool:
    if isinstance(original, int) and not isinstance(original, bool):
        return isinstance(back, int | float) and int(back) == original
    return back == original


@generator("DE-EX-05")
def round_trip(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    fmt = rng.choice(["csv", "json"])
    if fmt == "csv":
        record: dict[str, object] = {
            "cusip": f"0{rng.randint(1000000, 9999999)}X",
            "account": f"00{rng.randint(10000, 99999)}",
            "price": f"{rng.randint(1, 300)}.{rng.choice([d for d in range(11, 100) if d % 10])}",
            "filled_at": (
                f"2026-0{rng.randint(1, 9)}-1{rng.randint(0, 9)}T1{rng.randint(0, 5)}:30:00-05:00"
            ),
            "note": "",
            "qty": str(rng.randint(1, 900)),
        }
        keep = rng.sample(list(record), rng.randint(4, len(record)))
        record = {k: v for k, v in record.items() if k in keep}
        back = {k: _csv_infer(str(v)) for k, v in record.items()}

        def changed(k: str) -> bool:
            orig, got = str(record[k]), back[k]
            if orig == "":
                return got is not None  # blank read as missing is the stated behaviour
            return str(got) != orig

        prompt = (
            "These fields are written to CSV as text and read back by a reader that turns "
            "blank cells into missing, integers and decimals into numbers, and timestamps into "
            "local times with any UTC offset dropped. A field counts as changed if the value "
            "read back, written as text, differs from what was written (blank to missing is "
            "not a change)."
        )
    else:
        record = {
            # Above 2**53 the ids are odd, so never one of the few integers there that a
            # double holds exactly; each is above it in only some items, so "the order id
            # changes" is not right every time.
            "order_id": (
                rng.randint(2**60, 2**62) | 1
                if rng.random() < 0.6
                else rng.randint(10**9, 2**53 - 1)
            ),
            "shares": rng.randint(1, 5000),
            "account": (
                rng.randint(2**53 + 1, 2**55) | 1
                if rng.random() < 0.5
                else rng.randint(10**12, 10**15)
            ),
            # Two decimals ending in a non-zero digit: the shortest form of the double read
            # back is the same text, so the price survives (no "431.0" to "431" question).
            "price": rng.choice([c for c in range(100, 50000, 3) if c % 10]) / 100,
            "symbol": rng.choice(_TICKERS),
        }
        keep = rng.sample(list(record), rng.randint(3, len(record)))
        record = {k: v for k, v in record.items() if k in keep}
        back = _json_doubles(record)  # type: ignore[assignment]

        def changed(k: str) -> bool:
            return not _same(record[k], back[k])  # type: ignore[index]

        prompt = (
            "These fields are sent as JSON to a client that reads every number as an IEEE 754 "
            "double (as JavaScript does). A field counts as changed if the number read back, "
            "written out again in the shortest form that reads back to the same double (as "
            "JavaScript prints numbers), is not the number that was sent."
        )
    fields = list(record)
    return ItemDraft(
        prompt=prompt,
        data={"format": fmt, "record": record},
        answers=[
            pick(
                "changed_fields",
                [k for k in fields if changed(k)],
                fields,
                describe="every field whose value does not survive the round trip",
            )
        ],
    )
