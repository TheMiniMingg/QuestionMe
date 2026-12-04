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


def installed_from(prefix: Path | None = None) -> str | None:
    """Where uv installed this copy from, in a few words: ``main``, ``v0.1.2``, a commit, or
    ``a local folder``. The version number alone cannot tell a release from ``main``, which
    keeps it until the next release. None when uv's receipt is not there (a clone, pip)."""
    import re
    import tomllib

    receipt = (prefix or Path(sys.prefix)) / "uv-receipt.toml"
    try:
        data = tomllib.loads(receipt.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for req in data.get("tool", {}).get("requirements", []):
        if not isinstance(req, dict) or req.get("name") != "questionme":
            continue
        if req.get("directory") or req.get("path"):
            return "a local folder"
        url = str(req.get("url") or req.get("git") or "")
        archive = re.search(r"/archive/(?:refs/(?:heads|tags)/)?(.+?)\.(?:tar\.gz|zip)$", url)
        if archive:
            return archive.group(1)
        ref = re.search(r"[?&](?:rev|tag|branch)=([^&#]+)", url)  # uv: git = "...?rev=v0.1.2"
        if ref:
            return ref.group(1)
        if req.get("git"):
            return "the default branch (main)"
        return url or "PyPI"
    return None


INSTALL_COMMAND = (
    "curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh"
)
"""The one-line installer (install.sh at the repository root); see docs/install.md."""

LASTING_INSTALL_HINT = (
    f"Install it to a lasting place first, for example with `{INSTALL_COMMAND}` "
    "(or `uv sync` in a clone, then `uv run questionme setup`)."
)
