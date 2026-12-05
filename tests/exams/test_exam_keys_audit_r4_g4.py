"""Round 4 audit, group 4: items read from the test-taker's side (macro, flows, earnings and
events, game theory, core reasoning). Each check recomputes the key from what the prompt
shows, without the repo's calc functions."""

from __future__ import annotations

import math
import re
from datetime import date
from typing import Any

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
RUNNER = InProcessRunner()


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[ItemDraft]:
    fam = next(f for f in PACKS[pack_id].exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    out = []
    for seed in seeds:
        try:
            out.append(gen(GenContext(family=fam, seed=seed, runner=RUNNER)))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out
    return out


def _data(draft: ItemDraft) -> Any:
    assert draft.data is not None
    return draft.data


def _key(draft: ItemDraft, name: str) -> Any:
    return next(a for a in draft.answers if a.name == name)


def _passes(draft: ItemDraft, name: str, got: float) -> bool:
    a = _key(draft, name)
    return math.isclose(got, float(a.value), rel_tol=a.rel_tol, abs_tol=a.abs_tol)


def test_false_signals_are_not_always_the_last_date() -> None:
    """MA-EX-04 always had exactly one false signal, always the last date: the pick was free.
    Now a false signal can also come soon after an earlier recession, far from the next."""
    month = 365.25 / 12
    not_last = 0
    for draft in _drafts("macro", "MA-EX-04", range(40)):
        d = _data(draft)
        sigs = [date.fromisoformat(s) for s in d["signal_dates"]]
        evs = [date.fromisoformat(e) for e in d["event_dates"]]
        leads, false = [], []
        for s in sigs:
            nxt = [e for e in evs if e >= s]
            lead = (nxt[0] - s).days / month if nxt else math.inf
            assert lead <= 30 or lead >= 42  # clear of the 36-month cut-off
            (leads if lead <= 36 else false).append(lead if lead <= 36 else s.isoformat())
        leads.sort()
        k = len(leads)
        median = leads[k // 2] if k % 2 else (leads[k // 2 - 1] + leads[k // 2]) / 2
        assert _passes(draft, "min_lead_months", leads[0])
        assert _passes(draft, "median_lead_months", median)
        assert _passes(draft, "max_lead_months", leads[-1])
        assert sorted(_key(draft, "false_signals").value) == sorted(false)
        assert false
        not_last += false != [d["signal_dates"][-1]]
    assert not_last >= 10


def test_rebalance_prompt_is_a_full_sentence() -> None:
    """FS-EX-02 opened with a fragment ("A fund that held $X billion when it rebalanced ...
    at the last quarter end."); the key is unchanged."""
    for draft in _drafts("flows_sentiment", "FS-EX-02", range(20)):
        assert "at the last quarter end has not traded since." in draft.prompt
        x = _data(draft)
        a, w = x["aum"], x["target_equity_weight"]
        eq, bd = a * w * (1 + x["equity_return"]), a * (1 - w) * (1 + x["bond_return"])
        rebalances = abs(eq / (eq + bd) - w) > x["band"]
        assert _passes(draft, "stock_weight_now", eq / (eq + bd))
        assert _passes(draft, "stock_flow", w * (eq + bd) - eq if rebalances else 0.0)


def test_trend_closes_are_a_short_list() -> None:
    """FS-EX-03 listed 70-130 closes, so finding the close 40 or 60 days back meant a long,
    error-prone count; it now shows only a few closes before the longest lookback's start."""
    for draft in _drafts("flows_sentiment", "FS-EX-03", range(40)):
        p, lbs = _data(draft)["closes"], _data(draft)["lookbacks"]
        assert max(lbs) < len(p) <= max(lbs) + 10
        assert f"Below are {len(p)} daily closes" in draft.prompt
        today = {lb: p[-1] / p[-1 - lb] - 1 >= 0 for lb in lbs}
        signal = sum(1 if today[lb] else -1 for lb in lbs) / len(lbs)
        dist = {lb: abs(p[-lb] / p[-1] - 1) for lb in lbs}
        nearest = min(dist, key=dist.__getitem__)
        assert _passes(draft, "net_signal", signal)
        assert _key(draft, "nearest_lookback").value == str(nearest)
        assert _passes(draft, "distance_to_flip", dist[nearest])


def test_no_stock_has_the_same_kind_of_event_twice() -> None:
    """EE-EX-01 could list two earnings dates for one stock a week apart."""
    for draft in _drafts("earnings_events", "EE-EX-01", range(40)):
        d = _data(draft)
        pairs = [(e["underlying"], e["kind"]) for e in d["events"]]
        assert len(pairs) == len(set(pairs))
        as_of = d["as_of"]
        exits = {p["underlying"]: p for p in d["positions"]}
        inside = [
            e
            for e in d["events"]
            if e["underlying"] in exits
            and as_of <= e["on"] <= exits[e["underlying"]]["exit_or_expiry"]
        ]
        unplanned = [e for e in inside if not e["plan_mentions"]]
        assert _passes(draft, "events_before_exit", len(inside))
        assert _passes(draft, "unplanned_events", len(unplanned))
        (name,) = {exits[e["underlying"]]["name"] for e in unplanned}
        assert _key(draft, "position_with_unplanned_event").value == name


def test_monthly_table_keys_sort_in_calendar_order() -> None:
    """CR-EX-03 keyed the table by month name, and the data is shown with sorted keys, so it
    read Apr, Aug, Dec, Feb, ... while the claims spoke of 'the second half'."""
    for draft in _drafts("core_reasoning", "CR-EX-03", range(40)):
        table = _data(draft)["monthly_pnl"]
        keys = list(table)
        assert keys == sorted(keys) == [f"2025-{k:02d}" for k in range(1, 13)]
        pnl = [table[k] for k in keys]
        wrong = _key(draft, "misread_claim").value
        if wrong == "A":
            assert _passes(draft, "actual_total", sum(pnl))
        elif wrong == "B":
            assert _passes(draft, "actual_second_half_mean", sum(pnl[6:]) / 6)
        else:
            best = keys[pnl.index(max(pnl))]
            assert _key(draft, "actual_best_month").value == best
            claim = re.search(
                r"^C\. The best month was (\S+), with (-?[\d.]+)\.$", draft.prompt, re.M
            )
            assert claim
            assert (claim.group(1), float(claim.group(2))) != (best, max(pnl))


def test_anchor_and_drawdown_records_fit_the_budget() -> None:
    """GB-EX-04 had up to 40 levels (two band checks each) and GB-EX-05 up to 30 trades
    (about five steps each): over or near 150 steps by hand."""
    for draft in _drafts("game_theory_behavior", "GB-EX-04", range(30)):
        d = _data(draft)
        levels, tol, step = d["levels"], d["tolerance"], d["round_step"]
        assert 15 <= len(levels) <= 25
        n = len(levels)
        at_entry = sum(abs(x["level"] - x["entry_price"]) <= tol * x["entry_price"] for x in levels)
        at_round = sum(
            abs(x["level"] - round(x["level"] / step) * step) <= tol * x["level"] for x in levels
        )
        chance = sum(min(1.0, 2 * tol * x["level"] / step) for x in levels) / n
        assert _passes(draft, "share_at_entry", at_entry / n)
        assert _passes(draft, "share_at_round_numbers", at_round / n)
        assert _key(draft, "round_above_twice_chance").value is (at_round / n > 2 * chance)
    for draft in _drafts("game_theory_behavior", "GB-EX-05", range(30)):
        d = _data(draft)
        assert 20 <= len(d["trades"]) <= 24
        eq = peak = float(d["equity_start"])
        dd, calm, after_win, after_loss = [], [], [], []
        prev = None
        for t in d["trades"]:
            (dd if eq < peak else calm).append(t["risk"])
            if prev is not None:
                (after_win if prev > 0 else after_loss).append(t["risk"])
            eq += t["pnl"]
            peak = max(peak, eq)
            prev = t["pnl"]

        def mean(xs: list[float]) -> float:
            return sum(xs) / len(xs)

        assert _passes(draft, "risk_ratio_in_drawdown", mean(dd) / mean(calm))
        assert _passes(draft, "risk_ratio_after_wins", mean(after_win) / mean(after_loss))
