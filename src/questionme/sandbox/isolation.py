"""Operating-system isolation for the sandbox worker.

Each backend wraps the worker's command so that it has no network and can write only to its
scratch folder:

* ``sandbox_exec`` (macOS): a Seatbelt profile denying network, process creation and file
  writes outside scratch.
* ``linux_namespaces`` (Linux): new user, network and mount namespaces; every mount is
  remounted read-only and only scratch is bound back writable, then every capability is
  dropped (``setpriv``) so the worker cannot remount anything writable again. No root
  needed, but the kernel must allow unprivileged user namespaces.
* ``docker``: a container with ``--network none``, a read-only root, no capabilities and an
  unprivileged user, with scratch bind-mounted. Needs the ``questionme-sandbox`` image
  (``docker build -f src/questionme/sandbox/Dockerfile -t questionme-sandbox .``).
* ``process``: a plain child process. Only the in-process guard applies; results from it are
  labelled ``sandboxed=False``.

Availability is probed once per process by running Python under each backend.
"""

from __future__ import annotations

import functools
import os
import shutil
import subprocess
import sys
import tempfile
from enum import StrEnum
from pathlib import Path


class Isolation(StrEnum):
    SANDBOX_EXEC = "sandbox_exec"
    LINUX_NAMESPACES = "linux_namespaces"
    DOCKER = "docker"
    PROCESS = "process"


#: Strongest first, per platform.
PREFERENCE = {
    "darwin": (Isolation.SANDBOX_EXEC, Isolation.DOCKER, Isolation.PROCESS),
    "linux": (Isolation.LINUX_NAMESPACES, Isolation.DOCKER, Isolation.PROCESS),
}

DEFAULT_DOCKER_IMAGE = "questionme-sandbox:latest"

#: Runs inside new user + mount (+ network) namespaces: bind scratch onto itself, make every
#: mount read-only, make scratch writable again, then drop every capability and exec the
#: worker. Without the drop, the worker is root in its user namespace and could simply
#: remount ``/`` read-write. $1 is the scratch path, $2 the setpriv binary; the rest is the
#: command. Mount points with escaped characters are skipped (they stay as they were, and
#: the in-process guard still applies).
LINUX_MOUNT_SCRIPT = r"""
set -u
scratch="$1"; setpriv="$2"; shift 2
mount --bind "$scratch" "$scratch" || exit 97
while read -r _ _ _ _ mp _; do
  case "$mp" in *\\*) continue;; esac
  mount -o remount,bind,ro "$mp" 2>/dev/null
done < /proc/self/mountinfo
mount -o remount,bind,rw "$scratch" || exit 98
exec "$setpriv" --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all -- "$@"
"""


def _sbpl_string(path: str) -> str:
    return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'


def macos_profile(scratch: str, python: str) -> str:
    """Seatbelt profile: no network, no new processes, writes only to scratch."""
    exes = sorted({python, os.path.realpath(python)})
    allow_exec = " ".join(f"(literal {_sbpl_string(e)})" for e in exes)
    root = _sbpl_string(os.path.realpath(scratch))
    return f"""(version 1)
(allow default)
(deny network*)
(deny process-fork)
(deny process-exec)
(allow process-exec {allow_exec})
(deny file-write*)
(allow file-write* (subpath {root}))
(allow file-write-data (literal "/dev/null") (literal "/dev/zero") (literal "/dev/dtracehelper"))
"""


def wrap_command(
    isolation: Isolation,
    worker_cmd: list[str],
    scratch: str,
    *,
    docker_image: str = DEFAULT_DOCKER_IMAGE,
    docker_name: str | None = None,
    memory_mb: int = 2048,
) -> list[str]:
    """The full argv for running ``worker_cmd`` under ``isolation``."""
    if isolation is Isolation.PROCESS:
        return worker_cmd
    if isolation is Isolation.SANDBOX_EXEC:
        exe = shutil.which("sandbox-exec") or "/usr/bin/sandbox-exec"
        return [exe, "-p", macos_profile(scratch, worker_cmd[0]), *worker_cmd]
    if isolation is Isolation.LINUX_NAMESPACES:
        exe = shutil.which("unshare") or "/usr/bin/unshare"
        sh = shutil.which("sh") or "/bin/sh"
        setpriv = shutil.which("setpriv") or "/usr/bin/setpriv"
        return [
            exe,
            "--user",
            "--map-root-user",
            "--net",
            "--mount",
            "--propagation",
            "private",
            sh,
            "-c",
            LINUX_MOUNT_SCRIPT,
            "sh",
            scratch,
            setpriv,
            *worker_cmd,
        ]
    exe = shutil.which("docker") or "docker"
    cmd = [
        exe,
        "run",
        "--rm",
        "-i",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "64",
        "--memory",
        f"{memory_mb}m",
        "--user",
        "65534:65534",
        "--tmpfs",
        "/tmp:size=64m",  # noqa: S108 - a tmpfs inside the container, not the host /tmp
        "-v",
        f"{scratch}:/scratch:rw",
        "-w",
        "/scratch",
        "-e",
        "HOME=/scratch",
        "-e",
        "TMPDIR=/scratch",
    ]
    if docker_name:
        cmd += ["--name", docker_name]
    return [*cmd, docker_image, "python", "-I", "-B", "-m", "questionme.sandbox.worker"]


def _probe(isolation: Isolation, docker_image: str) -> bool:
    if isolation is Isolation.PROCESS:
        return True
    if isolation is Isolation.SANDBOX_EXEC and (
        sys.platform != "darwin" or not shutil.which("sandbox-exec")
    ):
        return False
    if isolation is Isolation.LINUX_NAMESPACES and (
        not sys.platform.startswith("linux")
        or not shutil.which("unshare")
        or not shutil.which("setpriv")
    ):
        return False
    if isolation is Isolation.DOCKER:
        if not shutil.which("docker"):
            return False
        try:
            r = subprocess.run(  # noqa: S603 - fixed argv
                [shutil.which("docker") or "docker", "image", "inspect", docker_image],
                capture_output=True,
                timeout=15,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return r.returncode == 0
    with tempfile.TemporaryDirectory(prefix="qm-probe-") as tmp:
        scratch = os.path.realpath(tmp)
        probe = "import os, sys; open(os.path.join(sys.argv[1], 'ok'), 'w').write('1'); print('ok')"
        cmd = wrap_command(isolation, [sys.executable, "-I", "-B", "-c", probe, scratch], scratch)
        try:
            r = subprocess.run(  # noqa: S603 - argv built above, no shell
                cmd, capture_output=True, text=True, timeout=30, check=False, cwd=scratch
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return r.returncode == 0 and r.stdout.strip() == "ok" and Path(scratch, "ok").exists()


@functools.cache
def available(isolation: Isolation, docker_image: str = DEFAULT_DOCKER_IMAGE) -> bool:
    """Whether ``isolation`` works on this machine (probed once, then cached)."""
    return _probe(isolation, docker_image)


def best_available(docker_image: str = DEFAULT_DOCKER_IMAGE) -> Isolation:
    """The strongest backend that works here."""
    key = "darwin" if sys.platform == "darwin" else "linux"
    for iso in PREFERENCE.get(key, (Isolation.DOCKER, Isolation.PROCESS)):
        if available(iso, docker_image):
            return iso
    return Isolation.PROCESS
