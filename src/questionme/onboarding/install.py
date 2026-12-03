"""Facts about this install: how to run it again, and whether it lasts."""

from __future__ import annotations

import sys
from pathlib import Path

#: Path pieces of environments uv builds for one run (``uvx``) and may delete later.
_EPHEMERAL_MARKERS = ("/.cache/uv/", "/Caches/uv/", "/cache/uv/", "/archive-v", "/builds-v")


def questionme_argv() -> list[str]:
    """How to run this same QuestionMe again: its script beside this Python, else ``-m``.

    Background jobs and Claude must start exactly this install, so it is an absolute path,
    never a bare ``questionme`` looked up on a PATH that launchd and Claude do not have.
    """
    script = Path(sys.executable).parent / "questionme"
    if script.is_file():
        return [str(script)]
    return [sys.executable, "-m", "questionme"]


def ephemeral_install(executable: str | None = None) -> bool:
    """True when this runs from a throwaway environment (``uvx``), which a background
    scheduler or Claude must not point at."""
    path = executable or sys.executable
    return any(marker in path for marker in _EPHEMERAL_MARKERS)


LASTING_INSTALL_HINT = (
    "Install it to a lasting place first, for example "
    "`uv tool install git+https://github.com/TheMiniMingg/QuestionMe` "
    "(or `uv sync` in a clone, then `uv run questionme setup`)."
)
