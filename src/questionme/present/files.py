"""Visual files in the data folder (never inside a git repo), for links from any channel.

Files are named by question id and a hash of the presentation, so re-rendering the same
question reuses its picture and a changed presentation gets new files. Pages are rewritten
when what they show (such as the question's status) changes. They are written
readable only by the current user, like the rest of the data folder.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from questionme.config.paths import data_dir, ensure_outside_git
from questionme.i18n import N_
from questionme.present import html, render
from questionme.present.where import Place
from questionme.schemas import Question, Review
from questionme.store import Store

VISUALS_DIR = "visuals"


@dataclass(frozen=True)
class VisualFiles:
    html: Path
    png: Path | None
    """``None`` when the format cannot be drawn here (the HTML still has the text)."""

    @property
    def html_url(self) -> str:
        return self.html.resolve().as_uri()


def visuals_dir(base: Path | None = None) -> Path:
    root = ensure_outside_git(base if base is not None else data_dir(), N_("visuals folder"))
    path = root / VISUALS_DIR
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def _write(path: Path, data: bytes) -> None:
    if path.exists() and path.read_bytes() == data:
        return
    # A unique temp name per write, so two writers of the same file never collide.
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _stem(question: Question) -> str:
    p = question.presentation
    digest = hashlib.sha256(
        (p.model_dump_json() if p else "").encode("utf-8") + question.text.encode("utf-8")
    ).hexdigest()[:10]
    return f"{question.id}-{digest}"


def write_visuals(
    question: Question, base: Path | None = None, places: Sequence[Place] = ()
) -> VisualFiles | None:
    """Write the question's PNG and HTML page; ``None`` when it has no presentation.

    ``places`` (``questionme.present.where.question_places``) puts "Where to look" on the
    page."""
    if question.presentation is None:
        return None
    folder = visuals_dir(base)
    stem = _stem(question)
    png_path: Path | None = folder / f"{stem}.png"
    assert png_path is not None
    if not png_path.exists():
        data = render.png(question.presentation)
        if data is None:
            png_path = None
        else:
            _write(png_path, data)
    html_path = folder / f"{stem}.html"
    # Always rendered: the page shows the question's current status, which changes after a
    # response. ``_write`` leaves the file alone when nothing changed.
    _write(html_path, html.question_page(question, places).encode("utf-8"))
    return VisualFiles(html=html_path, png=png_path)


def write_review_page(store: Store, review: Review, base: Path | None = None) -> Path:
    """One HTML page with every question of a review (and its pictures)."""
    folder = visuals_dir(base)
    path = folder / f"{review.id}.html"
    _write(path, html.review_page(store, review).encode("utf-8"))
    return path
