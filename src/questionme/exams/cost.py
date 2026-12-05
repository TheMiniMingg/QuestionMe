"""What taking exams will cost, said before anything is spent.

The estimate uses token counts measured on a real run: Claude Opus 5.5 took all 435 questions
on QuestionMe 0.2.0 for $24.85. The prompts are about 920 tokens each (scenario, data and
answer format), so about 400,000 tokens were read; the rest of the bill is about 2,700 tokens
written per question. Almost all of that is the model's thinking, which Opus 5.5 cannot turn
off and which is billed as output. A model that thinks less (or more) costs less (or more)
than this says, so it is shown as "about".

Exams cost nothing for a model whose results ship with QuestionMe
(:mod:`questionme.exams.published`): those questions are never asked.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

__all__ = ["EXAM_TOKENS_IN", "EXAM_TOKENS_OUT", "dollars", "exam_estimate", "price_of"]

#: Tokens one exam question reads, on average (prompt, data and answer format).
EXAM_TOKENS_IN = Decimal(920)
#: Tokens one exam question writes, on average, thinking included (measured, see above).
EXAM_TOKENS_OUT = Decimal(2_700)
_MTOK = Decimal(1_000_000)


def price_of(settings: Any, choice: Any) -> Any | None:
    """The base :class:`~questionme.models.base.Pricing` of ``choice`` (None: no price
    known). Exam questions are far below every long-context price tier."""
    from questionme.models.client import price_table_from

    base_url = settings.provider_config(choice.provider).base_url
    entry = price_table_from(settings).lookup(
        choice.provider.value, choice.model, base_url=None if base_url is None else str(base_url)
    )
    return None if entry is None else entry.base


def exam_estimate(settings: Any, plan: list[tuple[Any, int]]) -> Decimal | None:
    """About what each model answering its number of questions costs, in US dollars: ``plan``
    is ``(model choice, questions)`` pairs. None when a model's price is not known (an
    estimate that leaves one model out would read as the whole cost)."""
    total = Decimal(0)
    for choice, questions in plan:
        if not questions:
            continue
        rate = price_of(settings, choice)
        if rate is None:
            return None
        total += (
            EXAM_TOKENS_IN * rate.input_per_mtok + EXAM_TOKENS_OUT * rate.output_per_mtok
        ) * questions
    return total / _MTOK


def dollars(amount: Decimal) -> str:
    """``amount`` the way an estimate is shown: cents below $10, whole dollars above."""
    if amount >= 10:
        return f"{amount:.0f}"
    return f"{amount:.2f}"
