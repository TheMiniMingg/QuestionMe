"""The format registry: one handler per way of showing a question.

A handler turns the model's *request* (refs, paths and what to mark; never values) into a
resolved *spec* by looking everything up in :class:`~questionme.present.data.DataSources`,
describes the spec in plain words, draws it with matplotlib and, where a native HTML form
reads better (tables, code), writes that too.

To add a format, subclass :class:`FormatHandler`, give it a ``name``, ``request_model`` and
``spec_model``, and call :func:`register`. The ask step offers every registered format to
the model; stored questions whose format is not registered still show their description.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, ClassVar

from pydantic import BaseModel, ConfigDict

from questionme.present.data import DataSources, PresentationError

if TYPE_CHECKING:
    from matplotlib.figure import Figure


class RequestModel(BaseModel):
    """Base for what the model sends: lenient about extra keys, strict about types."""

    model_config = ConfigDict(extra="ignore")


class SpecModel(BaseModel):
    """Base for resolved specs: exactly the stored shape."""

    model_config = ConfigDict(extra="forbid")


class Resolved(BaseModel):
    """What :meth:`FormatHandler.resolve` returns."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    spec: SpecModel
    refs: list[str]
    """Data refs it read (``calc:``/``tool:``), each cited as a source."""
    evidence_ids: list[str] = []
    """Evidence it rests on without reading data (diagrams)."""


class FormatHandler(ABC):
    name: ClassVar[str]
    label: ClassVar[str]
    when: ClassVar[str]
    """When this format helps, for the model choosing one."""
    request_help: ClassVar[str]
    """How to fill the request, for the model."""
    request_model: ClassVar[type[RequestModel]]
    spec_model: ClassVar[type[SpecModel]]
    figsize: ClassVar[tuple[float, float]] = (8.0, 4.2)

    @abstractmethod
    def resolve(self, request: Any, data: DataSources) -> Resolved:
        """Look up every value; raise :class:`PresentationError` if anything is missing."""

    @abstractmethod
    def describe(self, spec: Any) -> str:
        """The spec in plain words (what it shows and what is marked)."""

    @abstractmethod
    def draw(self, spec: Any, fig: Figure) -> None:
        """Draw the spec on an empty matplotlib figure."""

    def html(self, spec: Any) -> str | None:
        """Native HTML for the spec (escaped), or ``None`` to embed the drawn SVG."""
        return None

    def model_texts(self, spec: Any) -> list[str]:
        """Text in the spec that the model wrote (labels), for the quality gates."""
        return []

    def size(self, spec: Any) -> tuple[float, float]:
        return self.figsize

    # -- helpers ------------------------------------------------------------------------

    def parse_request(self, raw: Any) -> RequestModel:
        try:
            return self.request_model.model_validate(raw)
        except ValueError as exc:
            raise PresentationError(f"{self.name} request is malformed: {exc}") from None

    def parse_spec(self, raw: Any) -> SpecModel:
        return self.spec_model.model_validate(raw)


_REGISTRY: dict[str, FormatHandler] = {}


#: Cells longer than this may wrap; shorter ones (numbers, dates, names) stay on one line.
WRAP_AFTER = 24


def wrap(text: str, *classes: str) -> str:
    """A table cell's class attribute: ``classes`` plus ``w`` when ``text`` is long enough
    to wrap, or nothing. Other cells stay on one line, so on a narrow screen a table scrolls
    sideways instead of breaking "2026-11-05" or 成交价 apart."""
    names = [c for c in classes if c] + (["w"] if len(text) > WRAP_AFTER else [])
    return f' class="{" ".join(names)}"' if names else ""


def register(handler: FormatHandler) -> FormatHandler:
    """Add (or replace) a format handler."""
    _REGISTRY[handler.name] = handler
    return handler


def unregister(name: str) -> None:
    _REGISTRY.pop(name, None)


def get_handler(name: str) -> FormatHandler | None:
    return _REGISTRY.get(name)


def handlers() -> list[FormatHandler]:
    return list(_REGISTRY.values())
