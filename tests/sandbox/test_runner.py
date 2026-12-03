"""The sandbox runs tested calculations in isolation: no network, no new processes, writes
only to scratch, a hard timeout, and responses that the calculation cannot forge."""

from __future__ import annotations

import socket
import sys
import threading
from pathlib import Path

import pytest

from calc_examples import EXAMPLES
from questionme.calc import registry
from questionme.config.paths import UnsafeLocationError
from questionme.sandbox.base import CalcRequest, CodeOrigin, SandboxError, SandboxRunner
from questionme.sandbox.isolation import Isolation, available, macos_profile, wrap_command
from questionme.sandbox.runner import InProcessRunner, SubprocessSandbox

HERE = Path(__file__).resolve().parent
OS_LAYERS = [i for i in (Isolation.SANDBOX_EXEC, Isolation.LINUX_NAMESPACES) if available(i)]


def sandbox(**kw) -> SubprocessSandbox:
    return SubprocessSandbox(
        extra_paths=[str(HERE)],
        extra_modules=["planted_calcs"],
        plugins=False,
        startup_allowance_s=30,
        **kw,
    )


@pytest.fixture(scope="module")
def sb() -> SubprocessSandbox:
    return sandbox()


def req(function: str, **inputs) -> CalcRequest:
    return CalcRequest(function=function, inputs=inputs)


class Listener:
    """A TCP listener on the host that records whether anything connected."""

    def __init__(self) -> None:
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.sock.settimeout(8)
        self.port = self.sock.getsockname()[1]
        self.connected = False
        self.thread = threading.Thread(target=self._accept, daemon=True)
        self.thread.start()

    def _accept(self) -> None:
        try:
            conn, _ = self.sock.accept()
            self.connected = True
            conn.close()
        except OSError:
            pass

    def close(self) -> None:
        self.sock.close()
        self.thread.join(timeout=10)


def test_satisfies_protocol(sb: SubprocessSandbox) -> None:
    assert isinstance(sb, SandboxRunner)
    assert isinstance(InProcessRunner(), SandboxRunner)


@pytest.mark.parametrize(
    "name",
    [
        "options.black_scholes",
        "options.tree_convergence",
        "stats.power_analysis",
        "timeseries.stationarity",
        "regression.ols",
        "rates.curve_bootstrap",
        "numerics.interpolation_overshoot",
        "montecarlo.european_option",
    ],
)
def test_tested_functions_match_in_process(sb: SubprocessSandbox, name: str) -> None:
    out = sb.run(CalcRequest(function=name, inputs=EXAMPLES[name]))
    assert out.ok, out.error
    assert out.sandboxed is sb.sandboxed
    local = InProcessRunner(registry(plugins=False)).run(
        CalcRequest(function=name, inputs=EXAMPLES[name])
    )
    assert out.outputs == local.outputs
    assert out.function_version == local.function_version
    assert out.ref.startswith("calc:")


def test_garch_in_sandbox(sb: SubprocessSandbox) -> None:
    # A likelihood optimiser: thread counts change rounding, so compare loosely.
    out = sb.run(CalcRequest(function="timeseries.garch", inputs=EXAMPLES["timeseries.garch"]))
    assert out.ok, out.error
    local = InProcessRunner(registry(plugins=False)).run(
        CalcRequest(function="timeseries.garch", inputs=EXAMPLES["timeseries.garch"])
    )
    assert out.outputs["persistence"] == pytest.approx(local.outputs["persistence"], abs=0.02)  # type: ignore[index]


def test_invalid_inputs_are_a_failed_result(sb: SubprocessSandbox) -> None:
    out = sb.run(req("options.black_scholes", spot=-1))
    assert not out.ok
    assert out.error is not None
    assert "ValidationError" in out.error
    assert out.outputs is None


def test_unknown_function(sb: SubprocessSandbox) -> None:
    out = sb.run(req("nothing.here"))
    assert not out.ok
    assert "no tested calculation" in (out.error or "")


def test_model_written_requests_must_be_well_formed(sb: SubprocessSandbox) -> None:
    with pytest.raises(SandboxError, match=r"model\.code_"):
        sb.run(CalcRequest(function="a.b", inputs={}, origin=CodeOrigin.MODEL_WRITTEN, code="1"))
    with pytest.raises(SandboxError, match="must not carry code"):
        sb.run(CalcRequest(function="a.b", inputs={}, code="print(1)"))
    with pytest.raises(SandboxError, match="only in the isolated sandbox"):
        InProcessRunner().run(
            CalcRequest(function="a.b", inputs={}, origin=CodeOrigin.MODEL_WRITTEN, code="1")
        )


def test_network_is_blocked(sb: SubprocessSandbox) -> None:
    lis = Listener()
    try:
        out = sb.run(req("testonly.connect", port=lis.port))
    finally:
        lis.close()
    assert not out.ok
    assert not lis.connected


def test_dns_is_blocked(sb: SubprocessSandbox) -> None:
    assert not sb.run(req("testonly.resolve")).ok


def test_writes_outside_scratch_are_blocked(sb: SubprocessSandbox, tmp_path: Path) -> None:
    target = tmp_path / "escaped.txt"
    out = sb.run(req("testonly.write_outside", path=str(target)))
    assert not out.ok
    assert not target.exists()


def test_writes_inside_scratch_work_and_scratch_is_removed(sb: SubprocessSandbox) -> None:
    out = sb.run(req("testonly.write_scratch"))
    assert out.ok, out.error
    text, cwd = out.outputs["detail"].split("|")  # type: ignore[index]
    assert text == "fine"
    if sb.isolation is not Isolation.DOCKER:
        assert not Path(cwd).exists()


def test_new_processes_are_blocked(sb: SubprocessSandbox) -> None:
    out = sb.run(req("testonly.spawn"))
    assert not out.ok


def test_timeout_kills_the_worker() -> None:
    s = sandbox()
    s.startup_allowance_s = 8
    out = s.run(CalcRequest(function="testonly.sleep", inputs={"seconds": 120}, timeout_s=1))
    assert not out.ok
    assert "timed out" in (out.error or "")
    assert (out.duration_ms or 0) < 60_000


def test_response_cannot_be_forged(sb: SubprocessSandbox) -> None:
    out = sb.run(req("testonly.forge"))
    assert not out.ok
    assert "real failure" in (out.error or "")


def test_secrets_are_not_passed_in(sb: SubprocessSandbox, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUESTIONME_FRED_API_KEY", "fake-secret-for-test")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:1")
    out = sb.run(req("testonly.environment"))
    assert out.ok, out.error
    names = set(out.outputs["detail"].split(","))  # type: ignore[index]
    assert "QUESTIONME_FRED_API_KEY" not in names
    assert not {n for n in names if "PROXY" in n.upper()}


def test_scratch_never_inside_git(tmp_path: Path) -> None:
    repo_dir = HERE  # inside this repository's working tree
    s = SubprocessSandbox(scratch_root=repo_dir / "scratch-should-not-exist", plugins=False)
    with pytest.raises(UnsafeLocationError):
        s.run(req("options.black_scholes", **EXAMPLES["options.black_scholes"]))
    assert not (repo_dir / "scratch-should-not-exist").exists()


def test_require_isolation_refuses_plain_process(monkeypatch: pytest.MonkeyPatch) -> None:
    import questionme.sandbox.runner as runner_mod

    monkeypatch.setattr(runner_mod, "best_available", lambda *_a, **_k: Isolation.PROCESS)
    with pytest.raises(SandboxError, match="no OS sandbox"):
        SubprocessSandbox(require_isolation=True)
    assert SubprocessSandbox().sandboxed is False


@pytest.mark.skipif(not OS_LAYERS, reason="no OS sandbox on this machine")
@pytest.mark.parametrize("iso", OS_LAYERS)
def test_os_layer_alone_blocks_escape(iso: Isolation, tmp_path: Path) -> None:
    """With the in-process guard switched off, the OS layer still stops each escape."""
    s = sandbox(isolation=iso, audit_guard=False)
    assert s.sandboxed
    lis = Listener()
    try:
        assert not s.run(req("testonly.connect", port=lis.port)).ok
    finally:
        lis.close()
    assert not lis.connected
    target = tmp_path / "escaped.txt"
    assert not s.run(req("testonly.write_outside", path=str(target))).ok
    assert not target.exists()
    assert s.run(req("testonly.write_scratch")).ok
    if iso is Isolation.SANDBOX_EXEC:
        assert not s.run(req("testonly.spawn")).ok
    if iso is Isolation.LINUX_NAMESPACES:
        # The worker is root in its user namespace; without dropping capabilities it could
        # remount everything writable again.
        assert not s.run(req("testonly.remount_escape", path=str(target))).ok
        assert not target.exists()


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_macos_profile_available_on_macos() -> None:
    assert available(Isolation.SANDBOX_EXEC)


def test_macos_profile_text() -> None:
    p = macos_profile('/private/var/x "q"', "/usr/bin/python3")
    assert "(deny network*)" in p
    assert "(deny file-write*)" in p
    assert '(subpath "/private/var/x \\"q\\"")' in p or "subpath" in p
    assert "(deny process-fork)" in p


def test_linux_wrapper_passes_scratch_as_argument() -> None:
    cmd = wrap_command(Isolation.LINUX_NAMESPACES, ["python", "-I"], "/tmp/a b; rm -rf /")
    assert "/tmp/a b; rm -rf /" in cmd  # a separate argv item, never spliced into the script
    assert all("/tmp/a b" not in part for part in cmd if "mount" in part)


def test_docker_wrapper_flags() -> None:
    cmd = wrap_command(Isolation.DOCKER, ["python"], "/s", docker_name="n")
    joined = " ".join(cmd)
    for flag in ("--network none", "--read-only", "--cap-drop ALL", "--user 65534:65534"):
        assert flag in joined


def test_in_process_runner() -> None:
    r = InProcessRunner(registry(plugins=False))
    out = r.run(
        CalcRequest(function="stats.wilson_interval", inputs={"successes": 5, "trials": 10})
    )
    assert out.ok
    assert not out.sandboxed
    assert out.outputs is not None
    assert out.outputs["rate"] == 0.5
    bad = r.run(
        CalcRequest(function="stats.wilson_interval", inputs={"successes": 11, "trials": 10})
    )
    assert not bad.ok
