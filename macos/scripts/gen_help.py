#!/usr/bin/env python3
"""Writes macos/Sources/QuestionMeCore/HelpText.swift: the help manual
(src/questionme/help/manual.en.md and manual.zh-CN.md) as Swift strings, so the Mac app's
Help works with no network and no page server, in the version the app was built with.

    python3 macos/scripts/gen_help.py           # after changing either manual
    python3 macos/scripts/gen_help.py --check   # exit 1 if HelpText.swift is out of date

tests/macos/test_help.py fails when HelpText.swift does not match the manual.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANUALS = {
    "en": ROOT / "src" / "questionme" / "help" / "manual.en.md",
    "zhCN": ROOT / "src" / "questionme" / "help" / "manual.zh-CN.md",
}
OUT = ROOT / "macos" / "Sources" / "QuestionMeCore" / "HelpText.swift"
#: Ends a Swift raw multi-line string; a manual must not contain it.
CLOSER = '"""#'


def _reader():
    """The Python reader (src/questionme/help/__init__.py), loaded by its path: it needs only
    the standard library, so this script runs with any python3."""
    path = ROOT / "src" / "questionme" / "help" / "__init__.py"
    spec = importlib.util.spec_from_file_location("questionme_help_reader", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up while loading
    spec.loader.exec_module(module)
    return module


def shape(manual) -> list[str]:
    """What the Python reader saw, one line per section (the introduction first): each block's
    kind and the length of its text in code points. The app's tests read the manual with the
    Swift reader and compare (macos/Tests: HelpManualTests), so the two readers agree."""

    def block(b) -> str:
        if b.kind in ("bullets", "numbered"):
            return f"{b.kind}:" + "+".join(str(len(item)) for item in b.items)
        if b.kind == "table":
            return "table:" + "/".join("+".join(str(len(c)) for c in row) for row in b.rows)
        return f"{b.kind}:{len(b.text)}"

    lines = ["intro " + " ".join(block(b) for b in manual.intro)]
    lines += [s.id + " " + " ".join(block(b) for b in s.blocks) for s in manual.sections]
    return lines


def swift_source() -> str:
    parts = [
        "// The help manual, written by macos/scripts/gen_help.py from",
        "// src/questionme/help/manual.en.md and manual.zh-CN.md. Do not edit it here: change",
        "// the manual, then run the script (tests/macos/test_help.py checks they match).",
        "",
        "public enum HelpText {",
    ]
    reader = _reader()
    shapes: list[str] = []
    for name, path in MANUALS.items():
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
        if CLOSER in text:
            raise SystemExit(f"{path} contains {CLOSER}, which would end the Swift string")
        parts += [f"    public static let {name} = #" + '"""', text, CLOSER, ""]
        lines = shape(reader.parse(text))
        shapes += [
            f"    /// How the Python reader reads `{name}` (for the app's tests).",
            f"    public static let {name}Shape: [String] = [",
            *(f'        "{line}",' for line in lines),
            "    ]",
            "",
        ]
    parts += shapes
    parts[-1] = "}"
    return "\n".join(parts) + "\n"


def main(argv: list[str]) -> int:
    wanted = swift_source()
    name = OUT.relative_to(ROOT) if OUT.is_relative_to(ROOT) else OUT
    if "--check" in argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != wanted:
            print(f"{name} is out of date: run macos/scripts/gen_help.py")
            return 1
        return 0
    OUT.write_text(wanted, encoding="utf-8")
    print(f"wrote {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
