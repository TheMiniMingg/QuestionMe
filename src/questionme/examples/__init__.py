"""Example projects with fake data, for trying QuestionMe end to end.

Each example is a folder with ``example.toml`` (what it is, how to review it, and the issues
planted in it on purpose) and ``project/`` (what a review reads). The answer key stays
outside ``project/`` so a review never sees it. All tickers, companies and numbers are made
up; ``scripts/generate_examples.py`` rebuilds the data files.
"""

from __future__ import annotations

import shutil
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from questionme.i18n import tr
from questionme.schemas import TargetKind

ROOT = Path(__file__).resolve().parent


class ExampleError(RuntimeError):
    pass


@dataclass(frozen=True)
class Planted:
    """An issue put in the example on purpose, and the pack check that covers it."""

    check: str
    what: str
    where: str


@dataclass(frozen=True)
class Example:
    name: str
    title: str
    summary: str
    kind: TargetKind
    tags: tuple[str, ...]
    intent: str
    angle: str
    planted: tuple[Planted, ...] = field(default=())

    @property
    def project(self) -> Path:
        """The files a review reads."""
        return ROOT / self.name / "project"

    def review_args(self, path: Path | str) -> list[str]:
        """``questionme review`` arguments for a copy of this example at ``path``."""
        args = ["review", str(path), "--kind", self.kind.value]
        for tag in self.tags:
            args += ["--tag", tag]
        return [*args, "--intent", self.intent, "--angle", self.angle]


def _load(folder: Path) -> Example:
    meta = tomllib.loads((folder / "example.toml").read_text(encoding="utf-8"))
    if meta["name"] != folder.name:
        raise ExampleError(f"{folder}/example.toml names {meta['name']!r}")
    return Example(
        name=meta["name"],
        title=meta["title"],
        summary=meta["summary"],
        kind=TargetKind(meta["kind"]),
        tags=tuple(meta["tags"]),
        intent=meta["intent"],
        angle=meta["angle"],
        planted=tuple(Planted(**p) for p in meta.get("planted", [])),
    )


def list_examples() -> list[Example]:
    folders = sorted(p.parent for p in ROOT.glob("*/example.toml"))
    return [_load(f) for f in folders if (f / "project").is_dir()]


def get_example(name: str) -> Example:
    for ex in list_examples():
        if ex.name == name:
            return ex
    names = ", ".join(e.name for e in list_examples())
    raise ExampleError(
        tr("no example named {name} (examples: {names})", name=repr(name), names=names)
    )


def copy_example(name: str, dest: Path) -> Path:
    """Copy an example's project files to ``dest`` (which must not exist or be empty).

    Only ``project/`` is copied, so the answer key does not end up where a review reads.
    """
    ex = get_example(name)
    dest = dest.expanduser().resolve()
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ExampleError(tr("{dest} already exists and is not an empty folder", dest=dest))
    shutil.copytree(
        ex.project,
        dest,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )
    return dest
