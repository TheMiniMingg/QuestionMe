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
import sysconfig
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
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


#: Model-code mode on Linux. Like :data:`LINUX_MOUNT_SCRIPT`, and before the read-only pass
#: it hides folders that may hold private files (the user's home, the data folder, temp
#: folders) behind empty tmpfs mounts, binding back only the paths the worker needs (the
#: Python installation, QuestionMe's own code, scratch). ``$QM_PLAN`` lists, per hidden
#: folder, ``H<folder>``, then ``K<kept path>`` lines, then ``M``: build an empty tmpfs in
#: scratch, bind the kept paths into it, and move it over the folder. ``mount -n`` keeps
#: mount(8) from writing its table under ``/run``, which may be one of the hidden folders.
#: Any failure stops the run, so model code never runs with less isolation than planned.
LINUX_STRICT_SCRIPT = r"""
set -u
scratch="$1"; setpriv="$2"; shift 2
mount -n --bind "$scratch" "$scratch" || exit 97
work="$scratch/.qm-hide"
mkdir -p "$work" || exit 96
n=0; cur_h=""; cur_t=""; tab="$(printf '\t')"
while IFS= read -r line; do
  case "$line" in
    H*) n=$((n+1)); cur_h="${line#H}"; cur_t="$work/$n"
        mkdir -p "$cur_t" || exit 95
        mount -n -t tmpfs -o size=1m,mode=0755 qmhide "$cur_t" || exit 95 ;;
    K*) k="${line#K}"; rel="${k#"$cur_h"}"
        mkdir -p "$cur_t$rel" || exit 94
        mount -n --bind "$k" "$cur_t$rel" || exit 94 ;;
    L*) l="${line#L}"; lp="${l%%"$tab"*}"; lt="${l#*"$tab"}"; rel="${lp#"$cur_h"}"
        mkdir -p "$(dirname "$cur_t$rel")" || exit 92
        ln -s "$lt" "$cur_t$rel" || exit 92 ;;
    M) mount -n --move "$cur_t" "$cur_h" || exit 93 ;;
  esac
done <<QMEOF
$QM_PLAN
QMEOF
while read -r _ _ _ _ mp _; do
  case "$mp" in *\\*) continue;; esac
  mount -n -o remount,bind,ro "$mp" 2>/dev/null
done < /proc/self/mountinfo
mount -n -o remount,bind,rw "$scratch" || exit 98
exec "$setpriv" --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all -- "$@"
"""


def _under(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip("/") + "/")


def _symlinks_on_the_way(path: str) -> list[tuple[str, str]]:
    """Every symlink met while resolving ``path``, as ``(link, its text)``, in the order
    they are met. uv's virtual environments, for example, point at
    ``.../uv/python/cpython-3.12-<platform>`` (a link to the exact version's folder)."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    todo = [path]
    while todo:
        cur = todo.pop()
        parts = cur.split("/")
        for i in range(2, len(parts) + 1):
            prefix = "/".join(parts[:i])
            if prefix in seen or not os.path.islink(prefix):
                continue
            seen.add(prefix)
            target = os.readlink(prefix)
            out.append((prefix, target))
            resolved = os.path.join(os.path.dirname(prefix), target)
            rest = "/".join(parts[i:])
            todo.append(os.path.normpath(os.path.join(resolved, rest)) if rest else resolved)
            break
    return out


def linux_hide_plan(hide: Sequence[str], keep: Sequence[str], links: Sequence[str] = ()) -> str:
    """The ``$QM_PLAN`` for :data:`LINUX_STRICT_SCRIPT`.

    Hidden folders that do not exist, cannot be entered, sit inside another hidden folder,
    or contain the root of a kept path above them are dropped; kept paths inside another
    kept path are bound once with their parent. Kept folders are bound by their real path,
    so a symlink on the way to a kept path (or to one of ``links``, such as the Python
    executable) that sits inside a hidden folder is recreated there; otherwise a virtual
    environment whose ``python`` points through such a link could not start.
    """
    for p in [*hide, *keep, *links]:
        if "\n" in p or "\t" in p or not os.path.isabs(p):
            raise ValueError(f"sandbox: bad path for the Linux hide plan: {p!r}")
    hides = sorted(
        {os.path.realpath(h) for h in hide if os.path.isdir(h) and os.access(h, os.R_OK | os.X_OK)},
        key=len,
    )
    keeps = sorted({os.path.realpath(k) for k in keep if os.path.exists(k)}, key=len)
    chosen: list[str] = []
    for h in hides:
        if h == "/" or any(_under(h, c) for c in chosen):
            continue
        if any(_under(k, h) is False and _under(h, k) for k in keeps):
            continue  # hiding it would hide a kept folder above it
        chosen.append(h)
    symlinks: dict[str, str] = {}
    for p in [*keep, *links]:
        if os.path.lexists(p):
            for link, target in _symlinks_on_the_way(p):
                if "\n" in target or "\t" in target:
                    continue
                symlinks.setdefault(link, target)
    lines: list[str] = []
    for h in chosen:
        inside: list[str] = []
        for k in keeps:
            if _under(k, h) and not any(_under(k, i) for i in inside):
                inside.append(k)
        lines.append("H" + h)
        lines += ["K" + k for k in inside]
        for link, target in sorted(symlinks.items()):
            # Only links that the hiding would remove and no bound folder already holds.
            if _under(link, h) and link != h and not any(_under(link, k) for k in keeps):
                lines.append(f"L{link}\t{target}")
        lines.append("M")
    return "\n".join(lines)


def macos_strict_profile(scratch: str, python: str, read_paths: Sequence[str]) -> str:
    """Deny-by-default Seatbelt profile for model-written code: no network, no new
    processes, reads only from the Python installation and system libraries, writes only to
    scratch. File metadata (names, sizes, times) stays readable, because Python stats parent
    folders while resolving paths."""
    exes = sorted({python, os.path.realpath(python)})
    allow_exec = " ".join(f"(literal {_sbpl_string(e)})" for e in exes)
    root = _sbpl_string(os.path.realpath(scratch))
    reads = sorted(
        {os.path.realpath(p) for p in (*read_paths, *MACOS_SYSTEM_READS) if p}
        | {p for p in (*read_paths, *MACOS_SYSTEM_READS) if p}
    )
    read_rules = "\n".join(f"  (subpath {_sbpl_string(p)})" for p in reads)
    # dyld maps the interpreter and its extension modules (numpy's .so files) as code,
    # which is its own operation (file-map-executable), not covered by file-read*: without
    # it dyld aborts the process at startup with SIGABRT.
    # bsd.sb is Apple's base profile for command-line programs: what libSystem needs to
    # start (logging, notifications, user lookups, system paths). It allows no network and
    # no user files; everything else here is still denied by default.
    return f"""(version 1)
(deny default)
(import "bsd.sb")
(allow process-exec {allow_exec})
(allow signal (target self))
(allow sysctl-read)
(allow file-read-metadata)
(allow file-map-executable
{read_rules})
(allow file-read*
{read_rules}
  (subpath {root})
  (literal "/dev/null") (literal "/dev/zero") (literal "/dev/random") (literal "/dev/urandom")
  (literal "/dev/dtracehelper") (literal "/private/etc/localtime"))
(allow file-write* (subpath {root}))
(allow file-write-data (literal "/dev/null") (literal "/dev/zero") (literal "/dev/dtracehelper"))
(allow file-ioctl (literal "/dev/dtracehelper"))
"""


#: System locations a deny-by-default macOS profile lets Python and numpy read: the OS's
#: own libraries and frameworks, the dyld cache, time zones, and the usual places Python is
#: installed (Homebrew, python.org, /usr/local). None holds user files.
MACOS_SYSTEM_READS = (
    "/System",
    "/usr/lib",
    "/usr/share",
    "/usr/local/lib",
    "/usr/local/Cellar",
    "/usr/local/opt",
    "/usr/local/Frameworks",
    "/opt/homebrew/lib",
    "/opt/homebrew/Cellar",
    "/opt/homebrew/opt",
    "/opt/homebrew/Frameworks",
    "/Library/Frameworks/Python.framework",
    "/Library/Developer/CommandLineTools/Library/Frameworks",
    "/Applications/Xcode.app/Contents/Developer/Library/Frameworks",
    "/private/var/db/dyld",
    "/private/var/db/timezone",
)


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


@dataclass(frozen=True)
class StrictPaths:
    """Model-code mode: what the worker may read (``keep``) and what to hide (``hide``)."""

    keep: tuple[str, ...]
    hide: tuple[str, ...] = ()


def default_keep_paths(extra: Sequence[str] = ()) -> tuple[str, ...]:
    """What the worker needs to read: the Python installation, the virtual environment,
    QuestionMe's own code (an editable install lives outside site-packages), and any extra
    plug-in paths."""
    import questionme

    paths = {
        sys.prefix,
        sys.base_prefix,
        sys.exec_prefix,
        sys.base_exec_prefix,
        os.path.dirname(os.path.dirname(os.path.realpath(sys.executable))),
        str(Path(questionme.__file__).resolve().parent.parent),
        *sysconfig.get_paths().values(),
        *extra,
    }
    return tuple(sorted(p for p in paths if p and os.path.isabs(p)))


def default_hide_paths() -> tuple[str, ...]:
    """Folders that may hold private files: the user's home, the data folder, temp folders,
    other users' homes, mounted drives and runtime folders (sockets, keyrings)."""
    from questionme.config.paths import data_dir

    return (
        str(Path.home()),
        str(data_dir()),
        tempfile.gettempdir(),
        "/tmp",  # noqa: S108 - hidden, not used
        "/var/tmp",  # noqa: S108
        "/root",
        "/home",
        "/mnt",
        "/media",
        "/srv",
        "/opt",
        "/run",
        "/var/mail",
        "/var/spool",
    )


def safe_keep_paths(keep: Sequence[str], hide: Sequence[str]) -> tuple[str, ...]:
    """Drop kept paths that would expose a hidden folder: ``/`` and any folder that
    contains (or is) one of ``hide``. A Python installed straight into the home folder then
    fails to start in strict mode instead of exposing the home folder."""
    hidden = {os.path.realpath(h) for h in hide if os.path.isabs(h)}
    out = []
    for k in keep:
        real = os.path.realpath(k)
        if real == "/" or any(_under(h, real) for h in hidden):
            continue
        out.append(k)
    return tuple(out)


def wrap_command(
    isolation: Isolation,
    worker_cmd: list[str],
    scratch: str,
    *,
    docker_image: str = DEFAULT_DOCKER_IMAGE,
    docker_name: str | None = None,
    memory_mb: int = 2048,
    strict: StrictPaths | None = None,
) -> list[str]:
    """The full argv for running ``worker_cmd`` under ``isolation``.

    With ``strict`` (model-written code) the macOS profile denies by default and allows
    reads only from ``strict.keep`` and system libraries, and the Linux backend hides
    ``strict.hide`` (see :data:`LINUX_STRICT_SCRIPT`; the plan travels in ``$QM_PLAN``,
    which the caller sets from :func:`linux_hide_plan`). Docker is already strict.
    """
    if isolation is Isolation.PROCESS:
        if strict is not None:
            raise ValueError("model-written code never runs without OS isolation")
        return worker_cmd
    if isolation is Isolation.SANDBOX_EXEC:
        exe = shutil.which("sandbox-exec") or "/usr/bin/sandbox-exec"
        if strict is not None:
            profile = macos_strict_profile(scratch, worker_cmd[0], strict.keep)
        else:
            profile = macos_profile(scratch, worker_cmd[0])
        return [exe, "-p", profile, *worker_cmd]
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
            LINUX_STRICT_SCRIPT if strict is not None else LINUX_MOUNT_SCRIPT,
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
