"""Exam keys and margins fixed in audit group E (core reasoning, own process, game theory,
infrastructure cost, sector). Each check recomputes the key from the data the prompt shows,
without the repo's calc functions."""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta
from fractions import Fraction
from typing import Any
from zoneinfo import ZoneInfo

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[ItemDraft]:
    (pack,) = [p for p in load_packs(builtin_pack_dirs()) if p.id == pack_id]
    fam = next(f for f in pack.exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    runner = InProcessRunner()
    out = []
    for seed in seeds:
        ctx = GenContext(family=fam, seed=seed, runner=runner)
        try:
            out.append(gen(ctx))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out
    return out


def _field(draft: ItemDraft, name: str) -> Any:
    return next(a for a in draft.answers if a.name == name)


def _passes(draft: ItemDraft, name: str, got: float) -> bool:
    a = _field(draft, name)
    return math.isclose(got, float(a.value), rel_tol=a.rel_tol, abs_tol=a.abs_tol)


def test_misread_table_claim_is_never_a_rounding_of_the_truth() -> None:
    """CR-EX-03 drew 102 planted 'made 28.3' against a true total of 28.2."""
    for draft in _drafts("core_reasoning", "CR-EX-03", range(95, 125)):
        data: Any = draft.data
        pnl = list(data["monthly_pnl"].values())
        total, h2_mean = sum(pnl), sum(pnl[6:]) / 6
        claims = re.findall(r"^[ABC]\. (.*)$", draft.prompt, flags=re.M)
        wrong = "ABC".index(str(_field(draft, "misread_claim").value))
        if wrong == 0:
            m = re.search(r"(made|lost) (-?[\d.]+)", claims[0])
            assert m
            shown = float(m.group(2)) * (-1 if m.group(1) == "lost" else 1)
            assert abs(shown - total) >= max(0.05 * abs(total), 1.0)
            assert _passes(draft, "actual_total", total)
        elif wrong == 1:
            m = re.search(r"averaged (-?[\d.]+)", claims[1])
            assert m
            assert abs(float(m.group(1)) - h2_mean) >= max(0.05 * abs(h2_mean), 0.2)
            assert _passes(draft, "actual_second_half_mean", h2_mean)


def test_net_profit_halves_differ_clearly() -> None:
    """OP-EX-05 seed 258 had halves of 2701.95 and 2693.19."""
    for draft in _drafts("own_process", "OP-EX-05", range(250, 270)):
        data: Any = draft.data
        months = data["months"]
        half = len(months) // 2
        n1 = sum(m["gross_pnl"] - m["costs"] for m in months[:half])
        n2 = sum(m["gross_pnl"] - m["costs"] for m in months[half:])
        assert abs(n2 - n1) >= 0.02 * max(abs(n1), abs(n2))
        assert _field(draft, "net_fell").value is (n2 < n1)


def _w(p: float, g: float) -> float:
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return float(p**g / (p**g + (1 - p) ** g) ** (1 / g))


def _cpt_parts(outcomes: list[dict[str, float]]) -> tuple[float, float]:
    gains = sorted((o for o in outcomes if o["value"] > 0), key=lambda o: -o["value"])
    losses = sorted((o for o in outcomes if o["value"] < 0), key=lambda o: o["value"])
    gain = loss = cum = 0.0
    for o in gains:
        gain += (_w(cum + o["probability"], 0.61) - _w(cum, 0.61)) * o["value"] ** 0.88
        cum += o["probability"]
    cum = 0.0
    for o in losses:
        loss -= (_w(cum + o["probability"], 0.69) - _w(cum, 0.69)) * 2.25 * (-o["value"]) ** 0.88
        cum += o["probability"]
    return gain, loss


def test_prospect_value_tolerance_scales_with_its_two_parts() -> None:
    """GB-EX-01 keyed a small net of two large terms (33.7 - 29.7) within +/-0.5."""
    for draft in _drafts("game_theory_behavior", "GB-EX-01", range(0, 25)):
        assert "v(x) = -2.25 * (-x)^0.88" in draft.prompt
        data: Any = draft.data
        gain, loss = _cpt_parts(data["outcomes"])
        pv, terms = gain + loss, gain - loss
        key = _field(draft, "prospect_value")
        assert math.isclose(float(key.value), pv, rel_tol=1e-9)
        assert abs(pv) >= 0.10 * terms
        assert key.abs_tol >= 0.0099 * terms
        assert _field(draft, "takes_trade").value is (pv > 0)
        # Three significant figures on every factor is enough to pass.
        r3 = 0.0
        cum_g = cum_l = 0.0
        for o in sorted(data["outcomes"], key=lambda o: -abs(o["value"])):
            x, p = o["value"], o["probability"]
            if x > 0:
                wt = _w(cum_g + p, 0.61) - _w(cum_g, 0.61)
                cum_g += p
                r3 += float(f"{wt:.3g}") * float(f"{x**0.88:.3g}")
            else:
                wt = _w(cum_l + p, 0.69) - _w(cum_l, 0.69)
                cum_l += p
                r3 -= float(f"{wt:.3g}") * 2.25 * float(f"{(-x) ** 0.88:.3g}")
        assert _passes(draft, "prospect_value", r3)


def test_games_without_a_pure_equilibrium_are_kept() -> None:
    """GB-EX-03 keyed the count with abs_tol=0, so a count of 0 was always redrawn."""
    counts = set()
    for draft in _drafts("game_theory_behavior", "GB-EX-03", range(0, 40)):
        data: Any = draft.data
        a, b = data["payoffs_A"], data["payoffs_B"]
        pure = [
            (i, j)
            for i in range(2)
            for j in range(2)
            if a[i][j] > a[1 - i][j] and b[i][j] > b[i][1 - j]
        ]
        counts.add(len(pure))
        assert _passes(draft, "pure_equilibria", len(pure))
        assert not any(_passes(draft, "pure_equilibria", n) for n in range(3) if n != len(pure))
        if len(pure) != 1:
            q = Fraction(a[1][1] - a[0][1], a[0][0] - a[0][1] - a[1][0] + a[1][1])
            p = Fraction(b[1][1] - b[1][0], b[0][0] - b[0][1] - b[1][0] + b[1][1])
            assert _passes(draft, "a_first_prob", float(p))
            assert _passes(draft, "b_first_prob", float(q))
    assert counts == {0, 1, 2}


def test_schedule_audit_says_every_trading_day_closes_at_four() -> None:
    """IO-EX-01 counted the 1:00 p.m. early closes (Nov 27, Dec 24) as 4:00 p.m. closes."""
    utc, ny = ZoneInfo("UTC"), ZoneInfo("America/New_York")
    for draft in _drafts("infra_operations_cost", "IO-EX-01", range(0, 20)):
        assert "ignore early-close days" in draft.prompt
        d: Any = draft.data
        hol = {date.fromisoformat(x) for x in d["market_holidays"]}
        hh, mm = map(int, d["run_time"].split(":"))
        early = closed = 0
        day = date.fromisoformat(d["start"])
        while day <= date.fromisoformat(d["end"]):
            if day.weekday() < 5:
                local = datetime(day.year, day.month, day.day, hh, mm, tzinfo=utc).astimezone(ny)
                if local.date().weekday() >= 5 or local.date() in hol:
                    closed += 1
                elif local.hour * 60 + local.minute < 16 * 60 + d["data_ready_minutes"]:
                    early += 1
            day += timedelta(days=1)
        assert _passes(draft, "runs_before_data_ready", early)
        assert _passes(draft, "runs_on_closed_days", closed)


def test_retry_wording_matches_independent_per_layer_failures() -> None:
    """IO-EX-02 keys (sum of p^k for k <= r) ^ layers: each layer's calls fail independently."""
    for draft in _drafts("infra_operations_cost", "IO-EX-02", range(0, 15)):
        assert "independently of every other call and of what happens in the layers" in (
            draft.prompt
        )
        d: Any = draft.data
        p, r, n = d["failure_probability"], d["max_retries"], d["layers"]
        mult = sum(p**k for k in range(r + 1)) ** n
        assert _passes(draft, "expected_load_multiplier", mult)
        assert _passes(draft, "worst_case_multiplier", (r + 1) ** n)
        assert _passes(draft, "bottom_rate", mult * d["base_rate"])


def test_budget_crossing_has_a_margin() -> None:
    """IO-EX-04 seed 293 crossed at 1610.18 against a budget of 1610."""
    for draft in _drafts("infra_operations_cost", "IO-EX-04", range(285, 305)):
        d: Any = draft.data
        budget = d["monthly_budget"]
        totals = [
            sum(i["monthly_cost"] * (1 + i["monthly_growth"]) ** t for i in d["items"])
            for t in range(d["months"])
        ]
        k = next(k for k, v in enumerate(totals) if v > budget)
        assert totals[k] >= 1.01 * budget
        assert totals[k - 1] <= 0.99 * budget
        assert _passes(draft, "first_month_over_budget", k + 1)


def test_herfindahl_is_of_shares_of_total_revenue() -> None:
    """SI-EX-01 could be read as shares of the named customers' own total."""
    for draft in _drafts("sector_industry", "SI-EX-01", range(0, 15)):
        assert "shares of total revenue" in draft.prompt
        d: Any = draft.data
        values = [c["value"] for c in d["customers"]]
        assert _passes(draft, "hhi", sum((v / d["revenue"]) ** 2 for v in values))
        assert not _passes(draft, "hhi", sum((v / sum(values)) ** 2 for v in values))


# ------------------------------------------------------------------------------------------
# Round 2
# ------------------------------------------------------------------------------------------


def test_ordinary_boundary_candidates_stay_off_every_boundary() -> None:
    """CR-EX-02 with a 5-day limit drew 'ordinary' inputs held 1 day, just past zero."""
    for draft in _drafts("core_reasoning", "CR-EX-02", range(0, 40)):
        m = re.search(r"days held reach (\d+)", draft.prompt)
        assert m
        limit = int(m.group(1))
        picked = set(_field(draft, "boundary_cases").value)
        data: Any = draft.data
        for label, case in data["candidates"].items():
            if label not in picked:
                days = case["days_held"]
                assert days >= 2, (label, case, limit)
                assert abs(days - limit) >= 2, (label, case, limit)


def test_dividend_holding_window_has_to_be_applied() -> None:
    """TX-EX-03 keyed the note's count minus one on every item: the holding never left the
    121-day window."""
    capped = 0
    for draft in _drafts("broker_account_tax", "TX-EX-03", range(0, 40)):
        d: Any = draft.data
        ex, buy, sell = (
            date.fromisoformat(d[k]) for k in ("ex_dividend_date", "buy_date", "sell_date")
        )
        start, end = ex - timedelta(days=60), ex + timedelta(days=60)
        held = sum(start <= buy + timedelta(days=k) <= end for k in range(1, (sell - buy).days + 1))
        m = re.search(r"A note counts (\d+) days held", draft.prompt)
        assert m
        assert int(m.group(1)) == (sell - buy).days + 1
        assert _passes(draft, "days_held_in_window", held)
        assert _field(draft, "qualified").value is (held >= 61 and buy < ex <= sell)
        capped += not _passes(draft, "days_held_in_window", int(m.group(1)) - 1)
    assert capped >= 8


def test_wilson_tolerance_rules_out_the_wald_interval() -> None:
    """OP-EX-03 at rel_tol 0.01 passed the Wald interval on both bounds a third of the time."""
    wald = 0
    for draft in _drafts("own_process", "OP-EX-03", range(0, 40)):
        assert "z = 1.96" in draft.prompt
        d: Any = draft.data
        n, p, z = d["trades"], d["wins"] / d["trades"], 1.96
        centre = (p + z * z / (2 * n)) / (1 + z * z / n)
        half = z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        assert _passes(draft, "lower", centre - half)
        assert _passes(draft, "upper", centre + half)
        se = z * math.sqrt(p * (1 - p) / n)
        wald += _passes(draft, "lower", p - se) and _passes(draft, "upper", p + se)
    assert wald <= 3


def test_record_lengths_are_workable_by_hand() -> None:
    """OP-EX-01, OP-EX-04 and GB-EX-05 had 40-90 rows, hundreds of steps at a 1-2% tolerance."""
    for pack, fid, key in (
        ("own_process", "OP-EX-01", "decisions"),
        ("own_process", "OP-EX-04", "outcomes"),
        ("game_theory_behavior", "GB-EX-05", "trades"),
    ):
        for draft in _drafts(pack, fid, range(0, 15)):
            data: Any = draft.data
            assert 20 <= len(data[key]) <= 30, (fid, len(data[key]))


def test_round_number_anchor_flag_goes_both_ways() -> None:
    """GB-EX-04 with a step of 1 put every level of 100 or more at a round number by chance,
    so the flag was false on every step-1 item."""
    flags = set()
    for draft in _drafts("game_theory_behavior", "GB-EX-04", range(0, 40)):
        d: Any = draft.data
        step, tol, levels = d["round_step"], d["tolerance"], d["levels"]
        assert step in (10.0, 25.0)
        at_round = at_entry = 0
        for x in levels:
            lv, en = x["level"], x["entry_price"]
            gap_round = abs(lv - round(lv / step) * step)
            gap_entry = abs(lv - en)
            # No level is 'at' or not 'at' an anchor by a hair.
            assert abs(gap_round - tol * lv) > 0.1 * tol * lv
            assert abs(gap_entry - tol * en) > 0.1 * tol * en
            at_round += gap_round <= tol * lv
            at_entry += gap_entry <= tol * en
        share = at_round / len(levels)
        chance = sum(min(1.0, 2 * tol * x["level"] / step) for x in levels) / len(levels)
        assert abs(share - 2 * chance) > 0.04
        assert _passes(draft, "share_at_round_numbers", share)
        assert _passes(draft, "share_at_entry", at_entry / len(levels))
        flag_value = _field(draft, "round_above_twice_chance").value
        assert flag_value is (share > 2 * chance)
        flags.add(flag_value)
    assert flags == {True, False}


def test_loop_gain_is_clear_of_one() -> None:
    """SD-EX-03 drew loops whose gain was within 0.01 of 1 (settles or not by a hair)."""
    for draft in _drafts("system_design", "SD-EX-03", range(0, 40)):
        d: Any = draft.data
        settle = []
        for name, links in d["loops"].items():
            gain = math.prod(link["strength"] for link in links)
            assert abs(gain - 1) > 0.03
            if gain < 1:
                settle.append(name)
        assert sorted(_field(draft, "loops_that_settle").value) == sorted(settle)


def test_requirements_list_no_duplicates() -> None:
    """SD-EX-01 showed requirements such as 'host_a OR host_a' and the same requirement twice."""
    for draft in _drafts("system_design", "SD-EX-01", range(0, 40)):
        d: Any = draft.data
        for reqs in d["requirements"].values():
            assert len(set(reqs)) == len(reqs)
            for r in reqs:
                alts = r.split(" OR ")
                assert len(set(alts)) == len(alts)


def test_schedule_states_dst_dates_and_ready_time_rule() -> None:
    """IO-EX-01: a summer run at exactly the ready time had no stated rule; the range bounds
    and the daylight-saving dates were not given."""
    for draft in _drafts("infra_operations_cost", "IO-EX-01", range(0, 20)):
        assert "both dates included" in draft.prompt
        assert "counts as on time, not before" in draft.prompt
        assert "2026-03-08 to 2026-11-01" in draft.prompt
        d: Any = draft.data
        hol = set(d["market_holidays"])
        hh, mm = map(int, d["run_time"].split(":"))
        early = trading = 0
        day = date.fromisoformat(d["start"])
        while day <= date.fromisoformat(d["end"]):
            if day.weekday() < 5 and day.isoformat() not in hol:
                trading += 1
                offset = 4 if date(2026, 3, 8) <= day < date(2026, 11, 1) else 5
                early += hh * 60 + mm - offset * 60 < 16 * 60 + d["data_ready_minutes"]
            day += timedelta(days=1)
        assert _passes(draft, "runs_before_data_ready", early)
        # Reading every run at UTC-5 (no daylight saving) gives every trading day: wrong.
        assert 0 < early < trading
        assert not _passes(draft, "runs_before_data_ready", trading)


def test_availability_note_does_not_name_the_weakest_value() -> None:
    """IO-EX-03's note quoted the weakest component's availability, which matched exactly one
    component on every item."""
    for draft in _drafts("infra_operations_cost", "IO-EX-03", range(0, 20)):
        assert "as that of its weakest component. What" in draft.prompt
        d: Any = draft.data
        each = {c["name"]: 1 - (1 - c["availability"]) ** c["replicas"] for c in d["components"]}
        total = math.prod(each.values())
        assert _passes(draft, "availability", total)
        assert _field(draft, "weakest_component").value == min(each, key=lambda k: each[k])
        assert _field(draft, "meets_target").value is (total >= d["target"])
