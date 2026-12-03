"""The GitHub Action's entry point (``questionme pr-check action``).

Order matters, so that nothing is spent or shown where it should not be:

1. Read the config and the event. A pull request from a fork is skipped (GitHub gives
   forks no secrets, and their author controls the diff).
2. Check visibility. On a public repository, or when visibility cannot be confirmed, the
   check stops before reading the diff unless the config sets ``allow_public = true``.
3. Fetch the diff (or read it from a file), run the stateless review.
4. Post or update one comment, or in dry-run mode only write it to a file.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from questionme.models.base import ModelProvider
from questionme.prcheck.comment import compose
from questionme.prcheck.config import PRCheckConfig, PRCheckConfigError
from questionme.prcheck.diff import DiffError, PullRequestInfo
from questionme.prcheck.github_api import GitHubAPIError, GitHubClient, parse_time
from questionme.prcheck.run import PRCheckResult, run_pr_check
from questionme.schemas import ReviewStatus

DEFAULT_COMMENT_AUTHOR = "github-actions[bot]"


@dataclass
class ActionOptions:
    config: PRCheckConfig
    event: dict[str, Any]
    repo: str
    token: str | None = None
    diff_text: str | None = None
    """Read the diff from here instead of the API (offline runs and the self-test)."""
    dry_run: bool = False
    out_dir: Path | None = None
    comment_author: str = DEFAULT_COMMENT_AUTHOR
    api_url: str = "https://api.github.com"
    provider: ModelProvider | None = None
    transport: Any | None = None


@dataclass
class ActionOutcome:
    status: str
    """``posted``, ``dry_run``, ``skipped`` or ``failed``."""
    reason: str
    questions: int = 0
    comment: str | None = None
    comment_file: Path | None = None
    result: PRCheckResult | None = field(default=None, repr=False)

    @property
    def exit_code(self) -> int:
        return 1 if self.status == "failed" else 0


def pr_from_event(event: dict[str, Any], repo: str) -> PullRequestInfo:
    pr = event.get("pull_request")
    if not isinstance(pr, dict) or not isinstance(pr.get("number"), int):
        raise ValueError(
            "the event has no pull request; run this Action on pull_request events only"
        )
    base = pr.get("base") or {}
    head = pr.get("head") or {}
    repository = event.get("repository") or {}
    private = repository.get("private")
    return PullRequestInfo(
        repo=repo,
        number=int(pr["number"]),
        title=str(pr.get("title") or ""),
        body=str(pr.get("body") or ""),
        author=(pr.get("user") or {}).get("login"),
        base_ref=base.get("ref"),
        head_ref=head.get("ref"),
        base_sha=base.get("sha"),
        head_sha=head.get("sha"),
        updated_at=parse_time(pr.get("updated_at")),
        private=private if isinstance(private, bool) else None,
    )


def from_fork(event: dict[str, Any]) -> bool:
    pr = event.get("pull_request") or {}
    head = ((pr.get("head") or {}).get("repo") or {}).get("full_name")
    base = ((pr.get("base") or {}).get("repo") or {}).get("full_name")
    return not head or head != base


def run_action(opts: ActionOptions) -> ActionOutcome:
    """Run the check; every expected failure ends as a ``failed`` outcome, never a crash."""
    try:
        return _run(opts)
    except (
        GitHubAPIError,
        PRCheckConfigError,
        DiffError,
        ValueError,
        OSError,
        httpx.HTTPError,
    ) as exc:
        return ActionOutcome("failed", f"{type(exc).__name__}: {exc}")


def _run(opts: ActionOptions) -> ActionOutcome:
    if not opts.comment_author:
        return ActionOutcome("failed", "comment-author must name the account that posts")
    try:
        pr = pr_from_event(opts.event, opts.repo)
    except ValueError as exc:
        return ActionOutcome("failed", str(exc))
    if from_fork(opts.event):
        return ActionOutcome(
            "skipped",
            "the pull request comes from a fork or its source repository is gone; the check "
            "only runs on branches of this repository",
        )

    client: GitHubClient | None = None
    if opts.diff_text is None or not opts.dry_run:
        client = GitHubClient(opts.repo, opts.token, api_url=opts.api_url, transport=opts.transport)
    try:
        private = pr.private
        if client is not None:
            api_private = client.repo_private()
            # Both must agree it is private; any public or unknown answer counts as public.
            private = bool(api_private) and private is not False
        if private is not True and not opts.config.comment.allow_public:
            return ActionOutcome(
                "skipped",
                "the repository is public (or its visibility could not be confirmed), and "
                "PR comments are only posted on private repositories; set allow_public = "
                "true under [comment] to allow it",
            )
        if client is not None and opts.diff_text is None:
            pr = _merge(client.pull(pr.number), pr)
            diff_text = client.diff(pr.number)
        else:
            diff_text = opts.diff_text or ""

        result = run_pr_check(pr, diff_text, opts.config, provider=opts.provider)
        if result.review.status is not ReviewStatus.DONE:
            return ActionOutcome(
                "failed",
                f"the review ended as {result.review.status.value}: "
                f"{result.review.error or 'no reason given'}",
                result=result,
            )
        payload = result.payload()
        body = compose(payload, show_settled=opts.config.comment.show_findings, notes=result.notes)
        comment_file = None
        if opts.out_dir is not None:
            opts.out_dir.mkdir(parents=True, exist_ok=True)
            comment_file = opts.out_dir / "questionme-pr-check.md"
            comment_file.write_text(body, encoding="utf-8")
        count = len(payload.questions)
        if opts.dry_run or client is None:
            return ActionOutcome(
                "dry_run", "not posted (dry run)", count, body, comment_file, result
            )
        client.upsert_comment(pr.number, body, author=opts.comment_author)
        return ActionOutcome("posted", "comment posted", count, body, comment_file, result)
    finally:
        if client is not None:
            client.close()


def _merge(api: PullRequestInfo, event: PullRequestInfo) -> PullRequestInfo:
    """API data, but keep the event's visibility answer (checked separately)."""
    api.private = event.private
    return api


def write_outputs(outcome: ActionOutcome, environ: dict[str, str] | None = None) -> None:
    """Set the step's outputs and summary line (never the comment text itself)."""
    env = os.environ if environ is None else environ
    output = env.get("GITHUB_OUTPUT")
    if output:
        with Path(output).open("a", encoding="utf-8") as fh:
            fh.write(f"status={outcome.status}\n")
            fh.write(f"questions={outcome.questions}\n")
            if outcome.comment_file is not None:
                fh.write(f"comment-file={outcome.comment_file}\n")
    summary = env.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as fh:
            fh.write(
                f"QuestionMe PR check: {outcome.status}, {outcome.questions} question(s). "
                f"{' '.join(outcome.reason.split())[:300]}\n"
            )


def load_event(path: Path | str) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("the event file is not a JSON object")
    return data
