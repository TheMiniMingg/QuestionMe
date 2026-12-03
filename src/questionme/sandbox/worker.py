"""The sandbox worker: runs one calculation and exits.

Started by :class:`~questionme.sandbox.runner.SubprocessSandbox` as
``python -I -B -m questionme.sandbox.worker`` inside the OS isolation layer. It reads one
JSON request on stdin and writes one JSON response on stdout. Anything the calculation
prints goes to stderr, so it cannot forge the response.

It runs a registered tested function by name or, when the request carries ``code`` (only
ever sent under OS isolation in strict mode), model-written code through
:func:`questionme.sandbox.model_code.execute`, after the audit guard is installed.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
from typing import Any

#: Modules some calculations import lazily; loaded before the guard so that their own
#: start-up (which may probe the system) happens before restrictions apply.
_PRELOAD = (
    "scipy.optimize",
    "scipy.stats",
    "scipy.special",
    "scipy.interpolate",
)

#: Libraries model-written code may use, loaded (when installed) before the guard so their
#: start-up does not need what the guard refuses.
_MODEL_PRELOAD = (
    "numpy",
    "scipy",
    "scipy.optimize",
    "scipy.stats",
    "scipy.special",
    "scipy.interpolate",
    "scipy.linalg",
    "scipy.integrate",
    "pandas",
    "statsmodels.api",
    "arch",
)


def _limits(timeout_s: float, memory_mb: int) -> None:
    try:
        import resource
    except ImportError:  # pragma: no cover - not on POSIX
        return

    def cap(which: int, value: int) -> None:
        try:
            _soft, hard = resource.getrlimit(which)
            new = value if hard == resource.RLIM_INFINITY else min(value, hard)
            resource.setrlimit(which, (new, hard))
        except (ValueError, OSError):
            pass

    cap(resource.RLIMIT_CPU, int(timeout_s) + 10)
    cap(resource.RLIMIT_FSIZE, 256 * 1024 * 1024)
    cap(resource.RLIMIT_NOFILE, 256)
    if sys.platform.startswith("linux"):
        cap(resource.RLIMIT_AS, memory_mb * 1024 * 1024)


_NONCE = ""


def _respond(out: Any, payload: dict[str, Any]) -> None:
    out.write(json.dumps({**payload, "nonce": _NONCE}, allow_nan=False))
    out.write("\n")
    out.flush()


def main() -> int:
    global _NONCE
    # Keep the response channel on a private descriptor and point fd 1 (and sys.stdout,
    # sys.__stdout__) at stderr, so nothing the calculation prints reaches the host as a
    # response. The host also checks a per-run nonce.
    sys.stdout.flush()
    real_stdout = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    sys.__stdout__ = sys.stderr
    try:
        req = json.loads(sys.stdin.read())
    except ValueError as exc:
        _respond(real_stdout, {"ok": False, "error": f"bad request: {exc}"})
        return 2
    _NONCE = str(req.pop("nonce", ""))
    scratch = req["scratch"]
    os.chdir(scratch)
    _limits(float(req.get("timeout_s", 30)), int(req.get("memory_mb", 2048)))
    for p in req.get("extra_paths", []):
        sys.path.insert(0, p)
    code = req.get("code")
    if code:
        return _run_model_code(real_stdout, req, scratch, code)
    try:
        import questionme.calc as qcalc

        for m in req.get("extra_modules", []):
            importlib.import_module(m)
        reg = qcalc.registry(plugins=bool(req.get("plugins", True)))
        for m in _PRELOAD:
            importlib.import_module(m)
    except Exception as exc:
        _respond(
            real_stdout, {"ok": False, "error": f"start-up failed: {type(exc).__name__}: {exc}"}
        )
        return 3
    if req.get("guard", True):
        from questionme.sandbox import guard

        guard.install(scratch)
    name = req["function"]
    if name not in reg:
        _respond(real_stdout, {"ok": False, "error": f"no tested calculation named {name!r}"})
        return 0
    fn = reg.get(name)
    try:
        output = fn(req.get("inputs", {}))
        payload = {
            "ok": True,
            "outputs": output.model_dump(mode="json"),
            "function_version": fn.version,
        }
        _respond(real_stdout, payload)
    except Exception as exc:  # a failed calculation is a result, not a crash
        msg = f"{type(exc).__name__}: {exc}"
        _respond(
            real_stdout,
            {"ok": False, "error": msg[:4000], "function_version": fn.version},
        )
    return 0


def _run_model_code(out: Any, req: dict[str, Any], scratch: str, code: str) -> int:
    from questionme.sandbox import model_code

    for m in _MODEL_PRELOAD:
        try:
            importlib.import_module(m)
        except ImportError:
            continue  # optional library not installed; an import of it will fail clearly
    if not req.get("guard", True):
        _respond(out, {"ok": False, "error": "model-written code needs the audit guard"})
        return 0
    from questionme.sandbox import guard

    guard.install(scratch)
    try:
        outputs = model_code.execute(code, req.get("inputs", {}))
        _respond(out, {"ok": True, "outputs": outputs, "function_version": "model-written"})
    except Exception as exc:  # a failed calculation is a result, not a crash
        msg = str(exc) if isinstance(exc, RuntimeError) else f"{type(exc).__name__}: {exc}"
        _respond(out, {"ok": False, "error": msg[:4000], "function_version": "model-written"})
    return 0


if __name__ == "__main__":
    code = main()
    sys.stderr.flush()
    os._exit(code)  # do not wait for threads the calculation may have left behind
