"""Round 4 audit, group g3 (backtesting, data integrity, data engineering, ML, AI
engineering, model risk, system design, software security): items taken from the
test-taker's side.

Each test recomputes the key from what the prompt shows, with code independent of the
calculation it came from.
"""

from __future__ import annotations

import json
import re
from typing import Any

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import build_item, registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner


def _drafts(pack_id: str, family_id: str, seeds: range | list[int]) -> list[ItemDraft]:
    (pack,) = [p for p in load_packs(builtin_pack_dirs()) if p.id == pack_id]
    fam = next(f for f in pack.exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    runner = InProcessRunner()
    out = []
    for seed in seeds:
        try:
            out.append(gen(GenContext(family=fam, seed=seed, runner=runner)))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out
    return out


def _key(draft: ItemDraft, name: str) -> Any:
    return next(a.value for a in draft.answers if a.name == name)


def _ints(pattern: str, text: str) -> list[int]:
    m = re.search(pattern, text)
    assert m is not None, pattern
    return [int(g) for g in m.groups()]


def test_holdout_training_days_are_all_the_rest_and_leaks_follow_from_the_text() -> None:
    """BT-EX-03 said training used "every other day", which also reads as alternate days.
    The training set is every day outside the holdout and the purged stretches."""
    for draft in _drafts("backtesting", "BT-EX-03", range(12)):
        p = draft.prompt
        assert "every other day" not in p
        assert "training uses all the remaining days except" in p
        t, h = _ints(r"over (\d+) days", p)[0], _ints(r"Labels look (\d+) days", p)[0]
        first, last = _ints(r"holdout is days (\d+) to (\d+)", p)
        purge, embargo = _ints(
            r"except the (\d+) days just before the holdout and the (\d+) days", p
        )
        train = [i for i in range(t) if i < first - purge or i > last + embargo]
        leaks = sum(first - h <= i < first or last < i <= last + h for i in train)
        barred = sum(last + h < i <= last + 2 * h for i in train)
        assert leaks == _key(draft, "label_leaks")
        assert _key(draft, "split_clean") is (leaks == 0 and barred == 0)


def _built(pack_id: str, family_id: str, seeds: list[int]) -> list[tuple[dict, dict]]:
    """(data shown, expected keys) for items built exactly as an exam run builds them."""
    (pack,) = [p for p in load_packs(builtin_pack_dirs()) if p.id == pack_id]
    fam = next(f for f in pack.exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    out = []
    for seed in seeds:
        item = build_item(fam, gen, seed=seed, index=0, runner=InProcessRunner())
        shown = item.prompt.split("Data (JSON):", 1)[1].split("\n\nAnswer with", 1)[0]
        out.append((json.loads(shown), dict(item.expected)))
    return out


def test_high_score_direction_does_not_depend_on_how_the_bins_are_read() -> None:
    """ML-EX-03 keyed the direction on the count-weighted gap over the bins from 0.5 up,
    but some draws (build seed 187) had most of those bins missing the other way."""
    for data, expected in _built("ml_data_science", "ML-EX-03", [*range(1, 9), 187]):
        rows = [r for r in data["calibration_table"] if r["count"] and float(r["bin"][1:4]) >= 0.5]
        gaps = [r["mean_score"] - r["positives"] / r["count"] for r in rows]
        weighted = sum(r["count"] * g for r, g in zip(rows, gaps, strict=True))
        over = sum(g > 0 for g in gaps)
        want = expected["direction"]["value"]
        assert want == ("overconfident" if weighted > 0 else "underconfident")
        assert (over > len(gaps) / 2) is (want == "overconfident")
        assert (len(gaps) - over > len(gaps) / 2) is (want == "underconfident")
