"""What a planted-problems run will cost, said before anything is spent.

Each case is one full review, so a case costs what a review costs. Before any run there is
nothing measured, and the estimate is the typical use of one review
(:data:`questionme.review.preview.TYPICAL_TOKENS`, a range) at the model's price. Once a run
has finished at least :data:`MIN_MEASURED` cases, its real token counts per case are used
instead, at the price of the model asked about: the low end prices the measured tokens as
they were, the high end adds :data:`~questionme.review.preview.THINKING_PER_CALL` written
tokens per model call (a model that thinks more than the measured one costs more). Either
way each case is capped at its own limit, and the run never passes its total cap.
"""

from __future__ import annotations

import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_UP, Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from questionme.config.settings import ModelChoice, Settings
    from questionme.planted.run import PlantedRun

#: Finished cases a measured run needs before its tokens replace the typical range.
MIN_MEASURED = 3
CENT = Decimal("0.01")
_MTOK = Decimal(1_000_000)


@dataclass(frozen=True)
class Tokens:
    """Tokens one case reads and writes (low, high), and model calls."""

    in_low: int
    in_high: int
    out_low: int
    out_high: int
    measured_cases: int = 0
    measured_model: str = ""


@dataclass(frozen=True)
class RunEstimate:
    model: str
    cases: int
    per_case_low: Decimal
    per_case_high: Decimal
    low: Decimal
    high: Decimal
    per_case_cap: Decimal
    price_is_guess: bool
    tokens: Tokens

    @property
    def capped(self) -> bool:
        """Even a cheap case is at its cap: cases will likely stop there."""
        return self.per_case_low >= self.per_case_cap


def typical_tokens() -> Tokens:
    from questionme.review.preview import TYPICAL_TOKENS
    from questionme.schemas import ReviewDepth

    in_lo, in_hi, out_lo, out_hi = TYPICAL_TOKENS[ReviewDepth.DEEP]
    return Tokens(in_lo, in_hi, out_lo, out_hi)


def measured_tokens(runs: Sequence[PlantedRun]) -> Tokens | None:
    """Per-case tokens from the newest run with enough finished cases, or ``None``."""
    from questionme.review.preview import THINKING_PER_CALL

    for run in runs:
        done = [c for c in run.cases if c.status == "done" and c.model_calls > 0]
        if len(done) < MIN_MEASURED:
            continue
        ins = [c.input_tokens + c.cached_input_tokens for c in done]
        outs = [c.output_tokens for c in done]
        calls = [c.model_calls for c in done]
        mid_in, mid_out = statistics.median(ins), statistics.median(outs)
        return Tokens(
            in_low=int(mid_in),
            in_high=int(max(ins)),
            out_low=int(mid_out),
            out_high=int(max(outs) + statistics.median(calls) * THINKING_PER_CALL),
            measured_cases=len(done),
            measured_model=run.setup.model,
        )
    return None


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_UP)


def estimate_run(
    settings: Settings,
    choice: ModelChoice,
    cases: int,
    per_case_cap: Decimal,
    *,
    tokens: Tokens | None = None,
) -> RunEstimate:
    """About what ``cases`` cases cost on ``choice``, each capped at ``per_case_cap``."""
    from questionme.models.base import Usage
    from questionme.models.client import price_table_from

    tok = tokens or typical_tokens()
    cfg = settings.providers.get(choice.provider)
    base_url = str(cfg.base_url) if cfg and cfg.base_url else None
    entry, guess = price_table_from(settings).lookup_or_fallback(
        choice.provider.value, choice.model, base_url=base_url
    )
    low = entry.base.cost(Usage(input_tokens=tok.in_low, output_tokens=tok.out_low))
    high = entry.base.cost(Usage(input_tokens=tok.in_high, output_tokens=tok.out_high))
    low, high = min(Decimal(low), per_case_cap), min(Decimal(high), per_case_cap)
    return RunEstimate(
        model=choice.label,
        cases=cases,
        per_case_low=_money(low),
        per_case_high=_money(high),
        low=_money(low * cases),
        high=_money(high * cases),
        per_case_cap=per_case_cap,
        price_is_guess=guess,
        tokens=tok,
    )
