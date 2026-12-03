"""Calculation sandbox (W5). The contract is in sandbox/base.py; see docs/calc.md."""

from questionme.sandbox.base import (
    CalcRegistry,
    CalcRequest,
    CalcResult,
    CodeOrigin,
    SandboxError,
    SandboxRunner,
)
from questionme.sandbox.isolation import Isolation, best_available
from questionme.sandbox.runner import InProcessRunner, SubprocessSandbox, default_runner

__all__ = [
    "CalcRegistry",
    "CalcRequest",
    "CalcResult",
    "CodeOrigin",
    "InProcessRunner",
    "Isolation",
    "SandboxError",
    "SandboxRunner",
    "SubprocessSandbox",
    "best_available",
    "default_runner",
]
