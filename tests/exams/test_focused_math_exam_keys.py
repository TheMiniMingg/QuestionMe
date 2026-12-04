"""Exam keys corrected by the focused audit of the finance math (pass 2)."""

from __future__ import annotations

import math
import re
from typing import Any

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[tuple[ItemDraft, GenContext]]:
    (pack,) = [p for p in load_packs(builtin_pack_dirs()) if p.id == pack_id]
    fam = next(f for f in pack.exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    runner = InProcessRunner()
    out = []
    for seed in seeds:
        ctx = GenContext(family=fam, seed=seed, runner=runner)
        try:
            out.append((gen(ctx), ctx))
        except ExamGenerationError:
            continue
    return out


def test_overlapping_window_lags_count_observations_not_days() -> None:
    """PS-EX-03 keyed Newey-West lags of horizon - 1 days even when a new window starts every
    other day, where each observation shares days with only ceil(horizon / 2) - 1 others."""
    drafts = _drafts("probability", "PS-EX-03", range(40))
    every_other_day = 0
    for draft, ctx in drafts:
        m = re.search(r"its (\d+)-day forward return .* every (\d+) trading day", draft.prompt)
        assert m is not None
        horizon, step = int(m.group(1)), int(m.group(2))
        outputs: Any = ctx.calls[-1].outputs
        if step < horizon:
            assert outputs["lags"] == math.ceil(horizon / step) - 1
            every_other_day += step == 2
    assert every_other_day


def test_a_seasonal_move_against_the_change_does_not_explain_it() -> None:
    """MA-EX-07 keyed "mostly seasonal" on |share| > 0.5, so a latest change running against
    the usual seasonal move (share below -0.5, the change is news) was keyed as seasonal; the
    calculation's warning said the same."""
    against = 0
    for draft, ctx in _drafts("macro", "MA-EX-07", range(60)):
        share = next(a.value for a in draft.answers if a.name == "seasonal_share_of_change")
        mostly = next(a.value for a in draft.answers if a.name == "mostly_seasonal")
        assert isinstance(share, float)
        assert mostly is (share > 0.5)
        outputs: Any = ctx.calls[-1].outputs
        if share < -0.5:
            against += 1
            assert not any("explains much" in w for w in outputs["warnings"])
            assert any("runs against" in w for w in outputs["warnings"])
    assert against
