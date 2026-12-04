"""Sandbox runners for tested calculations.

:class:`SubprocessSandbox` runs each calculation in a fresh worker process inside the
strongest OS isolation available (see ``isolation.py``), with an in-process guard as a
second layer, a wall-clock timeout that kills the whole process group, CPU, memory and
file-size limits, and a throwaway scratch folder in the data directory (never inside a git
working tree). :class:`InProcessRunner` runs tested functions in the caller's process and
labels results ``sandboxed=False``.

Model-written code (roadmap step 6) runs only in :class:`SubprocessSandbox`, only under an
OS isolation layer (never the plain-process fallback), and with that layer in its strict
mode: reads limited to the Python installation (see ``isolation.py``). Its results carry
``origin=model_written``. :class:`InProcessRunner` always refuses it.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path

from questionme.config.paths import data_dir, ensure_outside_git
from questionme.i18n import N_
from questionme.sandbox import model_code
from questionme.sandbox.base import (
    CalcRegistry,
    CalcRequest,
    CalcResult,
    CodeOrigin,
    SandboxError,
)
from questionme.sandbox.isolation import (
    DEFAULT_DOCKER_IMAGE,
    Isolation,
    StrictPaths,
    available,
    best_available,
    default_hide_paths,
    default_keep_paths,
    linux_hide_plan,
    safe_keep_paths,
    wrap_command,
)
from questionme.schemas import new_id, utcnow

#: Time allowed on top of a request's timeout for the worker to start and import.
STARTUP_ALLOWANCE_S = 20.0
MAX_OUTPUT_BYTES = 32 * 1024 * 1024

_MODEL_WRITTEN_REFUSAL = "model-written code runs only in the isolated sandbox runner"


def _refuse_untested(request: CalcRequest) -> None:
    if request.origin is not CodeOrigin.TESTED or request.code is not None:
        raise SandboxError(_MODEL_WRITTEN_REFUSAL)


def _check_model_request(request: CalcRequest) -> None:
    """A model-written request names its code by hash and carries the code; a tested one
    carries none."""
    if request.origin is CodeOrigin.TESTED:
        if request.code is not None:
            raise SandboxError("a tested calculation request must not carry code")
        return
    if not request.code:
        raise SandboxError("a model-written calculation request needs its code")
    if request.function != model_code.function_name(request.code):
        raise SandboxError(
            "a model-written calculation runs under model.code_<hash of its code>, "
            f"expected {model_code.function_name(request.code)!r}"
        )


def _new_run_id() -> str:
    return new_id("calc")[5:]


def _clip(text: str, limit: int = 2000) -> str:
    text = text.strip()
    return text if len(text) <= limit else "..." + text[-limit:]


class SubprocessSandbox:
    """Run tested calculations in an isolated worker process.

    ``isolation`` is ``"auto"`` (the strongest available) or a specific backend. With
    ``require_isolation`` the runner refuses to fall back to a plain process.
    ``extra_paths`` and ``extra_modules`` are imported by the worker before it runs, so a
    host (or a test) can register more calculations.

    ``allow_model_code`` lets requests with ``origin=model_written`` run, and only when an
    OS isolation layer applies; the worker then runs in strict mode (reads limited to the
    Python installation, private folders hidden). ``strict_isolation`` applies strict mode
    to tested functions as well.
    """

    def __init__(
        self,
        *,
        isolation: Isolation | str = "auto",
        require_isolation: bool = False,
        memory_mb: int = 2048,
        docker_image: str = DEFAULT_DOCKER_IMAGE,
        registry: CalcRegistry | None = None,
        plugins: bool = True,
        extra_paths: Sequence[str] = (),
        extra_modules: Sequence[str] = (),
        python: str | None = None,
        scratch_root: Path | None = None,
        audit_guard: bool = True,
        startup_allowance_s: float = STARTUP_ALLOWANCE_S,
        allow_model_code: bool = True,
        strict_isolation: bool = False,
    ) -> None:
        if isolation == "auto":
            iso = best_available(docker_image)
        else:
            iso = Isolation(isolation)
            if not available(iso, docker_image):
                raise SandboxError(f"sandbox isolation {iso.value!r} is not available here")
        if require_isolation and iso is Isolation.PROCESS:
            raise SandboxError(
                "no OS sandbox is available (macOS sandbox-exec, Linux user namespaces or "
                "the questionme-sandbox Docker image)"
            )
        self.isolation = iso
        self.memory_mb = memory_mb
        self.docker_image = docker_image
        self.registry = registry
        self.plugins = plugins
        self.extra_paths = [str(Path(p).resolve()) for p in extra_paths]
        self.extra_modules = list(extra_modules)
        self.python = python or sys.executable
        self._scratch_root = scratch_root
        self._audit_guard = audit_guard
        self.startup_allowance_s = startup_allowance_s
        self.allow_model_code = allow_model_code
        self.strict_isolation = strict_isolation
        """Run tested functions in strict mode too (model-written code always is)."""

    @property
    def sandboxed(self) -> bool:
        """True when an OS isolation layer applies (not just the in-process guard)."""
        return self.isolation is not Isolation.PROCESS

    @property
    def accepts_model_code(self) -> bool:
        """True when model-written code may run here: allowed, and OS-isolated."""
        return self.allow_model_code and self.sandboxed and self._audit_guard

    def _scratch_base(self) -> Path:
        base = self._scratch_root or (data_dir() / "sandbox")
        base = ensure_outside_git(base, N_("sandbox scratch folder"))
        base.mkdir(mode=0o700, parents=True, exist_ok=True)
        return base

    def run(self, request: CalcRequest) -> CalcResult:
        _check_model_request(request)
        model = request.origin is CodeOrigin.MODEL_WRITTEN
        if model and not self.accepts_model_code:
            raise SandboxError(
                "model-written code needs an OS sandbox (macOS sandbox-exec, Linux user "
                "namespaces or the questionme-sandbox Docker image) and is switched off here"
                if self.allow_model_code
                else "model-written code is switched off (settings: sandbox.model_code)"
            )
        run_id = _new_run_id()
        started_at = utcnow()
        t0 = time.monotonic()

        def result(**kw: object) -> CalcResult:
            return CalcResult(
                run_id=run_id,
                function=request.function,
                origin=request.origin,
                inputs=request.inputs,
                sandboxed=self.sandboxed,
                started_at=started_at,
                duration_ms=int((time.monotonic() - t0) * 1000),
                **kw,  # type: ignore[arg-type]
            )

        if model:
            check = model_code.check_code(request.code or "")
            if not check.ok:
                return result(ok=False, error=check.error)
        elif self.registry is not None and request.function not in self.registry:
            return result(ok=False, error=f"no tested calculation named {request.function!r}")
        scratch = os.path.realpath(tempfile.mkdtemp(prefix=f"{run_id}-", dir=self._scratch_base()))
        try:
            return self._run_in(scratch, request, run_id, result)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def _run_in(self, scratch: str, request: CalcRequest, run_id: str, result) -> CalcResult:
        docker = self.isolation is Isolation.DOCKER
        if docker:
            os.chmod(scratch, 0o777)  # noqa: S103 - the container's unprivileged user writes here
        nonce = secrets.token_hex(16)
        model = request.origin is CodeOrigin.MODEL_WRITTEN
        payload = {
            "nonce": nonce,
            "code": request.code if model else None,
            "function": request.function,
            "inputs": request.inputs,
            "scratch": "/scratch" if docker else scratch,
            "timeout_s": request.timeout_s,
            "memory_mb": self.memory_mb,
            "plugins": self.plugins,
            "extra_paths": [] if docker else self.extra_paths,
            "extra_modules": [] if docker else self.extra_modules,
            "guard": self._audit_guard,
        }
        worker = [self.python, "-I", "-B", "-m", "questionme.sandbox.worker"]
        name = f"qm-sandbox-{run_id}" if docker else None
        strict = None
        if (model or self.strict_isolation) and not docker:
            hide = default_hide_paths()
            strict = StrictPaths(
                keep=(*safe_keep_paths(default_keep_paths(self.extra_paths), hide), scratch),
                hide=hide,
            )
        cmd = wrap_command(
            self.isolation,
            worker,
            scratch,
            docker_image=self.docker_image,
            docker_name=name,
            memory_mb=self.memory_mb,
            strict=strict,
        )
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": scratch,
            "TMPDIR": scratch,
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "PYTHONHASHSEED": "0",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
            "MPLCONFIGDIR": scratch,
        }
        if strict is not None and self.isolation is Isolation.LINUX_NAMESPACES:
            env["QM_PLAN"] = linux_hide_plan(strict.hide, strict.keep, links=(self.python,))
        if docker:
            env["PATH"] = os.environ.get("PATH", env["PATH"])
            env["HOME"] = os.environ.get("HOME", scratch)
            env.pop("TMPDIR")
            for key in ("DOCKER_HOST", "DOCKER_CONFIG", "DOCKER_CONTEXT"):
                if key in os.environ:
                    env[key] = os.environ[key]
        proc = subprocess.Popen(  # noqa: S603 - argv built in code, no shell
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=scratch,
            env=env,
            start_new_session=True,
        )
        try:
            out, err = proc.communicate(
                json.dumps(payload).encode(), timeout=request.timeout_s + self.startup_allowance_s
            )
        except subprocess.TimeoutExpired:
            self._kill(proc, name)
            proc.communicate()
            return result(ok=False, error=f"timed out after {request.timeout_s:g}s")
        if len(out) > MAX_OUTPUT_BYTES:
            return result(ok=False, error="output too large")
        resp = None
        for line in reversed(out.decode("utf-8", "replace").strip().splitlines()):
            try:
                cand = json.loads(line)
            except ValueError:
                continue
            if isinstance(cand, dict) and cand.get("nonce") == nonce:
                resp = cand
                break
        if not isinstance(resp, dict):
            detail = _clip(err.decode("utf-8", "replace")) or f"exit code {proc.returncode}"
            if proc.returncode is not None and proc.returncode < 0:
                detail = f"killed by signal {-proc.returncode}; " + detail
            return result(ok=False, error=f"sandbox worker failed: {detail}")
        return result(
            ok=bool(resp.get("ok")),
            outputs=resp.get("outputs") if resp.get("ok") else None,
            error=None if resp.get("ok") else str(resp.get("error") or "unknown error"),
            function_version=resp.get("function_version"),
        )

    @staticmethod
    def _kill(proc: subprocess.Popen[bytes], docker_name: str | None) -> None:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(proc.pid, signal.SIGKILL)
        if docker_name:
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                subprocess.run(  # noqa: S603
                    [shutil.which("docker") or "docker", "kill", docker_name],
                    capture_output=True,
                    timeout=15,
                    check=False,
                )


class InProcessRunner:
    """Runs tested functions in this process. Fast, but not isolated: ``sandboxed=False``."""

    isolation = Isolation.PROCESS
    sandboxed = False

    def __init__(self, registry: CalcRegistry | None = None) -> None:
        if registry is None:
            from questionme.calc import registry as make_registry

            registry = make_registry()
        self.registry = registry

    def run(self, request: CalcRequest) -> CalcResult:
        _refuse_untested(request)
        started_at = utcnow()
        t0 = time.monotonic()
        base = {
            "function": request.function,
            "origin": request.origin,
            "inputs": request.inputs,
            "sandboxed": False,
            "started_at": started_at,
        }
        if request.function not in self.registry:
            return CalcResult(
                **base, ok=False, error=f"no tested calculation named {request.function!r}"
            )
        fn = self.registry.get(request.function)
        try:
            output = fn(request.inputs)
            outputs = output.model_dump(mode="json")
            ok, error = True, None
        except Exception as exc:  # a failed calculation is a result
            outputs, ok, error = None, False, f"{type(exc).__name__}: {exc}"[:4000]
        return CalcResult(
            **base,
            function_version=fn.version,
            outputs=outputs,
            ok=ok,
            error=error,
            duration_ms=int((time.monotonic() - t0) * 1000),
        )


def default_runner(
    *, require_isolation: bool = False, allow_model_code: bool = True
) -> SubprocessSandbox:
    """The sandbox a review should use: the strongest isolation this machine offers.

    Pass ``allow_model_code=settings.sandbox.model_code``; model-written code runs only when
    that is on and an OS isolation layer applies.
    """
    return SubprocessSandbox(require_isolation=require_isolation, allow_model_code=allow_model_code)
