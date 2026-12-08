"""The sample questions page the README's pictures of the window are taken from
(macos/scripts/sample_page.py, run by the mac app workflow before `--readme-pictures`)
starts in both languages and shows the questions the pictures open, so a break shows here
on Linux instead of only in the macOS job."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "macos" / "scripts" / "sample_page.py"


@pytest.mark.parametrize(
    ("language", "words"),
    [
        ("en", ["I couldn&#x27;t read FRED", "computed ad hoc", "Export"]),
        ("zh-CN", ["我无法读取 FRED", "临时计算", "导出"]),
    ],
)
def test_the_sample_page_serves_the_pictured_questions(
    tmp_path: Path, language: str, words: list[str]
) -> None:
    out = tmp_path / "page.json"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.Popen(
        [sys.executable, str(SCRIPT), language, str(tmp_path / "examples"), str(out)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
    )
    try:
        for _ in range(240):
            if (out.exists() and out.stat().st_size) or proc.poll() is not None:
                break
            time.sleep(0.5)
        if not (out.exists() and out.stat().st_size):
            proc.kill()
            logged = proc.communicate(timeout=10)[0].decode(errors="replace")
            pytest.fail(f"the sample page did not start:\n{logged}")
        page = json.loads(out.read_text())
        assert page["question"] != page["source"]
        assert page["open"] == 5  # what the sidebar's count in the pictures shows
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        opener.open(page["url"], timeout=30).read()
        base = page["url"].split("/login")[0]
        shown = opener.open(f"{base}/?q={page['question']}", timeout=30).read().decode()
        picked = opener.open(f"{base}/?q={page['source']}", timeout=30).read().decode()
        for word in words:
            assert word in shown + picked, word
        # The source check's question is listed first, above the critical one.
        first = shown.find(words[0])
        assert 0 <= first < shown.find("backtest.py"), "the source question is not first"
    finally:
        proc.kill()
        proc.wait(timeout=10)
