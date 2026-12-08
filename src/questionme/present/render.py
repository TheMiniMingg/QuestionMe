"""Render a question's presentation as text, PNG, SVG or HTML.

Text is always available (the stored description). Pictures need matplotlib and a
registered handler; when either is missing, every channel falls back to the text.
"""

from __future__ import annotations

import io
import logging
import threading
from typing import Any

from questionme.i18n import N_, ZH_CN, current, item_sep, term, tr
from questionme.present.formats import get_handler
from questionme.schemas import Presentation

log = logging.getLogger(__name__)
# A Chinese fallback font with one weight makes matplotlib log "Failed to find font weight"
# for every chart; the text still draws.
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

#: matplotlib's figure machinery is not thread-safe; the MCP server renders from threads.
_LOCK = threading.Lock()
DPI = 144


#: English names that read better than the format's slug ("shown as a code excerpt").
_FORMAT_NAMES = {"code": "code excerpt", "worked_example": "worked example"}


def format_name(fmt: str) -> str:
    """A format as words to read: "code excerpt", "worked example" (Chinese: 代码片段...)."""
    if current() == ZH_CN:
        return term(fmt)
    return _FORMAT_NAMES.get(fmt, fmt.replace("_", " "))


def ad_hoc_caption() -> str:
    """The line under a picture or table whose numbers were computed ad hoc."""
    return tr(
        "Computed ad hoc: these numbers come from code this review wrote, not from a tested "
        "calculation."
    )


def describe(p: Presentation) -> str:
    """Plain-text form: title, the description and where the data came from."""
    lines = [f"[{format_name(p.format)}] {p.title}", p.description]
    if p.ad_hoc:
        lines.insert(1, ad_hoc_caption())
    if p.sources:
        sources = item_sep().join(
            tr(
                N_("{title} ({ref}, quoted from a fetched source)")
                if s.untrusted
                else N_("{title} ({ref}, computed ad hoc)")
                if s.ad_hoc
                else N_("{title} ({ref})"),
                title=s.title or s.ref,
                ref=s.ref,
            )
            for s in p.sources
        )
        lines.append(tr("Data: {sources}", sources=sources))
    elif p.evidence_ids:
        lines.append(tr("Drawn from evidence: {ids}", ids=", ".join(p.evidence_ids)))
    return "\n".join(lines)


def can_draw(p: Presentation) -> bool:
    if get_handler(p.format) is None:
        return False
    try:
        import matplotlib  # noqa: F401
    except ImportError:  # pragma: no cover - matplotlib is a dependency
        return False
    return True


def _figure(p: Presentation, *, titled: bool = True) -> Any:
    from matplotlib.figure import Figure

    from questionme.present import style

    handler = get_handler(p.format)
    assert handler is not None
    spec = handler.parse_spec(p.spec)
    width, height = handler.size(spec)
    # An untitled picture sits on a page that shows the title and the caption as text.
    caption = style.caption_lines(ad_hoc_caption(), width - 0.2) if p.ad_hoc and titled else []
    fig = Figure(
        figsize=(
            width,
            height
            + (0.4 if titled else 0.1)
            + style.CAPTION_LINE * len(caption)
            + (0.1 if caption else 0),
        ),
        dpi=DPI,
        facecolor=style.SURFACE,
        layout="constrained",
    )
    handler.draw(spec, fig)
    if titled:
        style.title(fig, style.short(p.title, 90))
    if caption:
        style.caption(fig, caption)
    return fig


def _save(p: Presentation, fmt: str, *, titled: bool = True) -> bytes | None:
    if not can_draw(p):
        return None
    import matplotlib as mpl
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    from questionme.present import style

    try:
        with (
            _LOCK,
            mpl.rc_context(
                {
                    "text.parse_math": False,
                    "font.family": style.font_families(),
                    "svg.fonttype": "none",
                    "svg.hashsalt": "questionme",
                    "path.simplify": True,
                }
            ),
        ):
            fig = _figure(p, titled=titled)
            FigureCanvasAgg(fig)
            buf = io.BytesIO()
            fig.savefig(buf, format=fmt, facecolor=fig.get_facecolor(), metadata=_metadata(fmt))
            return buf.getvalue()
    except Exception:  # a picture that cannot be drawn falls back to text
        log.warning("could not draw %s presentation", p.format, exc_info=True)
        return None


def _metadata(fmt: str) -> dict[str, Any]:
    # Fixed metadata keeps output byte-stable (no creation dates or software versions).
    if fmt == "svg":
        return {"Date": None, "Creator": None}
    if fmt == "png":
        return {"Software": None}
    return {}


def png(p: Presentation, *, titled: bool = True) -> bytes | None:
    """PNG bytes, or ``None`` when it cannot be drawn (``titled=False``: without its title,
    for a page that shows it as a heading)."""
    return _save(p, "png", titled=titled)


def svg(p: Presentation, *, titled: bool = True) -> str | None:
    """SVG text (fonts as text, no scripts), or ``None`` when it cannot be drawn.

    ``titled=False`` leaves the title out of the picture, for pages that already show it
    as a heading right above it.
    """
    raw = _save(p, "svg", titled=titled)
    return raw.decode("utf-8") if raw is not None else None


def native_html(p: Presentation) -> str | None:
    """The handler's own HTML (tables, code), escaped, or ``None``."""
    handler = get_handler(p.format)
    if handler is None:
        return None
    try:
        return handler.html(handler.parse_spec(p.spec))
    except ValueError:
        return None
