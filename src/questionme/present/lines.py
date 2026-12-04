"""Find lines by what they say, not by a number a model counted.

A model reads text without line numbers, so a line number it gives is often off by one or
two; the text of the line it means is not. Code finds that text in what was read and works
out the numbers itself, so a marked line, a "Where to look" link and the context page all
point at the line the question is about.
"""

from __future__ import annotations

import re

#: Shortest quote (whitespace collapsed) that may pick out a line.
MIN_QUOTE_CHARS = 4
#: Longest quote, and most lines it may span.
MAX_QUOTE_CHARS = 600
MAX_QUOTE_LINES = 12

_SPACE = re.compile(r"\s+")


class LineNotFound(ValueError):
    """The quote is not in the text, too short, or found in several places."""


def _norm(text: str) -> str:
    return _SPACE.sub(" ", text).strip()


def find_lines(text: str, quote: str, *, near: int | None = None) -> tuple[int, int]:
    """First and last line (1-based) of ``text`` that hold ``quote``.

    Whitespace is compared loosely (indentation and runs of spaces do not matter). A quote
    of several lines matches that many consecutive lines. When the quote is in more than
    one place, ``near`` (a line number the model gave) picks the closest; without it the
    quote is ambiguous and nothing is guessed.
    """
    wanted = [_norm(q) for q in quote.splitlines()]
    wanted = [w for w in wanted if w]
    if not wanted or sum(len(w) for w in wanted) < MIN_QUOTE_CHARS:
        raise LineNotFound("quote more of the line")
    if len(quote) > MAX_QUOTE_CHARS or len(wanted) > MAX_QUOTE_LINES:
        raise LineNotFound(f"quote at most {MAX_QUOTE_LINES} lines")
    lines = [_norm(ln) for ln in text.splitlines()]
    hits: list[int] = []
    for i in range(len(lines) - len(wanted) + 1):
        if len(wanted) == 1:
            if wanted[0] in lines[i]:
                hits.append(i)
            continue
        # Several lines: the first ends with the quote's first line, the last starts with
        # its last line, and the ones between are equal.
        if (
            lines[i].endswith(wanted[0])
            and lines[i + len(wanted) - 1].startswith(wanted[-1])
            and lines[i + 1 : i + len(wanted) - 1] == wanted[1:-1]
        ):
            hits.append(i)
    if not hits:
        raise LineNotFound("the quoted text is not in what was read")
    if len(hits) > 1:
        if near is None:
            raise LineNotFound(f"the quoted text is in {len(hits)} places; quote more of it")
        hits.sort(key=lambda i: (abs(i + 1 - near), i))
    first = hits[0] + 1
    return first, first + len(wanted) - 1
