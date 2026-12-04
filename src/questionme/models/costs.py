"""Spend summaries from the cost records (read-only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from questionme.store import Store

_MICROS = Decimal(1_000_000)


@dataclass(frozen=True)
class SpendLine:
    provider: str
    model: str
    calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal
    estimated_calls: int


def spend_by_model(
    store: Store,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
    review_id: str | None = None,
) -> list[SpendLine]:
    """Calls, tokens and dollars per provider and exact model, most expensive first."""
    lines: dict[tuple[str, str], list[int | Decimal]] = {}
    records = (
        store.cost_records.find(review_id=review_id)
        if review_id is not None
        else store.cost_records.find()
    )
    for record in records:
        if since is not None and record.created_at < since.astimezone(UTC):
            continue
        if until is not None and record.created_at >= until.astimezone(UTC):
            continue
        key = (record.provider, record.model)
        acc = lines.setdefault(key, [0, 0, 0, Decimal(0), 0])
        acc[0] += 1
        acc[1] += record.input_tokens + record.cached_input_tokens + record.cache_write_input_tokens
        acc[2] += record.output_tokens
        acc[3] += record.cost_usd
        acc[4] += int(record.cost_is_estimate)
    out = [
        SpendLine(p, m, int(a[0]), int(a[1]), int(a[2]), Decimal(a[3]), int(a[4]))
        for (p, m), a in lines.items()
    ]
    return sorted(out, key=lambda line: (-line.cost_usd, line.provider, line.model))


@dataclass(frozen=True)
class PurposeLine:
    purpose: str
    calls: int
    cost_usd: Decimal


def spend_by_purpose(
    store: Store,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
    review_id: str | None = None,
) -> dict[str, PurposeLine]:
    """Calls and dollars per step (``ask``, ``investigate``, ``exam``...), most expensive
    first. Exam calls are grouped under ``exam``."""
    acc: dict[str, list[int | Decimal]] = {}
    records = (
        store.cost_records.find(review_id=review_id)
        if review_id is not None
        else store.cost_records.find()
    )
    for record in records:
        if since is not None and record.created_at < since.astimezone(UTC):
            continue
        if until is not None and record.created_at >= until.astimezone(UTC):
            continue
        purpose = record.purpose.split(":", 1)[0]
        a = acc.setdefault(purpose, [0, Decimal(0)])
        a[0] += 1
        a[1] += record.cost_usd
    lines = [PurposeLine(p, int(a[0]), Decimal(a[1])) for p, a in acc.items()]
    lines.sort(key=lambda line: (-line.cost_usd, line.purpose))
    return {line.purpose: line for line in lines}


def total(lines: list[SpendLine]) -> Decimal:
    return sum((line.cost_usd for line in lines), Decimal(0))
