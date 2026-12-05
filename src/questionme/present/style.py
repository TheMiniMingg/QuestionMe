"""Shared look for every drawn format (light surface; the HTML page adds a dark theme).

Series take the reference categorical palette in fixed order. The marker (the point,
range, cell or line a question is about) uses one accent that no series uses, always with
a text label, so it never relies on colour alone.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from matplotlib.axes import Axes

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600")
"""Categorical slots 1 to 4, never cycled (charts cap series at four)."""
MARK = "#ec4647"
"""The marker accent: what the question is about."""
MARK_FILL = "#fbebeb"
NEUTRAL_FILL = "#f0efec"
FONT = "DejaVu Sans"
#: Chinese fonts to fall back on for labels DejaVu Sans has no glyphs for (macOS, Windows,
#: Linux), used only when installed. Without one, Chinese labels would draw as empty boxes.
CJK_FONTS = (
    "PingFang SC",
    "Hiragino Sans GB",
    "Heiti SC",
    "STHeiti",
    "Songti SC",
    "Arial Unicode MS",
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "Noto Sans SC",
    "Source Han Sans SC",
    "WenQuanYi Zen Hei",
    "WenQuanYi Micro Hei",
)


def font_families() -> list[str]:
    """``FONT`` and the installed Chinese fallbacks, for ``font.family``."""
    from matplotlib import font_manager

    installed = {f.name for f in font_manager.fontManager.ttflist}
    return [FONT, *(name for name in CJK_FONTS if name in installed)]


MONO_FONT = "DejaVu Sans Mono"


def mono_families() -> list[str]:
    """A monospace font, then the installed Chinese fallbacks: code with a Chinese comment
    or string would otherwise draw its Chinese as empty boxes (``monospace`` alone has no
    fallback)."""
    return [MONO_FONT, *font_families()[1:]]


def base_axes(ax: Axes) -> None:
    """Recessive axes: no top/right spines, light grid, secondary text ink."""
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT_2, labelsize=9, length=0)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def title(fig: Any, text: str) -> None:
    fig.suptitle(text, x=0.01, ha="left", fontsize=12, color=TEXT, fontweight="bold")


#: Point size of a caption, and the height (inches) each of its lines adds to a picture.
CAPTION_SIZE = 9
CAPTION_LINE = 0.18
#: A caption's narrowest line, in columns (a Chinese character takes two).
_CAPTION_MIN_COLUMNS = 24
_CAPTION_TOKENS = re.compile(
    r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]|[^\s\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]+|\s+"
)


def caption_lines(text: str, width_in: float) -> list[str]:
    """``text`` broken into lines that fit a picture ``width_in`` inches wide at the caption
    size: at spaces, or between any two Chinese characters, so a narrow picture (a table of
    one column) never cuts its caption off."""
    from questionme.i18n import width

    # A Latin letter is about 0.55 em wide; a Chinese character a full em (two columns).
    columns = max(_CAPTION_MIN_COLUMNS, int(width_in * 72 / (CAPTION_SIZE * 0.55)))
    lines: list[str] = []
    line = ""
    for token in _CAPTION_TOKENS.findall(text):
        if token.isspace():
            if line:
                line += " "
            continue
        if line and width(line + token) > columns:
            lines.append(line.rstrip())
            line = token
        else:
            line += token
    if line.strip():
        lines.append(line.rstrip())
    return lines


def caption(fig: Any, lines: list[str]) -> None:
    """A note under the picture, such as the "computed ad hoc" label, already broken into
    lines by :func:`caption_lines` (and the picture made taller for them)."""
    fig.supxlabel(
        "\n".join(lines),
        x=0.01,
        ha="left",
        fontsize=CAPTION_SIZE,
        color=TEXT_2,
        fontstyle="italic",
        linespacing=1.3,
    )


def short(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"
