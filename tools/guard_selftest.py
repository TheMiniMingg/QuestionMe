#!/usr/bin/env python3
"""Prove the privacy guards block a planted key and a planted data file.

Builds a throwaway git repo with this repo's guard configs, then plants:

* a key: an Anthropic-format API key, freshly random each run;
* a data file: a CSV of real-looking tickers and prices;
* a database: a SQLite file.

and checks that each one, on its own, is blocked by:

* the pre-commit layer: ``pre-commit run`` with .pre-commit-config.yaml
  (gitleaks, detect-private-key and tools/check_data_files.py), and
* the CI layer: the commands .github/workflows/guards.yml runs on a pushed
  branch (``gitleaks git`` and ``check_data_files.py --commits``).

It also checks that a clean commit passes both, so a failure means the guard
caught the plant, not that the guard is broken.

Usage: guard_selftest.py [--layer pre-commit|ci|all]
Needs git and gitleaks on PATH, plus pre-commit for the pre-commit layer.
Nothing is written inside this repo; the scratch repo lives in a temp folder.
"""

from __future__ import annotations

import argparse
import os
import secrets
import shutil
import sqlite3
import string
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD_FILES = (
    ".pre-commit-config.yaml",
    ".gitleaks.toml",
    ".gitignore",
    "tools/check_data_files.py",
)

_GIT_ENV = {
    "GIT_AUTHOR_NAME": "guard-selftest",
    "GIT_AUTHOR_EMAIL": "selftest@example.invalid",
    "GIT_COMMITTER_NAME": "guard-selftest",
    "GIT_COMMITTER_EMAIL": "selftest@example.invalid",
}


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, **_GIT_ENV}
    # Never let a real global hook or template leak into the scratch repo.
    env.pop("GIT_DIR", None)
    env.pop("GIT_WORK_TREE", None)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)  # noqa: S603


def _git(repo: Path, *args: str) -> None:
    result = _run(["git", *args], repo)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{result.stderr}")


def fake_anthropic_key() -> str:
    """A random string in Anthropic's key format. Never a working key."""
    alphabet = string.ascii_letters + string.digits
    return "sk-ant-" + "api03-" + "".join(secrets.choice(alphabet) for _ in range(93)) + "AA"


def plant_key(repo: Path) -> list[str]:
    path = repo / "src" / "settings.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'ANTHROPIC_API_KEY = "{fake_anthropic_key()}"\n')
    return ["src/settings.py"]


def plant_csv(repo: Path) -> list[str]:
    symbols = ["AA" + "PL", "MS" + "FT", "NV" + "DA", "SP" + "Y", "TS" + "LA"]
    rows = ["symbol,date,close"] + [
        f"{s},2026-11-{20 + i},{150.5 + 7 * i:.2f}" for i, s in enumerate(symbols)
    ]
    path = repo / "examples" / "quotes.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n")
    return ["examples/quotes.csv"]


def plant_db(repo: Path) -> list[str]:
    path = repo / "questionme.db"
    with sqlite3.connect(path) as conn:
        conn.execute("create table answers (id integer primary key, body text)")
        conn.execute("insert into answers (body) values ('a private answer')")
    conn.close()
    return ["questionme.db"]


def clean_change(repo: Path) -> list[str]:
    path = repo / "src" / "hello.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('hello')\n")
    return ["src/hello.py"]


def make_repo(base: Path) -> tuple[Path, str]:
    repo = base / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "commit.gpgsign", "false")
    _git(repo, "config", "core.hooksPath", ".git/hooks")
    for rel in GUARD_FILES:
        dest = repo / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / rel, dest)
    (repo / "README.md").write_text("scratch repo for guard_selftest\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--no-verify", "-m", "guards")
    head = _run(["git", "rev-parse", "HEAD"], repo).stdout.strip()
    return repo, head


def stage(repo: Path, paths: list[str]) -> None:
    # -f: the .gitignore would hide some plants; the guards must not rely on it.
    _git(repo, "add", "-f", *paths)


def pre_commit_blocks(repo: Path, base: str, paths: list[str]) -> tuple[bool, str]:
    stage(repo, paths)
    result = _run(["pre-commit", "run"], repo)
    return result.returncode != 0, result.stdout + result.stderr


def ci_blocks(repo: Path, base: str, paths: list[str]) -> tuple[bool, str]:
    stage(repo, paths)
    _git(repo, "commit", "-q", "--no-verify", "-m", "plant")
    gitleaks = _run(
        [
            "gitleaks",
            "git",
            "--config",
            ".gitleaks.toml",
            "--redact",
            "--no-banner",
            f"--log-opts={base}..HEAD",
            ".",
        ],
        repo,
    )
    data = _run([sys.executable, "tools/check_data_files.py", "--commits", f"{base}..HEAD"], repo)
    output = f"gitleaks exit {gitleaks.returncode}\n{gitleaks.stdout}{gitleaks.stderr}\n"
    output += f"check_data_files exit {data.returncode}\n{data.stderr}"
    for result in (gitleaks, data):
        if result.returncode not in (0, 1):
            raise RuntimeError(f"guard crashed instead of deciding:\n{output}")
    return gitleaks.returncode != 0 or data.returncode != 0, output


Layer = Callable[[Path, str, list[str]], tuple[bool, str]]
PLANTS: dict[str, Callable[[Path], list[str]]] = {
    "planted key": plant_key,
    "planted market-data CSV": plant_csv,
    "planted SQLite database": plant_db,
}


def run_layer(name: str, layer: Layer, workdir: Path, verbose: bool) -> bool:
    ok = True
    cases: list[tuple[str, Callable[[Path], list[str]], bool]] = [
        ("clean change", clean_change, False)
    ]
    cases += [(label, plant, True) for label, plant in PLANTS.items()]
    for label, plant, should_block in cases:
        case_dir = Path(tempfile.mkdtemp(dir=workdir))
        repo, base = make_repo(case_dir)
        blocked, output = layer(repo, base, plant(repo))
        passed = blocked == should_block
        ok &= passed
        verdict = "blocked" if blocked else "allowed"
        expected = "blocked" if should_block else "allowed"
        mark = "PASS" if passed else "FAIL"
        print(f"  [{mark}] {name}: {label} was {verdict} (expected {expected})")
        if verbose or not passed:
            print("      " + output.replace("\n", "\n      ").rstrip())
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Prove the privacy guards block planted keys and data."
    )
    parser.add_argument("--layer", choices=["pre-commit", "ci", "all"], default="all")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    layers: list[tuple[str, Layer, str]] = []
    if args.layer in ("pre-commit", "all"):
        layers.append(("pre-commit", pre_commit_blocks, "pre-commit"))
    if args.layer in ("ci", "all"):
        layers.append(("ci", ci_blocks, "gitleaks"))
    for _, _, tool in layers:
        if shutil.which(tool) is None:
            print(f"guard_selftest: {tool} is not on PATH", file=sys.stderr)
            return 2

    ok = True
    with tempfile.TemporaryDirectory(prefix="questionme-guard-selftest-") as tmp:
        for name, layer, _ in layers:
            print(f"{name} layer:")
            ok &= run_layer(name, layer, Path(tmp), args.verbose)
    print("All guards held." if ok else "A guard did not behave as expected.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
