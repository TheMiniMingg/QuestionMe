"""Exam keys that the data shown in the prompt could contradict (sweep 2)."""

from __future__ import annotations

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
            continue  # a rejected draw: the real build retries with a new seed
    return out


def _key(draft: ItemDraft, name: str) -> object:
    return next(a.value for a in draft.answers if a.name == name)


def _last_output(ctx: GenContext, name: str) -> float:
    outputs: Any = ctx.calls[-1].outputs
    return float(outputs[name])


def test_bump_keys_follow_the_rounded_estimates_shown() -> None:
    """MN-EX-07 shows estimates to 5 places but keyed the best bump and the noise call on
    unrounded errors, so seeds 195, 200 and 207 keyed answers the shown data refutes."""
    drafts = _drafts("math_numerical", "MN-EX-07", range(190, 212))
    assert drafts
    for draft, ctx in drafts:
        analytic = _last_output(ctx, "analytic")
        shown: Any = draft.data
        errs = {k: abs(v - analytic) for k, v in shown["estimates_by_bump"].items()}
        assert _key(draft, "best_bump") == min(errs, key=errs.__getitem__)
        noisy = errs["0.0001"] > 10 * min(errs.values())
        assert _key(draft, "smallest_bump_noise_dominated") is noisy


def test_version_switch_p_value_is_never_on_the_cut_off() -> None:
    """MO-EX-05 did not name its test and kept draws with p next to 0.05, where Welch and
    pooled t-tests can disagree."""
    drafts = _drafts("modeling_model_risk", "MO-EX-05", range(60))
    assert drafts
    for draft, ctx in drafts:
        assert "Welch" in draft.prompt
        p = _last_output(ctx, "difference_p_value")
        assert abs(p - 0.05) >= 0.01
        assert _key(draft, "changed_at_switch") is (p < 0.05)
