"""The help manual: the whole workflow, what each part and command does, setting up, costs
and what to do when something goes wrong, in English and Simplified Chinese.

The text lives in ``manual.en.md`` and ``manual.zh-CN.md`` beside this file, in a small
subset of Markdown that the local web page (``/help``) and the Mac app's Help both read:

- ``# Title`` once, then a few paragraphs of introduction;
- ``## Section title {#id}`` starts a section (ids are the same in both languages, so a
  link or a switch of language lands on the same section);
- ``### Heading``, paragraphs, ``- `` bullets and ``1. `` numbered items (a line indented
  two spaces continues an item), fenced code blocks, ``| tables |`` and ``> notes``;
- inline ``**bold**``, ```code``` and ``[links](...)``: ``#id`` jumps to a section,
  ``https://`` opens a site and ``questionme-app://watching`` (or ``settings/<part>``,
  ``questionme``, ``review``) opens that part of the Mac app (plain text on the web page).

Lines of one paragraph are joined with a space, except next to Chinese text, which takes
none. The Mac app carries the same two files, compiled in
(``macos/Sources/QuestionMeCore/HelpText.swift``, written by ``macos/scripts/gen_help.py``;
a test fails when it is out of date).

The public manual never names the private add-on. An add-on adds its own sections through
the ``questionme.help`` entry-point group: a function taking the language code and returning
Markdown in the same form (``## Title {#id}`` sections), shown after the manual.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources
from importlib.metadata import entry_points

#: The manual's languages, as the settings name them, and the file each is in.
FILES = {"en": "manual.en.md", "zh-CN": "manual.zh-CN.md"}
#: Each language's name on its own tab, in that language.
TAB_NAMES = {"en": "English", "zh-CN": "简体中文"}
#: Links into the Mac app.
APP_SCHEME = "questionme-app://"
#: The entry-point group add-ons add help sections through.
ENTRY_POINT_GROUP = "questionme.help"


@dataclass(frozen=True)
class Block:
    """One block of a section.

    ``kind`` is ``heading``, ``paragraph``, ``note`` (text in ``text``), ``bullets`` or
    ``numbered`` (``items``), ``code`` (``text``, with ``lang``) or ``table`` (``rows``,
    the first one the header).
    """

    kind: str
    text: str = ""
    items: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()
    lang: str = ""


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    blocks: tuple[Block, ...]

    def plain(self) -> str:
        """Its words without Markdown, for search."""
        parts = [self.title]
        for b in self.blocks:
            parts += [b.text, *b.items, *(" ".join(row) for row in b.rows)]
        return _plain(" ".join(p for p in parts if p))


@dataclass(frozen=True)
class Manual:
    language: str
    title: str
    intro: tuple[Block, ...]
    sections: tuple[Section, ...]

    def section(self, section_id: str) -> Section | None:
        return next((s for s in self.sections if s.id == section_id), None)


def language_of(code: str | None) -> str:
    """A manual's language for a language code (``zh``, ``zh_CN``... are Chinese)."""
    c = (code or "").replace("_", "-").lower()
    return "zh-CN" if c in ("zh", "zh-cn", "zh-sg") or c.startswith("zh-hans") else "en"


def text(language: str) -> str:
    """The manual's Markdown in one language."""
    name = FILES[language_of(language)]
    return resources.files(__package__).joinpath(name).read_text(encoding="utf-8")


@cache
def manual(language: str) -> Manual:
    """The manual in one language, parsed (add-on sections not included)."""
    lang = language_of(language)
    return parse(text(lang), lang)


def addon_markdown(language: str) -> str:
    """Help sections installed add-ons add, in one language ("" when none)."""
    lang = language_of(language)
    parts: list[str] = []
    for ep in sorted(entry_points(group=ENTRY_POINT_GROUP), key=lambda e: e.name):
        try:
            found = ep.load()(lang)
        except Exception:  # noqa: S112 - an add-on's broken help must not break the manual
            continue
        if isinstance(found, str) and found.strip():
            parts.append(found.strip())
    return "\n\n".join(parts)


def with_addons(language: str) -> Manual:
    """The manual with the sections add-ons add after it."""
    base = manual(language)
    extra = addon_markdown(base.language)
    if not extra:
        return base
    known = {s.id for s in base.sections}
    added = tuple(s for s in parse(extra, base.language).sections if s.id not in known)
    return Manual(base.language, base.title, base.intro, base.sections + added)


# -- parsing -------------------------------------------------------------------------------

_SECTION = re.compile(r"^## (.+?)\s*\{#([a-z0-9-]+)\}\s*$")
_NUMBERED = re.compile(r"^\d+\. ")
_CJK = re.compile(r"[⺀-鿿　-〿＀-￯]")


def join_lines(lines: list[str]) -> str:
    """Lines of one paragraph as one line: a space between them, none next to Chinese."""
    out = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if out and not (_CJK.match(out[-1]) or _CJK.match(line[0])):
            out += " "
        out += line
    return out


def _cells(line: str) -> tuple[str, ...]:
    inner = line.strip()
    inner = inner.removeprefix("|").removesuffix("|")
    return tuple(c.strip() for c in inner.split("|"))


def _is_rule(cells: tuple[str, ...]) -> bool:
    return all(set(c) <= set("-: ") and "-" in c for c in cells)


def parse(markdown: str, language: str = "en") -> Manual:
    """Reads the manual's Markdown subset (see the module's notes)."""
    title = ""
    intro: list[Block] = []
    sections: list[Section] = []
    current: tuple[str, str] | None = None
    blocks: list[Block] = []

    def close_section() -> None:
        nonlocal blocks
        if current is None:
            intro.extend(blocks)
        else:
            sections.append(Section(current[0], current[1], tuple(blocks)))
        blocks = []

    lines = markdown.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if line.startswith("# ") and not title:
            title = line[2:].strip()
            i += 1
        elif m := _SECTION.match(line):
            close_section()
            current = (m.group(2), m.group(1).strip())
            i += 1
        elif line.startswith("### "):
            blocks.append(Block("heading", text=line[4:].strip()))
            i += 1
        elif stripped.startswith("```"):
            lang = stripped[3:].strip()
            body: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1  # the closing fence
            blocks.append(Block("code", text="\n".join(body), lang=lang))
        elif stripped.startswith("|"):
            rows: list[tuple[str, ...]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = _cells(lines[i])
                if not _is_rule(cells):
                    rows.append(cells)
                i += 1
            blocks.append(Block("table", rows=tuple(rows)))
        elif stripped.startswith(">"):
            body = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                body.append(lines[i].strip()[1:])
                i += 1
            blocks.append(Block("note", text=join_lines(body)))
        elif line.startswith("- ") or _NUMBERED.match(line):
            numbered = not line.startswith("- ")
            items: list[str] = []
            while i < len(lines):
                here = lines[i]
                starts = _NUMBERED.match(here) if numbered else here.startswith("- ")
                if starts:
                    first = here.split(" ", 1)[1] if " " in here else ""
                    items.append(first)
                    i += 1
                elif here.startswith("  ") and here.strip() and items:
                    items[-1] = join_lines([items[-1], here])
                    i += 1
                else:
                    break
            items = [join_lines([it]) for it in items]
            blocks.append(Block("numbered" if numbered else "bullets", items=tuple(items)))
        else:
            # A paragraph: this line (whatever it starts with, so a stray "## " line without
            # an id is kept as text), then the lines up to a blank one or another block.
            body = [line]
            i += 1
            while i < len(lines):
                here = lines[i]
                s = here.strip()
                if (
                    not s
                    or here.startswith(("#", "- ", "> "))
                    or s.startswith(("```", "|"))
                    or _NUMBERED.match(here)
                ):
                    break
                body.append(here)
                i += 1
            blocks.append(Block("paragraph", text=join_lines(body)))
    close_section()
    return Manual(language_of(language), title, tuple(intro), tuple(sections))


# -- text ----------------------------------------------------------------------------------

_CODE_SPAN = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def _plain(markdown: str) -> str:
    text = _LINK.sub(r"\1", markdown)
    text = _BOLD.sub(r"\1", text)
    return _CODE_SPAN.sub(r"\1", text)


def links(markdown: str) -> list[str]:
    """Every link target in some Markdown text (outside code)."""
    out: list[str] = []
    for i, part in enumerate(_CODE_SPAN.split(markdown)):
        if i % 2 == 0:
            out += [m.group(2) for m in _LINK.finditer(part)]
    return out


def code_spans(markdown: str) -> list[str]:
    return _CODE_SPAN.findall(markdown)


def inline_html(markdown: str, sections: str = "") -> str:
    """One line of the manual as HTML: code, bold and links. A link into the Mac app is
    plain text here; any link other than a section, http or https is plain text too.
    ``sections`` goes before a section link (``#costs``): the whole manual's address, when
    the page shows only some sections (a search)."""
    out: list[str] = []
    for i, part in enumerate(_CODE_SPAN.split(markdown)):
        if i % 2:
            out.append(f"<code>{html.escape(part)}</code>")
            continue

        def link(m: re.Match[str]) -> str:
            label, target = m.group(1), html.unescape(m.group(2))
            if target.startswith("#"):
                return f'<a href="{html.escape(sections + target)}">{label}</a>'
            if target.startswith(("https://", "http://")):
                return f'<a href="{html.escape(target)}" rel="noopener noreferrer">{label}</a>'
            return label

        text = html.escape(part, quote=False)
        text = _LINK.sub(link, text)
        text = _BOLD.sub(r"<strong>\1</strong>", text)
        out.append(text)
    return "".join(out)


def blocks_html(blocks: tuple[Block, ...], sections: str = "") -> str:
    """Blocks as HTML; ``sections`` as for :func:`inline_html`."""
    out: list[str] = []
    for b in blocks:
        if b.kind == "heading":
            out.append(f"<h3>{inline_html(b.text, sections)}</h3>")
        elif b.kind == "paragraph":
            out.append(f"<p>{inline_html(b.text, sections)}</p>")
        elif b.kind == "note":
            out.append(f'<p class="note">{inline_html(b.text, sections)}</p>')
        elif b.kind in ("bullets", "numbered"):
            tag = "ol" if b.kind == "numbered" else "ul"
            items = "".join(f"<li>{inline_html(it, sections)}</li>" for it in b.items)
            out.append(f"<{tag}>{items}</{tag}>")
        elif b.kind == "code":
            out.append(f'<pre class="cli"><code>{html.escape(b.text)}</code></pre>')
        elif b.kind == "table" and b.rows:
            head = "".join(f"<th>{inline_html(c, sections)}</th>" for c in b.rows[0])
            body = "".join(
                "<tr>" + "".join(f"<td>{inline_html(c, sections)}</td>" for c in row) + "</tr>"
                for row in b.rows[1:]
            )
            out.append(
                f'<div class="tw"><table class="help"><thead><tr>{head}</tr></thead>'
                f"<tbody>{body}</tbody></table></div>"
            )
    return "".join(out)


def matching(m: Manual, query: str) -> tuple[Section, ...]:
    """The sections whose words contain the query (case ignored); all when it is empty."""
    q = query.strip().casefold()
    if not q:
        return m.sections
    return tuple(s for s in m.sections if q in s.plain().casefold())
