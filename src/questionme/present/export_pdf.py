"""The PDF form of an export (:mod:`questionme.present.export`), drawn with fpdf2.

Text uses DejaVu Sans (it ships with matplotlib, so it is always there) with an installed
Chinese font as the fallback for Chinese characters: the same fonts the charts use
(``present.style.CJK_FONTS``), so a Chinese export reads on any Mac. Fonts are embedded
(only the characters used). Each question is a bookmark in the PDF's outline; links to
pages on the web are live, local files are given as paths with their line numbers.
"""

from __future__ import annotations

import io
import logging
import re
import threading
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from questionme.i18n import CJK, ZH_CN, current, labelled, lead, tr

if TYPE_CHECKING:
    from questionme.present.export import Code, Document, Grid

log = logging.getLogger(__name__)
# fpdf2 logs a line for every character no font has (an emoji in a quoted source, say):
# the export still writes, without that character.
logging.getLogger("fpdf").setLevel(logging.ERROR)
logging.getLogger("fontTools").setLevel(logging.ERROR)

TEXT = (32, 31, 30)
MUTED = (100, 98, 94)
ACCENT = (37, 125, 224)
MARK = (236, 70, 71)
MARK_FILL = (251, 235, 235)
HEAD_FILL = (240, 239, 236)
CODE_FILL = (247, 246, 243)

BODY_SIZE = 10
SMALL_SIZE = 8.5
CODE_SIZE = 7.5
HEADING_SIZES = {1: 17, 2: 13.5, 3: 12, 4: 11, 5: 10.5, 6: 10}
_CJK = re.compile(f"[{CJK}]")
CELL_PADDING = 2.5  # mm: the table's padding (1 mm a side) and a little room
_LOCK = threading.Lock()


def _mpl_font(name: str) -> str:
    import matplotlib

    return str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / name)


def _face_index(path: str, family: str, *, outlines: str | None = None) -> int | None:
    """The face of a font collection (``.ttc``) named ``family`` that has Chinese, or of a
    single font file (0); ``None`` when it has no Chinese characters. With ``outlines``
    ("glyf" for TrueType, "CFF " for PostScript), only a face drawn that way."""
    from fontTools.ttLib import TTCollection, TTFont

    def usable(font: Any) -> bool:
        if outlines is not None and outlines not in font:
            return False
        cmap = font.getBestCmap() or {}
        return ord("中") in cmap and ord("问") in cmap

    if path.lower().endswith((".ttc", ".otc")):
        collection = TTCollection(path, lazy=True)
        try:
            for i, font in enumerate(collection.fonts):
                names = {
                    str(n.toUnicode())
                    for n in font["name"].names
                    if n.nameID in (1, 16) and n.platformID in (1, 3)
                }
                if family in names and usable(font):
                    return i
        finally:
            collection.close()
        return None
    font = TTFont(path, lazy=True)
    try:
        return 0 if usable(font) else None
    finally:
        font.close()


@cache
def chinese_font() -> tuple[str, int] | None:
    """An installed font with Chinese characters (path, face index), in the charts' order
    of preference, or ``None``. A TrueType font comes first: fpdf2 embeds a PostScript
    (CFF) one, such as Hiragino Sans GB on a Mac, with its own character map, which some
    PDF readers (pypdf, so tools that read PDFs for a model) read back with a stray NUL
    before every Chinese character."""
    from matplotlib import font_manager

    from questionme.present.style import CJK_FONTS

    entries = font_manager.fontManager.ttflist
    for outlines in ("glyf", None):
        for name in CJK_FONTS:
            for entry in entries:
                if entry.name != name or not entry.fname.lower().endswith((".ttf", ".otf", ".ttc")):
                    continue
                try:
                    index = _face_index(entry.fname, name, outlines=outlines)
                except Exception:  # unreadable or unusual file: try the next one
                    log.debug("skipping font %s", entry.fname, exc_info=True)
                    continue
                if index is not None:
                    return entry.fname, index
    return None


def _has_cjk(text: str) -> bool:
    return bool(_CJK.search(text))


def _new_pdf(doc: Document) -> Any:
    from fpdf import FPDF

    class _Pdf(FPDF):
        def _render_styled_text_line(self, *args: Any, **kwargs: Any) -> Any:
            try:
                return super()._render_styled_text_line(*args, **kwargs)  # type: ignore[misc]
            finally:
                # fpdf2 (2.9) can set the font inside a line's own q...Q block (a line that
                # switches to the Chinese fallback font is drawn that way) and then take it
                # as still set after the Q. The next line in that font was then drawn in
                # whatever font the Q brought back: Latin words in Chinese exports came out
                # as other letters. So every line states its font again.
                self.current_font_is_set_on_page = False

        def footer(self) -> None:
            self.set_y(-12)
            self.set_font("qm", size=7.5)
            self.set_text_color(*MUTED)
            self.cell(
                0,
                6,
                tr("QuestionMe · page {page} of {pages}", page=self.page_no(), pages="{nb}"),
                align="C",
            )

    pdf = _Pdf(orientation="portrait", unit="mm", format="A4")
    pdf.set_margins(16, 16, 16)
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_font("qm", "", _mpl_font("DejaVuSans.ttf"))
    pdf.add_font("qm", "B", _mpl_font("DejaVuSans-Bold.ttf"))
    pdf.add_font("qm", "I", _mpl_font("DejaVuSans-Oblique.ttf"))
    pdf.add_font("qmmono", "", _mpl_font("DejaVuSansMono.ttf"))
    fallback = chinese_font()
    if fallback is not None:
        path, index = fallback
        try:
            pdf.add_font("qmcjk", "", path, collection_font_number=index)
            pdf.set_fallback_fonts(["qmcjk"], exact_match=False)
        except Exception:  # a font fpdf2 cannot read: Chinese characters are left out
            log.warning("could not use %s for Chinese text in the PDF", path, exc_info=True)
    pdf.set_title(doc.title)
    pdf.set_creator("QuestionMe")
    pdf.set_creation_date(doc.exported_at)
    pdf.set_lang("zh-CN" if current() == ZH_CN else "en")
    pdf.alias_nb_pages()
    pdf.add_page()
    return pdf


def _wrap(text: str) -> Any:
    from fpdf.enums import WrapMode

    return WrapMode.CHAR if _has_cjk(text) else WrapMode.WORD


def _bold_chinese(pdf: Any, text: str, style: str) -> Any:
    """The Chinese font has no bold face: bold Chinese text is drawn with a thin outline as
    well, so headings still stand out. Returns what to restore."""
    from fpdf.enums import TextMode

    if "B" not in style or not _has_cjk(text):
        return None
    pdf.text_mode = TextMode.FILL_STROKE
    pdf.set_line_width(0.12)
    pdf.set_draw_color(*TEXT)
    return TextMode.FILL


def _end_bold(pdf: Any, restore: Any) -> None:
    if restore is not None:
        pdf.text_mode = restore
        pdf.set_line_width(0.2)


def _text(pdf: Any, text: str, *, size: float = BODY_SIZE, style: str = "", color=TEXT) -> None:
    pdf.set_font("qm", style, size)
    pdf.set_text_color(*color)
    restore = _bold_chinese(pdf, text, style)
    pdf.multi_cell(
        0, size * 0.5, text, new_x="LMARGIN", new_y="NEXT", wrapmode=_wrap(text), align="L"
    )
    _end_bold(pdf, restore)


def _gap(pdf: Any, mm: float = 2.0) -> None:
    pdf.ln(mm)


def _code(pdf: Any, code: Code, indent: float = 0.0) -> None:
    from fpdf.enums import WrapMode

    if code.note:
        pdf.set_x(pdf.l_margin + indent)
        _text_at(pdf, code.note, indent, size=SMALL_SIZE, style="I", color=MUTED)
    numbered = any(n is not None for n, _, _ in code.lines)
    width = max((len(str(n)) for n, _, _ in code.lines if n is not None), default=1)
    pdf.set_font("qmmono", "", CODE_SIZE)
    for n, text, marked in code.lines:
        prefix = f"{'>>' if marked else '  '} {str(n or '').rjust(width)} | " if numbered else ""
        pdf.set_x(pdf.l_margin + indent)
        pdf.set_fill_color(*(MARK_FILL if marked else CODE_FILL))
        pdf.set_text_color(*(MARK if marked else TEXT))
        pdf.multi_cell(
            pdf.epw - indent,
            CODE_SIZE * 0.5,
            prefix + text.expandtabs(4),
            fill=True,
            new_x="LMARGIN",
            new_y="NEXT",
            wrapmode=WrapMode.CHAR,
            align="L",
        )
    pdf.set_text_color(*TEXT)
    _gap(pdf, 1.5)


def _text_at(
    pdf: Any, text: str, indent: float, *, size: float = BODY_SIZE, style: str = "", color=TEXT
) -> None:
    pdf.set_font("qm", style, size)
    pdf.set_text_color(*color)
    pdf.set_x(pdf.l_margin + indent)
    pdf.multi_cell(
        pdf.epw - indent,
        size * 0.5,
        text,
        new_x="LMARGIN",
        new_y="NEXT",
        wrapmode=_wrap(text),
        align="L",
    )


def _grid(pdf: Any, grid: Grid) -> None:
    from fpdf.enums import WrapMode
    from fpdf.fonts import FontFace

    width = max([sum(c.span for c in r) for r in [*grid.header, *grid.rows]] or [1])
    size = 8.5 if width <= 4 else 7.5 if width <= 7 else 6.5
    pdf.set_font("qm", "", size)
    pdf.set_text_color(*TEXT)
    pdf.set_draw_color(205, 203, 198)
    head_style = FontFace(emphasis="BOLD", fill_color=HEAD_FILL, color=TEXT)
    mark_style = FontFace(emphasis="BOLD", fill_color=MARK_FILL, color=MARK)
    row_head = FontFace(emphasis="BOLD", color=TEXT)
    rows = [*grid.header, *grid.rows]
    with pdf.table(
        width=pdf.epw,
        col_widths=_column_widths(pdf, rows, width),
        first_row_as_headings=bool(grid.header),
        num_heading_rows=max(1, len(grid.header)),
        headings_style=head_style,
        line_height=size * 0.55,
        text_align="LEFT",
        # Between words, as a page would (a word longer than its column is still cut);
        # Chinese has no spaces, so a table with Chinese in it wraps anywhere.
        wrapmode=WrapMode.CHAR
        if any(_has_cjk(str(c.text)) for r in rows for c in r)
        else WrapMode.WORD,
        padding=1,
        align="LEFT",
    ) as table:
        for r in rows:
            row = table.row()
            used = 0
            for c in r:
                style = mark_style if c.mark else row_head if c.head else None
                row.cell(c.text, colspan=c.span, style=style)
                used += c.span
            for _ in range(width - used):
                row.cell("")
    _gap(pdf, 2)


def _column_widths(pdf: Any, rows: list[list[Any]], columns: int) -> tuple[float, ...]:
    """Each column's width: what its cells need (in bold, the widest way a cell is drawn),
    so that an id or a date stays on one line and a short column (a row number) stays
    narrow. When the columns need more than the page, the widest are narrowed to one
    common width, but not below their longest word while that fits: notes wrap between
    words and ids are not cut."""
    style, size = pdf.font_style, pdf.font_size_pt
    pdf.set_font("qm", "B", size)
    try:
        need = [pdf.get_string_width("000") + CELL_PADDING] * columns
        word = list(need)
        for r in rows:
            at = 0
            for c in r:
                if c.span == 1 and at < columns:
                    text = str(c.text)
                    need[at] = max(need[at], pdf.get_string_width(text) + CELL_PADDING)
                    longest = max(
                        (pdf.get_string_width(w) for w in text.split() if not _has_cjk(w)),
                        default=0,
                    )
                    word[at] = max(word[at], min(longest + CELL_PADDING, need[at]))
                at += c.span
    finally:
        pdf.set_font("qm", style, size)
    room = pdf.epw
    if sum(need) <= room:
        return tuple(need)
    if sum(word) > room:
        word = [0.0] * columns  # words alone overflow: share by need only

    def widths(cap: float) -> list[float]:
        return [max(w, min(n, cap)) for n, w in zip(need, word, strict=True)]

    low, high = 0.0, max(need)
    for _ in range(40):  # the largest common width that fits
        mid = (low + high) / 2
        low, high = (mid, high) if sum(widths(mid)) <= room else (low, mid)
    return tuple(widths(low))


def _picture(pdf: Any, png: bytes) -> None:
    from PIL import Image

    with Image.open(io.BytesIO(png)) as img:
        w, h = img.size
    width = pdf.epw
    height = width * h / w if w else 0
    if pdf.will_page_break(height):
        pdf.add_page()
    pdf.image(io.BytesIO(png), x=pdf.l_margin, w=width)
    _gap(pdf, 2)


def to_pdf(doc: Document) -> bytes:
    """The document as a PDF (A4)."""
    with _LOCK:  # fpdf2 and fontTools share caches; one PDF at a time
        return _draw(doc)


def _draw(doc: Document) -> bytes:
    from questionme.present.export import (
        Bullets,
        Code,
        Fields,
        Grid,
        Heading,
        Para,
        Picture,
        Pre,
        Rule,
    )

    pdf = _new_pdf(doc)
    _text(pdf, doc.title, size=HEADING_SIZES[1], style="B")
    _text(pdf, doc.subtitle, size=SMALL_SIZE, color=MUTED)
    _gap(pdf, 3)
    for block in doc.blocks:
        if isinstance(block, Heading):
            size = HEADING_SIZES.get(block.level, BODY_SIZE)
            if pdf.will_page_break(size * 2):
                pdf.add_page()
            _gap(pdf, 1.5)
            text = f"{block.number}. {block.text}" if block.number is not None else block.text
            if block.anchor is not None or block.level == 2:
                # A question (or a group of them) is a bookmark in the outline.
                pdf.start_section(text[:120], level=0 if block.level <= 2 else 1, strict=False)
            _text(pdf, text, size=size, style="B")
            _gap(pdf, 0.8)
        elif isinstance(block, Para):
            if block.small:
                _text(pdf, block.text, size=SMALL_SIZE, color=MUTED)
            else:
                _text(pdf, block.text)
            _gap(pdf, 1.5)
        elif isinstance(block, Fields):
            for label, value, code in block.rows:
                pdf.set_x(pdf.l_margin)
                pdf.set_font("qm", "B", SMALL_SIZE + 0.5)
                pdf.set_text_color(*MUTED)
                shown = lead(labelled(label, "").rstrip())
                restore = _bold_chinese(pdf, shown, "B")
                pdf.write(SMALL_SIZE * 0.55, shown)
                _end_bold(pdf, restore)
                if code:
                    pdf.set_font("qmmono", "", SMALL_SIZE)
                else:
                    pdf.set_font("qm", "", SMALL_SIZE + 0.5)
                pdf.set_text_color(*TEXT)
                pdf.write(SMALL_SIZE * 0.55, value, wrapmode=_wrap(value))
                pdf.ln(SMALL_SIZE * 0.6)
            _gap(pdf, 1.5)
        elif isinstance(block, Bullets):
            for i, item in enumerate(block.items, 1):
                mark = f"{i}." if block.numbered else "•"
                pdf.set_x(pdf.l_margin)
                pdf.set_font("qm", "", BODY_SIZE)
                pdf.set_text_color(*MUTED)
                pdf.cell(7, BODY_SIZE * 0.5, mark)
                pdf.set_text_color(*(ACCENT if item.url else TEXT))
                pdf.set_font("qm", "U" if item.url else "", BODY_SIZE)
                pdf.write(
                    BODY_SIZE * 0.5, item.text, link=item.url or "", wrapmode=_wrap(item.text)
                )
                if item.note:
                    pdf.set_font("qm", "", SMALL_SIZE)
                    pdf.set_text_color(*MUTED)
                    pdf.write(BODY_SIZE * 0.5, f" ({item.note})", wrapmode=_wrap(item.note))
                pdf.ln(BODY_SIZE * 0.55)
                for d in item.details:
                    pdf.set_x(pdf.l_margin + 7)
                    pdf.set_font("qmmono", "", CODE_SIZE)
                    pdf.set_text_color(*MUTED)
                    pdf.multi_cell(
                        pdf.epw - 7,
                        CODE_SIZE * 0.5,
                        d,
                        new_x="LMARGIN",
                        new_y="NEXT",
                        wrapmode=_wrap(d) if _has_cjk(d) else _char(),
                        align="L",
                    )
                if item.code is not None:
                    _gap(pdf, 0.8)
                    _code(pdf, item.code, indent=7)
                _gap(pdf, 0.8)
            pdf.set_text_color(*TEXT)
            _gap(pdf, 1)
        elif isinstance(block, Grid):
            _grid(pdf, block)
        elif isinstance(block, Code):
            _code(pdf, block)
        elif isinstance(block, Pre):
            if block.label:
                _text(pdf, block.label, size=SMALL_SIZE, style="I", color=MUTED)
            lines: list[tuple[int | None, str, bool]] = [
                (None, line, False) for line in block.text.splitlines()
            ]
            _code(pdf, Code(lines))
        elif isinstance(block, Picture):
            _picture(pdf, block.png)
        elif isinstance(block, Rule):
            if pdf.get_y() > pdf.h * 0.55:
                pdf.add_page()  # a new question starts on a fresh page when little is left
            else:
                _gap(pdf, 2)
                pdf.set_draw_color(205, 203, 198)
                pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
                _gap(pdf, 3)
    return bytes(pdf.output())


def _char() -> Any:
    from fpdf.enums import WrapMode

    return WrapMode.CHAR
