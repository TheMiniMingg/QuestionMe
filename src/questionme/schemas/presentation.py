"""Question formats: how a question is shown when plain text is not the clearest way.

A :class:`Presentation` rides on a :class:`~questionme.schemas.Question`. It can be an
annotated chart, a table with the problem cells highlighted, a side-by-side comparison, a
timeline, a diagram, a worked example or scenario grid, or a code excerpt with the line
marked. Plain text stays the default: most questions carry no presentation.

The record stores the *resolved* content (every value already looked up by code from a
calculation result or a fetched item, never typed by a model), the sources it came from and
a plain-text ``description`` that says the same thing in words. The format list is open:
``format`` is a slug that names a registered handler in ``questionme.present``, which
validates ``spec`` when the presentation is built. A stored presentation whose handler is
not installed still loads, and every channel can fall back to ``description``.
"""

from __future__ import annotations

from typing import Any, Self

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer, model_validator

from questionme.schemas.common import JSONValue, QMModel, RecordId

#: Formats that ship with QuestionMe. Others can be registered at run time.
BUILTIN_FORMATS: tuple[str, ...] = (
    "chart",
    "table",
    "comparison",
    "timeline",
    "diagram",
    "worked_example",
    "code",
)


class PresentationSource(QMModel):
    """Where shown data came from: a calculation result or a fetched item."""

    ref: str = Field(pattern=r"^(calc|tool):[A-Za-z0-9_.:\-]+$")
    """``calc:<run id>`` of a sandbox run, or ``tool:<call id>`` of a read-only fetch."""
    evidence_id: RecordId | None = None
    """The evidence record that cites the same call, when there is one."""
    title: str | None = Field(default=None, max_length=500)
    """Calculation function or fetched locator, for display."""
    untrusted: bool = True
    """Fetched content is untrusted: shown as quoted data, never followed."""
    ad_hoc: bool = False
    """A calculation the review's own code made, not a tested function: everything shown
    from it is labelled "computed ad hoc"."""

    @model_serializer(mode="wrap")
    def _written(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Leave ``ad_hoc`` out when false, so a question with only tested numbers is written
        as before and an older QuestionMe (strict about unknown fields) still reads it, for
        instance a PR check payload from a newer Action."""
        out = handler(self)
        if not self.ad_hoc:
            out.pop("ad_hoc", None)
        return out


class Presentation(QMModel):
    """A non-text way to show one question, with everything it shows already resolved."""

    format: str = Field(pattern=r"^[a-z][a-z0-9_]{1,39}$")
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=6000)
    """The same content in plain words (written by code), for text-only channels."""
    mark_note: str | None = Field(default=None, max_length=500)
    """What the marker points at, in the model's words (untrusted, screened like the question)."""
    spec: dict[str, JSONValue] = Field(default_factory=dict)
    """Format-specific resolved content, validated by the format's handler when built."""
    spec_version: int = Field(default=1, ge=1)
    sources: list[PresentationSource] = Field(default_factory=list)
    evidence_ids: list[RecordId] = Field(default_factory=list)
    """Evidence it rests on (for a diagram, the evidence its structure was drawn from)."""

    @property
    def ad_hoc(self) -> bool:
        """Whether anything it shows was computed ad hoc (by code the review wrote)."""
        return any(s.ad_hoc for s in self.sources)

    @model_validator(mode="after")
    def _grounded(self) -> Self:
        if not (self.sources or self.evidence_ids):
            raise ValueError("a presentation must cite the data or evidence it shows")
        return self
