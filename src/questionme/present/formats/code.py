"""Code or diff excerpt with the lines in question marked, quoted from a fetched file."""

from __future__ import annotations

import html
from typing import Any

from pydantic import Field

from questionme.i18n import N_, tr
from questionme.present import style
from questionme.present.data import DataSources, PresentationError
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    register,
)

MAX_LINES = 40
LINE_CHARS = 200


def file_label(locator: str, limit: int = 70) -> str:
    """The file a locator names, short enough for a caption: the path inside a repository
    (``git:/repo@sha:src/a.py`` -> ``src/a.py``), else the locator without its scheme, cut
    from the left so the file name always shows."""
    loc = locator
    at = loc.rfind("@")
    if at >= 0 and ":" in loc[at:]:
        loc = loc[at:].split(":", 1)[1]
    elif loc.startswith(("file:", "git:")):
        loc = loc.split(":", 1)[1]
    return loc if len(loc) <= limit else "…" + loc[-(limit - 1) :]


class CodeRequest(RequestModel):
    ref: str
    """A fetched text item (a file, a diff)."""
    start: int = Field(ge=1)
    end: int = Field(ge=1)
    mark: list[int] = Field(min_length=1, max_length=8)
    """Line numbers (1-based, within start..end) the question is about."""


class CodeSpec(SpecModel):
    locator: str
    start: int
    lines: list[str]
    marked: list[int]
    is_diff: bool
    total_lines: int


class CodeHandler(FormatHandler):
    name = "code"
    label = "Code or diff excerpt"
    when = (
        "The question is about specific lines of code, configuration or a diff: an "
        "off-by-one, a timestamp used before it exists, a changed threshold."
    )
    request_help = (
        '{"ref": ref of a fetched text item, "start": first line, "end": last line (at most '
        '40 lines), "mark": [line numbers in question]}'
    )
    request_model = CodeRequest
    spec_model = CodeSpec

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: CodeRequest = request
        text = data.text_of(req.ref)
        all_lines = text.splitlines()
        if req.end < req.start:
            raise PresentationError("end is before start")
        if req.end > len(all_lines):
            raise PresentationError(f"the text has {len(all_lines)} lines, not {req.end}")
        if req.end - req.start + 1 > MAX_LINES:
            raise PresentationError(f"an excerpt shows at most {MAX_LINES} lines")
        bad = [m for m in req.mark if not req.start <= m <= req.end]
        if bad:
            raise PresentationError(f"marked line {bad[0]} is outside the excerpt")
        lines = [
            ln if len(ln) <= LINE_CHARS else ln[: LINE_CHARS - 1] + "…"
            for ln in all_lines[req.start - 1 : req.end]
        ]
        head = text.lstrip()[:200]
        is_diff = head.startswith(("diff --git", "--- ", "@@")) or any(
            ln.startswith("@@") for ln in all_lines[:50]
        )
        source = data.source(req.ref)
        spec = CodeSpec(
            locator=source.title or source.ref,
            start=req.start,
            lines=lines,
            marked=sorted(set(req.mark)),
            is_diff=is_diff,
            total_lines=len(all_lines),
        )
        return Resolved(spec=spec, refs=[source.ref])

    def describe(self, spec: Any) -> str:
        s: CodeSpec = spec
        end = s.start + len(s.lines) - 1
        head = (
            N_("Diff excerpt, lines {start} to {end} of {locator} (quoted, not run):")
            if s.is_diff
            else N_("Code excerpt, lines {start} to {end} of {locator} (quoted, not run):")
        )
        out = [tr(head, start=s.start, end=end, locator=s.locator)]
        width = len(str(end))
        for i, ln in enumerate(s.lines):
            n = s.start + i
            out.append(f"{'>>' if n in s.marked else '  '} {n:>{width}} | {ln}")
        return "\n".join(out)

    def size(self, spec: Any) -> tuple[float, float]:
        s: CodeSpec = spec
        return (10.0, 1.0 + 0.22 * len(s.lines))

    def draw(self, spec: Any, fig: Any) -> None:
        s: CodeSpec = spec
        ax = fig.add_subplot(111)
        ax.axis("off")
        n = len(s.lines)
        ax.set_xlim(0, 1)
        ax.set_ylim(n, -1.5)
        mono = style.mono_families()
        # Which file and lines, so the picture alone says where to look.
        ax.text(
            0.01,
            -1,
            tr(
                "{file}, lines {start} to {end}",
                file=file_label(s.locator),
                start=s.start,
                end=s.start + n - 1,
            ),
            family=mono,
            fontsize=8.5,
            color=style.TEXT_2,
            va="center",
        )
        for i, ln in enumerate(s.lines):
            num = s.start + i
            marked = num in s.marked
            if marked:
                ax.axhspan(i - 0.5, i + 0.5, color=style.MARK_FILL, zorder=0)
                ax.plot([0, 0], [i - 0.5, i + 0.5], color=style.MARK, linewidth=4)
            color = style.TEXT
            if s.is_diff and ln.startswith("+") and not ln.startswith("+++"):
                color = "#008a17"
            elif s.is_diff and ln.startswith("-") and not ln.startswith("---"):
                color = "#b42318"
            ax.text(
                0.01,
                i,
                f"{num:>4}",
                family=mono,
                fontsize=8.5,
                color=style.TEXT_2,
                va="center",
            )
            shown = ln.expandtabs(4)
            shown = shown if len(shown) <= 110 else shown[:109] + "…"
            ax.text(
                0.07,
                i,
                shown if shown.strip() else "",
                family=mono,
                fontsize=8.5,
                color=color,
                va="center",
                fontweight="bold" if marked else "normal",
            )

    def html(self, spec: Any) -> str:
        s: CodeSpec = spec
        rows = []
        for i, ln in enumerate(s.lines):
            num = s.start + i
            cls = "mark" if num in s.marked else ""
            if s.is_diff and ln.startswith("+") and not ln.startswith("+++"):
                cls += " add"
            elif s.is_diff and ln.startswith("-") and not ln.startswith("---"):
                cls += " del"
            rows.append(
                f'<tr class="{cls.strip()}"><td class="ln">{num}</td>'
                f"<td><code>{html.escape(ln)}</code></td></tr>"
            )
        return f'<table class="qm-code"><tbody>{"".join(rows)}</tbody></table>'


register(CodeHandler())
