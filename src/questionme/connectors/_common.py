"""Shared helpers for the read-only connectors."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from typing import Any

from questionme.connectors.base import FetchedItem
from questionme.connectors.untrusted import sanitize_text
from questionme.schemas import SourceKind, SourceRef, content_hash

#: Default cap on the text a connector returns for one item. Bigger content is cut and the
#: item is marked ``truncated``; its hash still covers the full content.
DEFAULT_MAX_TEXT_CHARS = 400_000
#: Default cap on bytes read from one file, blob or HTTP body.
DEFAULT_MAX_BYTES = 5_000_000
EXCERPT_CHARS = 600


def decode_text(raw: bytes) -> str | None:
    """UTF-8 text, or ``None`` when the bytes look binary."""
    if b"\x00" in raw[:8192]:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
        # Mostly undecodable bytes are binary, not text with a few bad characters.
        if text.count("�") > max(8, len(text) // 20):
            return None
        return text


def make_item(
    *,
    kind: SourceKind,
    locator: str,
    raw: bytes | str,
    title: str | None = None,
    as_of: datetime | None = None,
    media_type: str = "text/plain",
    data: Any = None,
    max_text_chars: int = DEFAULT_MAX_TEXT_CHARS,
    truncated: bool = False,
    digest: str | None = None,
) -> FetchedItem:
    """Build a cited, untrusted :class:`FetchedItem`.

    The hash covers the content exactly as fetched (before cleaning or cutting), so a
    snapshot detects any change at the source; pass ``digest`` when ``raw`` is only the
    first part of a larger body. The text handed on is cleaned of hidden characters and
    cut to ``max_text_chars``.
    """
    raw_bytes = raw.encode("utf-8") if isinstance(raw, str) else raw
    text = raw if isinstance(raw, str) else decode_text(raw)
    if text is not None:
        text = sanitize_text(text).text
        if len(text) > max_text_chars:
            text = text[:max_text_chars]
            truncated = True
    excerpt = None
    if text:
        excerpt = text[:EXCERPT_CHARS]
    source = SourceRef(
        kind=kind,
        locator=locator[:2000],
        title=title[:500] if title else None,
        excerpt=excerpt,
        content_hash=digest or content_hash(raw_bytes),
        as_of=_aware(as_of),
        untrusted=True,
    )
    if text is None and data is None:
        media_type = "application/octet-stream"
    return FetchedItem(
        source=source, media_type=media_type, text=text, data=data, truncated=truncated
    )


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


def parse_timestamp(value: object) -> datetime | None:
    """Parse an ISO 8601 timestamp or date (``Z`` allowed); ``None`` if it is not one."""
    if not isinstance(value, str) or not value or len(value) > 64:
        return None
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return _aware(parsed)


def canonical_json(value: Any) -> str:
    """Stable JSON (sorted keys, no spaces) for hashing and locators."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def file_digest(path: os.PathLike[str] | str, chunk: int = 1 << 20) -> str:
    """``sha256:<hex>`` of a whole file, read in chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(chunk):
            h.update(block)
    return "sha256:" + h.hexdigest()
