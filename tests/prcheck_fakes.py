"""Shared fakes for PR-check tests: fixture paths, a scripted provider and a fake GitHub.

Generated data only. Nothing here talks to GitHub or a model provider.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from questionme.models.base import ModelRequest
from questionme.prcheck.diff import PullRequestInfo
from review_fakes import DEFAULTS, ScriptedProvider, prompt_of

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "fake" / "prcheck"
DIFF = FIXTURES / "fake_pr.diff"
PRIVATE = FIXTURES / "private"
CONFIG = PRIVATE / "questionme-pr-check.toml"
REPO = "fake-owner/fake-engine"
CONFIG_MODEL = "mock-1.0.0"


def event(name: str = "private") -> dict[str, Any]:
    return json.loads((FIXTURES / f"event_{name}.json").read_text())


def pr_info(**overrides: Any) -> PullRequestInfo:
    base: dict[str, Any] = {
        "repo": REPO,
        "number": 42,
        "title": "Cap the FAKE Kelly fraction",
        "body": "Caps position sizing at 100% of the book.",
        "head_sha": "2" * 40,
        "base_sha": "1" * 40,
        "private": True,
    }
    base.update(overrides)
    return PullRequestInfo(**base)


def _frame(r: ModelRequest) -> Mapping[str, Any]:
    return {
        "summary": "A pull request that caps the FAKE Kelly sizing fraction.",
        "claims": [
            {
                "statement": "Caps the Kelly fraction at a configurable limit",
                "kind": "documented_intent",
                "source": 0,
            },
            {
                "statement": "Changes the entry signal comparison from < to <=",
                "kind": "observed_behaviour",
                "source": 0,
            },
        ],
        "domains": ["core_reasoning"],
        "missing": [],
    }


def _hypothesize(r: ModelRequest) -> Mapping[str, Any]:
    if "Iteration 1." not in prompt_of(r):
        return {"hypotheses": []}
    return {
        "hypotheses": [
            {
                "kind": "failure_mode",
                "statement": "A negative Kelly fraction is not floored at zero",
                "stake": "The engine could size a short position when it means to skip",
                "severity": "high",
                "domains": ["core_reasoning"],
            },
            {
                "kind": "hidden_assumption",
                "statement": "Ties at the minimum close now trigger entries",
                "stake": "Flat markets could fire many more entries than before",
                "severity": "medium",
                "domains": ["core_reasoning"],
            },
        ]
    }


def _investigate(r: ModelRequest) -> Mapping[str, Any]:
    loc = "prdiff:fake-owner/fake-engine/pull/42@222222222222/files/engine/sizing.py"
    return {"calls": [{"tool": "fetch", "locator": loc, "why": "read the sizing change"}]}


def _evaluate(r: ModelRequest) -> Mapping[str, Any]:
    import re

    return {
        "status": "unresolved",
        "note": "The diff does not show the callers, so the effect cannot be read here.",
        "evidence_ids": re.findall(r"evd_[0-9a-f]+", prompt_of(r))[:1],
        "why_only_the_user_can_answer": "only the author knows how callers use the fraction",
    }


def handlers() -> dict[str, Any]:
    return {
        "frame": _frame,
        "hypothesize": _hypothesize,
        "investigate": _investigate,
        "evaluate": _evaluate,
        "ask": DEFAULTS["ask"],
    }


def provider() -> ScriptedProvider:
    return ScriptedProvider(handlers())


# --------------------------------------------------------------------------------------
# A fake GitHub REST API
# --------------------------------------------------------------------------------------


@dataclass
class FakeGitHub:
    """Answers the few REST calls the PR check makes. Records every request."""

    repo: str = REPO
    private: bool | None = True
    diff: str = field(default_factory=lambda: DIFF.read_text())
    comments: list[dict[str, Any]] = field(default_factory=list)
    requests: list[httpx.Request] = field(default_factory=list)
    scopes: str | None = None
    next_id: int = 1000

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        base = f"/repos/{self.repo}"
        headers = {"x-oauth-scopes": self.scopes} if self.scopes is not None else {}
        if request.method == "GET" and path == base:
            body: dict[str, Any] = {"full_name": self.repo}
            if self.private is not None:
                body["private"] = self.private
            return httpx.Response(200, json=body, headers=headers)
        if request.method == "GET" and path == f"{base}/pulls/42":
            if request.headers.get("accept") == "application/vnd.github.diff":
                return httpx.Response(200, text=self.diff, headers=headers)
            pr = event()["pull_request"]
            return httpx.Response(200, json=pr, headers=headers)
        if path.endswith("/comments") and request.method == "GET":
            page = int(request.url.params.get("page", "1"))
            items = self.comments if page == 1 else []
            if "/issues/42/" in path:
                items = [c for c in items if c["issue_url"].endswith("/42")]
            return httpx.Response(200, json=items, headers=headers)
        if request.method == "POST" and path == f"{base}/issues/42/comments":
            body = json.loads(request.content)
            self.next_id += 1
            comment = {
                "id": self.next_id,
                "body": body["body"],
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "issue_url": f"https://api.github.com{base}/issues/42",
            }
            self.comments.append(comment)
            return httpx.Response(201, json=comment)
        if request.method == "PATCH" and path.startswith(f"{base}/issues/comments/"):
            cid = int(path.rsplit("/", 1)[-1])
            for c in self.comments:
                if c["id"] == cid:
                    c["body"] = json.loads(request.content)["body"]
                    return httpx.Response(200, json=c)
            return httpx.Response(404, json={})
        return httpx.Response(404, json={"message": "not found"})

    def writes(self) -> list[httpx.Request]:
        return [r for r in self.requests if r.method != "GET"]

    def diff_fetched(self) -> bool:
        return any(r.headers.get("accept") == "application/vnd.github.diff" for r in self.requests)


def passed_exam(domain: Any, model: str) -> Any:
    from questionme.schemas import ExamResult

    return ExamResult(
        id=ExamResult.make_id(),
        domain=domain,
        pack_ref="core_reasoning@0.1.0",
        provider="mock",
        model=model,
        seed=1,
        items_total=10,
        items_correct=10,
        pass_threshold=0.8,
        passed=True,
        exam_version=current_exam_version(domain),
    )


def current_exam_version(domain: Any) -> str | None:
    """The installed pack's current exam fingerprint for ``domain`` (``None`` if none), so
    a fake exam run counts the way a real one on today's exam would."""
    from questionme.exams.standing import builtin_exams

    info = builtin_exams().get(domain)
    return info.version if info is not None else None


def private_repo(tmp: Path, *, exams: bool = True, extra_toml: str = "") -> Path:
    """A copy of the fake private repo in ``tmp``; returns its config file.

    With ``exams`` the mock model has passed the core reasoning exam, so the competence gate
    lets core reasoning questions through.
    """
    import shutil

    from questionme.schemas import Domain

    dest = tmp / "private-repo"
    shutil.copytree(PRIVATE, dest)
    if exams:
        # Exams are recorded per model as configured (the fixture config's model name).
        result = passed_exam(Domain.CORE_REASONING, CONFIG_MODEL)
        (dest / "exam-results.json").write_text(f"[{result.model_dump_json()}]")
    if extra_toml:
        cfg = dest / "questionme-pr-check.toml"
        cfg.write_text(cfg.read_text() + "\n" + extra_toml)
    return dest / "questionme-pr-check.toml"
