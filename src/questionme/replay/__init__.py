"""Replay: review a past moment with only what was knowable then, and score the questions
against what happened later. See ``docs/replay.md``."""

from questionme.replay.cases import (
    AnswerKey,
    ContextFact,
    ExpectedProblem,
    ReplayCase,
    ReplayInput,
)
from questionme.replay.pointintime import (
    AsOfRule,
    NotAsOfError,
    PointInTimeConnector,
    Provenance,
    chain,
    chain_args,
    clip_day,
    clip_until,
    drop_keys,
    keep_rows,
    only_keys,
    refuse_args,
    scan_for_leaks,
)
from questionme.replay.recorded import (
    RecordedBundle,
    RecordedConnector,
    RecordingConnector,
)
from questionme.replay.run import ReplayRun, ReplaySetup, run_replay
from questionme.replay.score import (
    Judgements,
    ReplayReport,
    TermMatcher,
    render_report,
    score_all,
    score_case,
)

__all__ = [
    "AnswerKey",
    "AsOfRule",
    "ContextFact",
    "ExpectedProblem",
    "Judgements",
    "NotAsOfError",
    "PointInTimeConnector",
    "Provenance",
    "RecordedBundle",
    "RecordedConnector",
    "RecordingConnector",
    "ReplayCase",
    "ReplayInput",
    "ReplayReport",
    "ReplayRun",
    "ReplaySetup",
    "TermMatcher",
    "chain",
    "chain_args",
    "clip_day",
    "clip_until",
    "drop_keys",
    "keep_rows",
    "only_keys",
    "refuse_args",
    "render_report",
    "run_replay",
    "scan_for_leaks",
    "score_all",
    "score_case",
]
