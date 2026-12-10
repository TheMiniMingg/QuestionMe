"""Spend limits for one review, enforced in code rather than by instructions to a model.

A :class:`BudgetMeter` counts tool calls, wall-clock seconds and model dollars against the
review's :class:`~questionme.schemas.ReviewBudget`. Every tool call and model call goes
through it, and the call is refused once the budget is spent, so a review cannot overrun
even if a component keeps asking for more.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from decimal import Decimal

from questionme.schemas import BudgetUsage, ReviewBudget


class BudgetExhaustedError(RuntimeError):
    """Raised instead of making a call the review's budget no longer allows."""

    def __init__(self, usage: BudgetUsage, budget: ReviewBudget) -> None:
        self.usage = usage
        self.budget = budget
        super().__init__(
            f"review budget spent: {usage.tool_calls}/{budget.max_tool_calls} tool calls, "
            f"{usage.seconds:.0f}/{budget.max_seconds}s, "
            f"${usage.cost_usd}/${budget.max_cost_usd}"
        )


#: Share of a review's seconds and dollars the loop leaves for writing and screening its
#: questions. Without it, a loop that spends the whole budget investigating ends with
#: unresolved hypotheses and no question about any of them (the ask call is refused).
ASK_RESERVE = Decimal("0.2")

#: Model steps that write and screen questions: the only ones that may spend the share kept
#: for asking. Every other step investigates, and is refused before its worst case could
#: reach into that share (a data-health review on 2026-12-09 spent $4.66 of $5 investigating,
#: past the $4 line between checks, and the ask that needed ~$0.78 was refused: 0 questions).
ASKING_PURPOSES = frozenset({"ask", "sharpen", "self_answer", "clarify"})

#: Provenance of a question written without a model, for a concern the budget left no call
#: to word (``ModelAsker.plain``). Such a question is not rewritten by a model later either:
#: it says it was written without one.
PLAIN_PROVIDER = "questionme"
PLAIN_MODEL = "no-model"


class BudgetMeter:
    """Tracks what one review has spent. Not thread-safe; one meter per running review."""

    def __init__(
        self,
        budget: ReviewBudget,
        *,
        clock: Callable[[], float] = time.monotonic,
        ask_reserve: Decimal = ASK_RESERVE,
    ) -> None:
        self.budget = budget
        self._clock = clock
        self._start = clock()
        self.tool_calls = 0
        self.cost_usd = Decimal(0)
        self.halted: str | None = None
        self.investigation_stopped: str | None = None
        self.ask_reserve = ask_reserve

    def usage(self) -> BudgetUsage:
        return BudgetUsage(
            tool_calls=self.tool_calls,
            seconds=max(0.0, self._clock() - self._start),
            cost_usd=self.cost_usd,
        )

    @property
    def ask_reserve_usd(self) -> Decimal:
        """Dollars of the review's budget kept for writing and screening its questions."""
        return self.budget.max_cost_usd * self.ask_reserve

    @property
    def exhausted(self) -> bool:
        return self.halted is not None or self.usage().exceeds(self.budget)

    def halt(self, reason: str) -> None:
        """Stop all further spending, for a limit outside the review's own budget (a spend
        cap from the user's settings)."""
        self.halted = reason

    def stop_investigating(self, reason: str) -> None:
        """Stop investigating but still allow the calls that write and screen questions
        (the review's own cap refused a call: what is left may still fit a smaller one)."""
        self.investigation_stopped = reason

    def ensure_available(self) -> None:
        """Raise :class:`BudgetExhaustedError` if any limit is already reached."""
        usage = self.usage()
        if self.halted is not None or usage.exceeds(self.budget):
            raise BudgetExhaustedError(usage, self.budget)

    @property
    def loop_exhausted(self) -> bool:
        """True once the loop should stop investigating: the budget is spent, or only the
        share kept for asking (:data:`ASK_RESERVE` of the seconds and dollars) is left."""
        if self.exhausted or self.investigation_stopped is not None:
            return True
        usage = self.usage()
        keep = 1 - self.ask_reserve
        return (
            usage.seconds >= float(self.budget.max_seconds * keep)
            or usage.cost_usd >= self.budget.max_cost_usd * keep
        )

    def ensure_loop_available(self) -> None:
        """Raise :class:`BudgetExhaustedError` once the loop should stop investigating."""
        if self.loop_exhausted:
            raise BudgetExhaustedError(self.usage(), self.budget)

    def ensure_model_available(self) -> None:
        """Raise before a model call the budget no longer allows. A model call is not a
        tool call, so a spent tool-call allowance does not stop the questions being written."""
        usage = self.usage()
        if (
            self.halted is not None
            or usage.seconds >= self.budget.max_seconds
            or usage.cost_usd >= self.budget.max_cost_usd
        ):
            raise BudgetExhaustedError(usage, self.budget)

    def charge_tool_call(self) -> None:
        """Count one tool call, refusing it if the budget is already spent."""
        self.ensure_available()
        self.tool_calls += 1

    def charge_cost(self, cost_usd: Decimal) -> None:
        """Add the cost of a model call that has already happened."""
        self.cost_usd += cost_usd

    def since(self, earlier: BudgetUsage) -> BudgetUsage:
        """What was spent after ``earlier`` was read (for one iteration's record)."""
        now = self.usage()
        return BudgetUsage(
            tool_calls=max(0, now.tool_calls - earlier.tool_calls),
            seconds=max(0.0, now.seconds - earlier.seconds),
            cost_usd=max(Decimal(0), now.cost_usd - earlier.cost_usd),
        )
