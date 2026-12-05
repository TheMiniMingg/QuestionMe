"""Shared look for every drawn format (light surface; the HTML page adds a dark theme).

Series take the reference categorical palette in fixed order. The marker (the point,
range, cell or line a question is about) uses one accent that no series uses, always with
a text label, so it never relies on colour alone.
"""

from __future__ import annotations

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


def caption(fig: Any, text: str) -> None:
    """A note under the picture, such as the "computed ad hoc" label."""
    fig.supxlabel(text, x=0.01, ha="left", fontsize=9, color=TEXT_2, fontstyle="italic")


def short(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"
