"""What a review is about to do, shown before it runs (Roadmap v3 operator controls: "Preview:
scope, tools and estimated cost before an on-demand run", on by default).

``questionme review`` shows it and asks before starting (``--yes`` skips the question once,
``review.preview = false`` in settings always); ``review_target`` in Claude returns it with
the review id, and ``preview_only`` returns it without starting anything. Scheduled reviews
have no preview: the spend caps limit them.

The cost is an estimate. With three or more finished reviews of the same depth it is the
spread of what they actually cost; before that it is the typical token use of a review
(:data:`TYPICAL_TOKENS`) at the review model's price. Either way the review can never spend
more than its cap, which is shown beside it.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import ROUND_UP, Decimal
from typing import TYPE_CHECKING, Any

from questionme.i18n import item_sep, list_sep, term, tr
from questionme.schemas import (
    DEPTH_QUESTION_RANGE,
    Domain,
    ReviewDepth,
    ReviewScope,
    ReviewStatus,
    Target,
)

if TYPE_CHECKING:
    from questionme.config.settings import Settings
    from questionme.store import Store

#: Model calls one review makes (low, high). A replay of a review of a trading research
#: site with every pack (2026-12-04) made 73 calls and read about 470,000 tokens.
REVIEW_CALLS = (40, 80)
#: Tokens each call writes as thinking before its answer, on average: measured on Claude
#: Opus 5.5's exam run, which cannot turn thinking off (exams/cost.py). The replay above had
#: a person answering each step, so its 10,000 to 30,000 written tokens hold no thinking.
THINKING_PER_CALL = 2_700
#: Typical tokens one review reads and writes: (in low, in high, out low, out high), the
#: range in docs/costs.md: the answers the replay measured plus each call's thinking. Depth
#: only changes how many questions are shown (review/attention.py), not what the review
#: reads or asks a model, so every depth has the same range.
_TYPICAL = (
    150_000,
    500_000,
    10_000 + REVIEW_CALLS[0] * THINKING_PER_CALL,
    30_000 + REVIEW_CALLS[1] * THINKING_PER_CALL,
)
TYPICAL_TOKENS: dict[ReviewDepth, tuple[int, int, int, int]] = dict.fromkeys(ReviewDepth, _TYPICAL)
#: Finished reviews of the same depth needed before their real costs replace the estimate.
MIN_HISTORY = 3
HISTORY = 20
CENT = Decimal("0.01")


@dataclass
class Preview:
    """One review's preview. Plain data, so the CLI and the MCP server show the same thing."""

    target_name: str
    locator: str
    depth: ReviewDepth
    questions: tuple[int, int]
    scope: ReviewScope
    topics_on: list[Domain]
    topics_waiting: int
    """Topics this review could inspect once the model passes their exams."""
    reads: list[str]
    sends_to: list[str]
    models: list[str]
    cost_low: Decimal
    cost_high: Decimal
    cost_basis: str
    cap: Decimal
    month_spent: Decimal | None = None
    month_cap: Decimal | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def reaches_cap(self) -> bool:
        """Even the low estimate is at the cap: the review will likely stop there."""
        return self.cap > 0 and self.cost_low >= self.cap

    def as_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "target": self.target_name,
            "locator": self.locator,
            "depth": self.depth.value,
            "questions": f"{self.questions[0]}-{self.questions[1]}",
            "topics_switched_on": [d.value for d in self.topics_on],
            "topics_waiting_for_exams": self.topics_waiting,
            "reads": self.reads,
            "sends_content_to": self.sends_to,
            "models": self.models,
            "estimated_cost_usd": f"{self.cost_low}-{self.cost_high}",
            "estimate_basis": self.cost_basis,
            "review_cap_usd": str(self.cap),
            "likely_stops_at_cap": self.reaches_cap,
        }
        if not self.scope.empty:
            out["scope"] = self.scope.model_dump(mode="json", exclude_defaults=True)
        if self.month_cap is not None and self.month_spent is not None:
            out["month_spent_usd"] = str(self.month_spent)
            out["month_cap_usd"] = str(self.month_cap)
        if self.notes:
            out["notes"] = self.notes
        return out

    def lines(self) -> list[str]:
        """The preview as text, one item per line (in the interface language)."""
        out = [
            tr("About to review {name} ({locator})", name=self.target_name, locator=self.locator),
            "  "
            + tr(
                "depth: {depth}, {low} to {high} questions",
                depth=term(self.depth),
                low=self.questions[0],
                high=self.questions[1],
            ),
        ]
        if self.topics_on:
            topics = tr(
                "topics it may question: {count} whose exams your model passed",
                count=len(self.topics_on),
            )
        else:
            topics = tr("topics it may question: none yet (no exam passed)")
        if self.topics_waiting:
            topics += tr(
                "; {count} more once their exams are passed (`questionme exams run`)",
                count=self.topics_waiting,
            )
        out.append("  " + topics)
        scope = self.scope
        if scope.domains:
            out.append(
                "  "
                + tr(
                    "only these topics: {topics}",
                    topics=list_sep().join(term(d) for d in scope.domains),
                )
            )
        if scope.skip_domains:
            out.append(
                "  "
                + tr(
                    "leaves out: {topics}",
                    topics=list_sep().join(term(d) for d in scope.skip_domains),
                )
            )
        if scope.paths:
            out.append("  " + tr("only files matching: {patterns}", patterns=" ".join(scope.paths)))
        if scope.skip_paths:
            out.append(
                "  "
                + tr("never reads files matching: {patterns}", patterns=" ".join(scope.skip_paths))
            )
        out.append("  " + tr("reads: {sources}", sources=item_sep().join(self.reads)))
        if self.sends_to:
            out.append(
                "  "
                + tr(
                    "looks things up at: {hosts}",
                    hosts=list_sep().join(self.sends_to),
                )
            )
        out.append("  " + tr("model: {models}", models=list_sep().join(self.models)))
        if self.reaches_cap:
            cost = tr(
                "estimated cost: more than this review's ${cap} cap ({basis}), so it will "
                "likely stop at ${cap} with some concerns left unchecked",
                basis=self.cost_basis,
                cap=self.cap,
            )
        else:
            cost = tr(
                "estimated cost: ${low} to ${high} ({basis}); this review stops at ${cap}",
                low=self.cost_low,
                high=self.cost_high,
                basis=self.cost_basis,
                cap=self.cap,
            )
        if self.month_cap is not None and self.month_spent is not None:
            cost += tr(
                "; ${spent} of ${cap} spent this month",
                spent=self.month_spent,
                cap=self.month_cap,
            )
        out.append("  " + cost)
        out += ["  " + n for n in self.notes]
        return out


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_UP)


def _history(store: Store, depth: ReviewDepth) -> list[Decimal]:
    rows = store.reviews.find(
        status=ReviewStatus.DONE.value, order_by="created_at", descending=True, limit=200
    )
    costs = [
        r.budget_used.cost_usd
        for r in rows
        if r.depth is depth
        and r.budget_used.cost_usd > 0
        and r.requested_by.kind.value in ("user", "assistant")  # started by someone
    ]
    return costs[:HISTORY]


def estimate(
    store: Store, settings: Settings, depth: ReviewDepth, cap: Decimal
) -> tuple[Decimal, Decimal, str]:
    """``(low, high, basis)`` in dollars for one review, never above ``cap``."""
    from questionme.models.base import Usage
    from questionme.models.client import price_table_from

    past = _history(store, depth)
    if len(past) >= MIN_HISTORY:
        low, high = min(past), max(past)
        mid = Decimal(statistics.median(past))
        basis = tr(
            "your last {count} reviews of this depth, about ${median} each",
            count=len(past),
            median=_money(mid),
        )
        return _money(min(low, cap)), _money(min(high, cap)), basis
    table = price_table_from(settings)
    in_lo, in_hi, out_lo, out_hi = TYPICAL_TOKENS[depth]
    lows: list[Decimal] = []
    highs: list[Decimal] = []
    estimated = False
    for choice in settings.review_models():
        cfg = settings.providers.get(choice.provider)
        entry, guess = table.lookup_or_fallback(
            choice.provider.value, choice.model, base_url=cfg.base_url if cfg else None
        )
        estimated = estimated or guess
        lows.append(entry.base.cost(Usage(input_tokens=in_lo, output_tokens=out_lo)))
        highs.append(entry.base.cost(Usage(input_tokens=in_hi, output_tokens=out_hi)))
    low = min(lows) if lows else Decimal(0)
    high = max(highs) if highs else Decimal(0)
    basis = (
        tr("typical use for a review, at a guessed price for an unknown model")
        if estimated
        else tr("typical use for a review at your model's price")
    )
    return _money(min(low, cap)), _money(min(high, cap)), basis


def _month_spent(store: Store) -> Decimal:
    from questionme.models.costs import spend_by_model, total

    now = datetime.now(UTC)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return _money(total(spend_by_model(store, since=start)))


def _reads(settings: Settings, target: Target) -> tuple[list[str], list[str]]:
    from questionme.connectors.registry import build_registry

    reads: list[str] = []
    hosts: list[str] = []
    try:
        registry = build_registry(settings.connector_settings())
    except Exception:  # a broken connector setting is reported by the review itself
        registry = None
    if registry is not None:
        if registry.can_read(target.locator):
            reads.append(
                tr("the target through {name}", name=registry.for_locator(target.locator).name)
            )
        else:
            reads.append(tr("only what you typed (no connector may read the target)"))
        others = [c.name for c in registry.connectors if not c.can_read(target.locator)]
        if others:
            reads.append(tr("also allowed: {names}", names=", ".join(others)))
        hosts += registry.hosts_contacted()
    try:
        from questionme.connectors.free_data import free_data_connectors

        free = free_data_connectors(settings)
    except Exception:
        free = []
    if free:
        reads.append(tr("free public data: {names}", names=", ".join(c.name for c in free)))
        hosts += [h for c in free for h in c.info().sends_content_to]
    calc = tr("tested calculations in the sandbox")
    if settings.sandbox.model_code:
        calc = tr(
            "tested calculations, and short calculations of its own when none fits (labelled "
            "computed ad hoc), in the sandbox"
        )
    reads.append(calc)
    return reads, sorted(set(hosts))


def NO_TOPICS_NOTE() -> str:  # a function: read in the language of the moment
    """Why a review would ask nothing about its subject: no exam is passed yet."""
    return tr(
        "No topic's exam is passed for your model yet, so this review can only ask about "
        "context it is missing, not about the math and logic in your work. The exams check "
        "once that your model gets each topic right: take them first (`questionme exams run`, "
        "or Settings in the Mac app)."
    )


def topics_standing(
    store: Store, settings: Settings, scope: ReviewScope | None = None
) -> tuple[list[Domain], list[Domain]]:
    """The topics (domains) a review may question now, because every model it uses passed
    their exams, and the ones still waiting for an exam, within ``scope`` and the settings'
    own scope."""
    from questionme.exams.standing import builtin_exams, on_for_all

    merged = (scope or ReviewScope()).merged(settings.review.scope())
    models = [(c.provider.value, c.model) for c in settings.review_models()]
    exams = builtin_exams()
    passed = on_for_all(store, models, exams, settings) if models else set()
    in_scope = [d for d in exams if d not in merged.skip_domains]
    if merged.domains:
        in_scope = [d for d in in_scope if d in merged.domains]
    return [d for d in in_scope if d in passed], [d for d in in_scope if d not in passed]


def no_topics_note(
    store: Store, settings: Settings, scope: ReviewScope | None = None
) -> str | None:
    """:func:`NO_TOPICS_NOTE` when a review would question no topic because no exam is
    passed yet for a real model (the mock provider takes no exams), else ``None``."""
    if settings.default_model is None or not any(
        c.provider.value != "mock" for c in settings.review_models()
    ):
        return None
    on, waiting = topics_standing(store, settings, scope)
    return NO_TOPICS_NOTE() if not on and waiting else None


def build_preview(
    store: Store,
    settings: Settings,
    target: Target,
    *,
    depth: ReviewDepth,
    max_questions: int | None,
    scope: ReviewScope,
    review_cap: Decimal | None = None,
) -> Preview:
    """What a review of ``target`` would do now, from the settings and the store (no model
    call, no connector read)."""
    merged = scope.merged(settings.review.scope())
    models = [(c.provider.value, c.model) for c in settings.review_models()]
    on, waiting = topics_standing(store, settings, scope)
    low_q, high_q = DEPTH_QUESTION_RANGE[depth]
    if max_questions is not None:
        high_q = max_questions
        low_q = min(low_q, max_questions)
    cap = review_cap if review_cap is not None else settings.spend.per_review_usd
    month_cap = settings.spend.monthly_usd
    if month_cap is not None:
        month_spent = _month_spent(store)
        cap = min(cap, max(month_cap - month_spent, Decimal(0)))
    else:
        month_spent = None
    low, high, basis = estimate(store, settings, depth, cap)
    reads, hosts = _reads(settings, target)
    notes: list[str] = []
    if month_cap is not None and cap <= 0:
        notes.append(tr("This month's spend cap is used up, so the review would stop at once."))
    if not on and waiting and any(p != "mock" for p, _ in models):
        notes.append(NO_TOPICS_NOTE())
    return Preview(
        target_name=target.short_name,
        locator=target.locator,
        depth=depth,
        questions=(low_q, high_q),
        scope=merged,
        topics_on=on,
        topics_waiting=len(waiting),
        reads=reads,
        sends_to=hosts,
        models=[f"{p} {m}" for p, m in models],
        cost_low=low,
        cost_high=high,
        cost_basis=basis,
        cap=_money(cap),
        month_spent=month_spent,
        month_cap=month_cap,
        notes=notes,
    )
