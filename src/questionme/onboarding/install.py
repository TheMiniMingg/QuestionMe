"""Facts about this install: how to run it again, and whether it lasts."""

from __future__ import annotations

import sys
from pathlib import Path

from questionme.i18n import N_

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
            return N_("a local folder")
        url = str(req.get("url") or req.get("git") or "")
        archive = re.search(r"/archive/(?:refs/(?:heads|tags)/)?(.+?)\.(?:tar\.gz|zip)$", url)
        if archive:
            return archive.group(1)
        ref = re.search(r"[?&](?:rev|tag|branch)=([^&#]+)", url)  # uv: git = "...?rev=v0.1.2"
        if ref:
            return ref.group(1)
        if req.get("git"):
            return N_("the default branch (main)")
        return url or "PyPI"
    return None


INSTALL_COMMAND = (
    "curl -LsSf https://raw.githubusercontent.com/TheMiniMingg/QuestionMe/main/install.sh | sh"
)
"""The one-line installer (install.sh at the repository root); see docs/install.md."""

LATEST_RELEASE_URL = "https://github.com/TheMiniMingg/QuestionMe/releases/latest"


def latest_release(timeout_s: float = 5.0) -> str | None:
    """The newest release's tag (``v0.2.0``), from where GitHub's ``releases/latest`` page
    redirects; None when it cannot be read. Sends nothing but the request itself."""
    import re

    import httpx

    try:
        response = httpx.head(LATEST_RELEASE_URL, follow_redirects=False, timeout=timeout_s)
    except httpx.HTTPError:
        return None
    found = re.search(r"/releases/tag/([A-Za-z0-9._-]+)$", response.headers.get("location", ""))
    return found.group(1) if found else None


def release_number(tag: str | None) -> tuple[int, ...] | None:
    """``v0.1.2`` or ``0.2.0`` -> a tuple of numbers; None for anything that is not a
    release tag (a branch, or a commit even of digits only)."""
    import re

    if tag is None or not re.fullmatch(r"v?\d+(\.\d+)+", tag):
        return None
    return tuple(int(part) for part in tag.lstrip("v").split("."))
