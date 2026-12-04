"""Turn the model's presentation request into a :class:`~questionme.schemas.Presentation`.

The model chooses a format and names data by ref and path. Code looks up every value,
checks every marker against the data, writes the plain-text description and records the
sources. Anything that does not resolve is refused with a reason, and the question is shown
as plain text instead.
"""

from __future__ import annotations

import contextlib
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from questionme.i18n import tr
from questionme.models.structured import decode_json_text
from questionme.present.data import DataSources, PresentationError
from questionme.present.formats import get_handler, handlers
from questionme.review.untrusted import clean
from questionme.schemas import JSONValue, Presentation


class PresentationOut(BaseModel):
    """What the ask step's model returns for one question (refs and paths, never values)."""

    model_config = ConfigDict(extra="ignore")

    format: str = "text"
    title: str = ""
    mark_note: str = ""
    """What the marker points at, in a few words."""
    request: JSONValue = Field(default_factory=dict)
    """Checked by the format's handler, so a malformed request drops only this presentation.
    Providers that cannot take a free-form object in structured output (Anthropic) ask for
    it as JSON text, which is decoded here."""

    @field_validator("request", mode="before")
    @classmethod
    def _decode_json_text(cls, v: Any) -> Any:
        return decode_json_text(v)

    @field_validator("format", "title", "mark_note", mode="before")
    @classmethod
    def _text(cls, v: Any) -> str:
        # Lenient on purpose: a bad presentation must never fail the whole ask step.
        return "" if v is None else str(v)[:2000]


def build_presentation(out: PresentationOut, data: DataSources) -> Presentation:
    """Resolve ``out`` against the review's data; raises :class:`PresentationError`.

    Every failure becomes a :class:`PresentationError`, so a caller can always fall back to
    the plain-text question.
    """
    try:
        return _build(out, data)
    except PresentationError:
        raise
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
        raise PresentationError(
            f"{out.format} could not be built: {type(exc).__name__}: {exc}"
        ) from None


def _build(out: PresentationOut, data: DataSources) -> Presentation:
    if out.format in ("", "text"):
        raise PresentationError("plain text needs no presentation")
    handler = get_handler(out.format)
    if handler is None:
        raise PresentationError(f"unknown format {out.format!r}")
    request = handler.parse_request(out.request)
    resolved = handler.resolve(request, data)
    spec_json: dict[str, Any] = resolved.spec.model_dump(mode="json")
    handler.parse_spec(spec_json)  # what is stored must load again
    title = clean(out.title, 200).strip() or handler.label
    mark_note = clean(out.mark_note, 500).strip() or None
    description = handler.describe(resolved.spec)
    if mark_note:
        description = f"{description}\n" + tr("What the marker shows: {note}", note=mark_note)
    sources = [data.source(ref) for ref in resolved.refs]
    evidence_ids = list(
        dict.fromkeys([*(s.evidence_id for s in sources if s.evidence_id), *resolved.evidence_ids])
    )
    return Presentation(
        format=handler.name,
        title=title,
        description=description[:6000],
        mark_note=mark_note,
        spec=spec_json,
        sources=sources,
        evidence_ids=evidence_ids,
    )


def model_texts(presentation: Presentation) -> list[str]:
    """Every model-written string in a presentation (title, mark note, labels)."""
    texts = [presentation.title, presentation.mark_note or ""]
    handler = get_handler(presentation.format)
    if handler is not None:
        with contextlib.suppress(ValueError):
            texts += handler.model_texts(handler.parse_spec(presentation.spec))
    return [t for t in texts if t]


def data_text(presentation: Presentation) -> str:
    """The code-written description of the data shown (without the model's mark note)."""
    handler = get_handler(presentation.format)
    if handler is not None:
        try:
            return handler.describe(handler.parse_spec(presentation.spec))
        except ValueError:
            pass
    return presentation.description


def spec_strings(presentation: Presentation) -> list[str]:
    """Every string in the presentation's resolved data (cells, labels, code lines)."""
    found: list[str] = []

    def walk(value: object) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)

    walk(presentation.spec)
    return found


def formats_prompt() -> str:
    """The format menu shown to the model in the ask step."""
    lines = [
        "Question formats. Plain text is the default and is right for most questions. Add a "
        '"presentation" only when seeing the data makes the problem quicker to grasp than '
        "words: the question is about a specific point, stretch, row, cell, moment, link or "
        "line, or the evidence is too dense to describe. Never more than one per question.",
        "A presentation names data, it never contains values: give a ref (a calc:<run id> or "
        "tool:<call id> listed under 'Data you can show', or an evidence id) and a path into "
        'it, such as "outputs.equity_curve" or "data.history[*].close". Code looks up every '
        "value and checks every mark; anything that does not exist is dropped. Labels and "
        "the mark_note are a few plain words, with no numbers.",
        'Shape: "presentation": {"format": name, "title": short title, "mark_note": what the '
        'marker points at, "request": {...}}',
        "Where it points: when the question is about one part of something you read (a line, "
        'a function, a setting, a row), add "points_at": [{"ref": "tool:<call id>", "quote": '
        "the line or lines it is about, copied exactly}] (at most 3; leave out quote to point "
        "at the whole read). This works with or without a presentation. Code finds the lines "
        "by their text and links them; a quote it cannot find, or finds in several places, is "
        "dropped.",
        "Formats:",
    ]
    for h in handlers():
        lines.append(f'- "{h.name}" ({h.label}): {h.when} Request: {h.request_help}')
    return "\n".join(lines)


__all__ = [
    "PresentationError",
    "PresentationOut",
    "build_presentation",
    "data_text",
    "formats_prompt",
    "model_texts",
    "spec_strings",
]
