"""The page look from display settings: colours, fonts, text size, spacing and width.

Every page (the local web page, a saved question or review page) gets its look from
:func:`page_css` and :func:`root_attrs`. The web page's Settings form previews choices
live with :func:`preview_css`: plain CSS ``:has()`` rules that follow which option is
checked, so the page still runs no scripts.
"""

from __future__ import annotations

from questionme.config.display import (
    FONT_SIZES,
    LINE_HEIGHTS,
    Density,
    DisplaySettings,
    FontChoice,
    PageWidth,
    Theme,
)

# Chinese fonts, in the order a computer is likely to have them: macOS, Windows, Linux.
CJK_SANS = (
    '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", '
    '"Noto Sans SC", "Source Han Sans SC", "WenQuanYi Micro Hei"'
)
CJK_SERIF = (
    '"Songti SC", "STSong", "Noto Serif CJK SC", "Noto Serif SC", "Source Han Serif SC", "SimSun"'
)
EMOJI = '"Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji"'

FONT_STACKS: dict[FontChoice, str] = {
    FontChoice.SYSTEM: (
        '-apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Helvetica, Arial, '
        f"{CJK_SANS}, sans-serif, {EMOJI}"
    ),
    FontChoice.SERIF: (
        '"Iowan Old Style", Charter, Georgia, Cambria, "Times New Roman", '
        f"{CJK_SERIF}, serif, {EMOJI}"
    ),
    FontChoice.ROUNDED: (
        'ui-rounded, "SF Pro Rounded", "Arial Rounded MT Bold", Nunito, "Yuanti SC", '
        f"{CJK_SANS}, sans-serif, {EMOJI}"
    ),
    FontChoice.LEGIBLE: (
        f'"Atkinson Hyperlegible", Verdana, Tahoma, "Segoe UI", {CJK_SANS}, sans-serif, {EMOJI}'
    ),
    FontChoice.MONO: (
        'ui-monospace, "SF Mono", Menlo, "Cascadia Mono", Consolas, "DejaVu Sans Mono", '
        f"{CJK_SANS}, monospace, {EMOJI}"
    ),
}
MONO_STACK = f'ui-monospace, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", {CJK_SANS}, monospace'

WIDTHS: dict[PageWidth, str] = {
    PageWidth.NARROW: "680px",
    PageWidth.NORMAL: "920px",
    PageWidth.WIDE: "1200px",
    PageWidth.FULL: "none",
}
#: (space between cards, padding inside a card)
DENSITY: dict[Density, tuple[str, str]] = {
    Density.COMFORTABLE: ("16px", "16px"),
    Density.COMPACT: ("8px", "10px"),
}
#: How much of the text colour goes into secondary text and lines: (normal, high contrast)
TEXT2_MIX = ("64%", "86%")
LINE_MIX = ("11%", "42%")

LIGHT = (
    "color-scheme: light; --bg:#f7f7f5; --card:#ffffff; --text:#191919; --mark:#ec4647; "
    "--markbg:#fbebeb; --chip:#f0efec; --add:#e5f4e4; --del:#fbebeb; --accent:#257de0;"
)
DARK = (
    "color-scheme: dark; --bg:#141414; --card:#1f1f1f; --text:#efefef; --mark:#eb6263; "
    "--markbg:#3a2222; --chip:#2a2a2a; --add:#1f3322; --del:#3a2222; --accent:#6aa8ef;"
)


def font_stack(display: DisplaySettings) -> str:
    if display.font is FontChoice.CUSTOM and display.custom_font:
        # The name is checked on save (letters, digits, spaces and . - + & ' only).
        return f'"{display.custom_font}", {FONT_STACKS[FontChoice.SYSTEM]}'
    return FONT_STACKS.get(display.font, FONT_STACKS[FontChoice.SYSTEM])


def _size_vars(display: DisplaySettings) -> str:
    gap, pad = DENSITY[display.density]
    return (
        f"--fs:{display.font_size}px; --lh:{display.line_height}; --font:{font_stack(display)}; "
        f"--maxw:{WIDTHS[display.width]}; --gap:{gap}; --pad:{pad}; --mono:{MONO_STACK};"
    )


def page_css(display: DisplaySettings) -> str:
    """Colour themes and the saved size, font, spacing and width, as CSS variables."""
    return (
        f":root {{ {LIGHT} {_size_vars(display)} --t2:{TEXT2_MIX[0]}; --ln:{LINE_MIX[0]};\n"
        "  --text2: color-mix(in srgb, var(--text) var(--t2), var(--card));\n"
        "  --line: color-mix(in srgb, var(--text) var(--ln), var(--card)); }\n"
        "@media (prefers-color-scheme: dark) { "
        f':root:not([data-theme="light"]) {{ {DARK} }} }}\n'
        f':root[data-theme="dark"] {{ {DARK} }}\n'
        f':root[data-contrast="high"] {{ --t2:{TEXT2_MIX[1]}; --ln:{LINE_MIX[1]}; }}\n'
    )


def root_attrs(display: DisplaySettings, lang: str) -> str:
    """Attributes for ``<html>``: language, a fixed theme, high contrast."""
    attrs = [f'lang="{lang}"']
    if display.theme is not Theme.SYSTEM:
        attrs.append(f'data-theme="{display.theme.value}"')
    if display.high_contrast:
        attrs.append('data-contrast="high"')
    return " ".join(attrs)


def size_id(size: int) -> str:
    return f"fs-{size}"


def line_id(value: float) -> str:
    return f"lh-{round(value * 10)}"


def preview_css() -> str:
    """Live preview for the Settings form: each checked option restyles the page at once.

    Uses ``:has()`` (Safari 15.4+, Chrome 105+, Firefox 121+); in an older browser choices
    simply apply when saved.
    """
    rules = [
        f":root:has(#th-light:checked) {{ {LIGHT} }}",
        f":root:has(#th-dark:checked) {{ {DARK} }}",
        f"@media (prefers-color-scheme: dark) {{ :root:has(#th-system:checked) {{ {DARK} }} }}",
        f"@media (prefers-color-scheme: light) {{ :root:has(#th-system:checked) {{ {LIGHT} }} }}",
    ]
    for choice, stack in FONT_STACKS.items():
        rules.append(f":root:has(#ff-{choice.value}:checked) {{ --font:{stack}; }}")
    sizes = sorted({*FONT_SIZES})
    rules += [f":root:has(#{size_id(s)}:checked) {{ --fs:{s}px; }}" for s in sizes]
    rules += [f":root:has(#{line_id(v)}:checked) {{ --lh:{v}; }}" for v in LINE_HEIGHTS]
    for density, (gap, pad) in DENSITY.items():
        rules.append(f":root:has(#dn-{density.value}:checked) {{ --gap:{gap}; --pad:{pad}; }}")
    for width, value in WIDTHS.items():
        rules.append(f":root:has(#pw-{width.value}:checked) {{ --maxw:{value}; }}")
    rules.append(f":root:has(#hc:checked) {{ --t2:{TEXT2_MIX[1]}; --ln:{LINE_MIX[1]}; }}")
    rules.append(f":root:has(#hc:not(:checked)) {{ --t2:{TEXT2_MIX[0]}; --ln:{LINE_MIX[0]}; }}")
    return "\n".join(rules) + "\n"
