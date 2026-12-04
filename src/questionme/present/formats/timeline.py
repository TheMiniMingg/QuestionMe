"""Timeline of dated events from the evidence, with the moments in question marked."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from pydantic import Field

from questionme.i18n import tr
from questionme.present import style
from questionme.present.data import DataSources, PresentationError, rows_around, same_value
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    register,
)

MAX_EVENTS = 24
_DATE_ONLY = re.compile(r"\d{4}-\d{2}-\d{2}")


class TimelineRequest(RequestModel):
    ref: str
    path: str
    """Path to a list of records, one per event."""
    at: str = Field(min_length=1, max_length=60)
    """The field holding each event's date or time (ISO text)."""
    label: str = Field(min_length=1, max_length=60)
    """The field holding each event's name."""
    mark: list[str] = Field(min_length=1, max_length=6)
    """``at`` values of the events the question is about (must be in the data)."""


class TimelineEvent(SpecModel):
    at: str
    label: str
    marked: bool


class TimelineSpec(SpecModel):
    events: list[TimelineEvent]
    total_events: int


def _when(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise PresentationError(f"{value[:40]!r} is not an ISO date or time") from None
    if parsed.tzinfo is not None:  # compare instants, not wall-clock times
        parsed = parsed.astimezone(UTC)
    return parsed.replace(tzinfo=None)


class TimelineHandler(FormatHandler):
    name = "timeline"
    label = "Timeline"
    when = (
        "The order of events matters: data published after a decision used it, an earnings "
        "date inside a holding period, a fill before a signal, a deploy before an incident."
    )
    request_help = (
        '{"ref": ref, "path": path to a list of event records, "at": field with the ISO '
        'date/time, "label": field with the event name, "mark": [at values of the events in '
        "question] (1 to 6)}"
    )
    request_model = TimelineRequest
    spec_model = TimelineSpec

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: TimelineRequest = request
        rows = data.select(req.ref, req.path)
        if not isinstance(rows, list) or not rows:
            raise PresentationError(f"{req.path!r} is not a non-empty list of events")
        events: list[tuple[datetime, TimelineEvent]] = []
        for row in rows:
            if not isinstance(row, Mapping) or req.at not in row or req.label not in row:
                raise PresentationError(f"every event needs {req.at!r} and {req.label!r}")
            at = row[req.at]
            if at is None:
                continue
            at_text = str(at)
            events.append(
                (
                    _when(at_text),
                    TimelineEvent(
                        at=at_text,
                        label=style.short(str(row[req.label]), 80),
                        marked=any(same_value(m, at_text) for m in req.mark),
                    ),
                )
            )
        for m in req.mark:
            if not any(same_value(m, e.at) for _, e in events):
                raise PresentationError(f"no event at {m[:40]!r}")
        events.sort(key=lambda t: t[0])
        ordered = [e for _, e in events]
        if len(ordered) > MAX_EVENTS:
            marked = {i for i, e in enumerate(ordered) if e.marked}
            keep = rows_around(len(ordered), marked, MAX_EVENTS)
            ordered = [ordered[i] for i in keep]
        spec = TimelineSpec(events=ordered, total_events=len(events))
        return Resolved(spec=spec, refs=[data.canonical(req.ref)])

    def describe(self, spec: Any) -> str:
        s: TimelineSpec = spec
        first, last = s.events[0].at, s.events[-1].at
        lines = [
            tr(
                "Timeline of {total} events from {first} to {last} ({shown} shown).",
                total=s.total_events,
                first=first,
                last=last,
                shown=len(s.events),
            )
            if len(s.events) < s.total_events
            else tr(
                "Timeline of {total} events from {first} to {last}.",
                total=s.total_events,
                first=first,
                last=last,
            )
        ]
        lines += [f"{'>> ' if e.marked else '   '}{e.at}  {e.label}" for e in s.events]
        return "\n".join(lines)

    def size(self, spec: Any) -> tuple[float, float]:
        s: TimelineSpec = spec
        return (9.0, max(2.6, 0.9 + 0.28 * len(s.events)))

    def draw(self, spec: Any, fig: Any) -> None:
        s: TimelineSpec = spec
        ax = fig.add_subplot(111)
        style.base_axes(ax)
        ax.grid(False)
        ax.spines["left"].set_visible(False)
        times = [_when(e.at) for e in s.events]
        n = len(s.events)
        ys = list(range(n, 0, -1))
        ax.plot(times, [0] * n, color=style.GRID, linewidth=2, zorder=1)
        # Events in the later half are labelled to their left, so a long label never runs
        # off the right edge (which squeezed the whole axis into a corner).
        middle = times[0] + (times[-1] - times[0]) / 2
        for t, y, e in zip(times, ys, s.events, strict=True):
            color = style.MARK if e.marked else style.SERIES[0]
            ax.vlines(t, 0, y, color=color if e.marked else style.GRID, linewidth=1, zorder=2)
            ax.scatter([t], [0], s=60 if e.marked else 28, color=color, zorder=3)
            left = n > 1 and t > middle
            ax.annotate(
                f"{e.at[:16]}  {style.short(e.label, 50)}",
                xy=(t, y),
                xytext=(-4 if left else 4, 0),
                textcoords="offset points",
                ha="right" if left else "left",
                va="center",
                fontsize=8.5,
                color=style.TEXT,
                fontweight="bold" if e.marked else "normal",
                bbox={"boxstyle": "round,pad=0.2", "fc": style.MARK_FILL, "ec": style.MARK}
                if e.marked
                else None,
            )
        from matplotlib.dates import AutoDateLocator, ConciseDateFormatter, DayLocator

        span_days = (times[-1] - times[0]).days
        locator: Any = AutoDateLocator()
        if all(_DATE_ONLY.fullmatch(e.at) for e in s.events) and span_days < 60:
            # Dates without times: tick whole days, never "12:00" between them.
            locator = DayLocator(interval=max(1, -(-span_days // 7)))
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(ConciseDateFormatter(locator))
        ax.set_yticks([])
        ax.set_ylim(-0.5, n + 1)


register(TimelineHandler())
