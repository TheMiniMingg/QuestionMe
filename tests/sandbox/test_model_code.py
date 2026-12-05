"""Model-written calculations (roadmap step 6): static checks, output conversion, and runs
in the strict sandbox, including the OS layer on its own."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from questionme.sandbox import model_code
from questionme.sandbox.base import CalcRequest, CodeOrigin, SandboxError
from questionme.sandbox.isolation import (
    Isolation,
    StrictPaths,
    available,
    default_keep_paths,
    linux_hide_plan,
    macos_strict_profile,
    safe_keep_paths,
    wrap_command,
)
from questionme.sandbox.runner import SubprocessSandbox

HERE = Path(__file__).resolve().parent
OS_LAYERS = [i for i in (Isolation.SANDBOX_EXEC, Isolation.LINUX_NAMESPACES) if available(i)]
needs_os = pytest.mark.skipif(not OS_LAYERS, reason="no OS sandbox on this machine")

GOOD = """
import math
import numpy as np
from scipy import stats

def compute(inputs):
    x = np.asarray(inputs["returns"], dtype=float)
    t = stats.ttest_1samp(x, 0.0)
    return {
        "mean": x.mean(),
        "t_stat": t.statistic,
        "n": len(x),
        "annualised": math.sqrt(252) * x.mean() / x.std(ddof=1),
        "signs": np.sign(x),
    }
"""


def model_request(code: str, **inputs: object) -> CalcRequest:
    return CalcRequest(
        function=model_code.function_name(code),
        inputs=inputs,  # type: ignore[arg-type]
        origin=CodeOrigin.MODEL_WRITTEN,
        code=code,
    )


# --------------------------------------------------------------------------------------
# Static checks
# --------------------------------------------------------------------------------------


def test_good_code_passes_and_is_named_by_its_hash() -> None:
    check = model_code.check_code(GOOD)
    assert check.ok, check.problems
    assert check.imports == ["math", "numpy", "scipy"]
    name = model_code.function_name(GOOD)
    assert name.startswith("model.code_")
    assert len(name) == len("model.code_") + 12
    assert name == model_code.function_name(GOOD)


@pytest.mark.parametrize(
    ("code", "problem"),
    [
        ("import os\ndef compute(inputs):\n    return {}", "import of 'os'"),
        ("import subprocess\ndef compute(i):\n    return {}", "import of 'subprocess'"),
        ("from numpy import load\ndef compute(i):\n    return {}", "importing 'load'"),
        ("import numpy.f2py\ndef compute(i):\n    return {}", "numpy.f2py"),
        ("from pandas.io import sql\ndef compute(i):\n    return {}", "pandas.io"),
        ("from numpy import *\ndef compute(i):\n    return {}", "star imports"),
        ("from . import x\ndef compute(i):\n    return {}", "relative imports"),
        ("def compute(i):\n    return {'x': open('/etc/hosts').read()}", "'open'"),
        ("def compute(i):\n    return {'x': eval('1')}", "'eval'"),
        ("def compute(i):\n    return {'x': getattr(i, 'x')}", "'getattr'"),
        ("def compute(i):\n    return {'x': ().__class__}", "'__class__'"),
        ("def compute(i):\n    return {'x': '{0.__class__}'.format(1)}", "dunder"),
        ("import pandas as pd\ndef compute(i):\n    return {'x': pd.read_csv('f')}", "read_csv"),
        ("def compute(i):\n    i['df'].to_csv('f')\n    return {}", "to_csv"),
        ("def compute(i):\n    return {'x': i['df'].query('a > 1')}", "query"),
        ("def compute(i):\n    return {'x': __builtins__}", "__builtins__"),
        ("def run(i):\n    return {}", "compute(inputs)"),
        ("def compute(:\n", "syntax error"),
        ("x = 1\n" * 5000, "longer than"),
        ("import typing\ndef compute(i):\n    return {}", "import of 'typing'"),
        ("def compute(i):\n    return {'x': i['f']._evaluate}", "'_evaluate'"),
        ("import numpy as np\ndef compute(i):\n    return {'x': np.testing}", "'testing'"),
        (
            "import statsmodels.api as sm\ndef compute(i):\n    return {'x': sm.datasets}",
            "datasets",
        ),
        ("import pandas as pd\ndef compute(i):\n    return {'x': pd.HDFStore}", "HDFStore"),
        ("def compute(i):\n    return {'x': i['df'].agg('eval', 'a+1')}", "'eval' as a method"),
        ("def compute(i):\n    return {'x': i['s'].apply('to_csv')}", "'to_csv' as a method"),
        ("def compute(i):\n    return {'x': i['m'].load_pickle}", "load_pickle"),
        # Focused math audit, pass 2: private modules and test suites re-export file access
        # and reflection under names the attribute checks did not know.
        (
            "import numpy.lib._datasource as ds\ndef compute(i):\n"
            "    return {'x': ds.open('/etc/hosts').read()}",
            "numpy.lib._datasource",
        ),
        ("import pandas._testing as t\ndef compute(i):\n    return {}", "pandas._testing"),
        ("import scipy.conftest as c\ndef compute(i):\n    return {}", "scipy.conftest"),
        (
            "from pandas.tests.io import test_common\ndef compute(i):\n    return {}",
            "pandas.tests.io",
        ),
        (
            "import numpy as np\ndef compute(i):\n"
            "    return {'x': np.ma.core.operator.attrgetter('real')(1)}",
            "'operator'",
        ),
        (
            "import statsmodels.tsa.x13 as x\ndef compute(i):\n"
            "    return {'x': x.Path('/etc/hosts').stat().st_size}",
            "'Path'",
        ),
    ],
)
def test_static_checks_refuse(code: str, problem: str) -> None:
    check = model_code.check_code(code)
    assert not check.ok
    assert problem in check.error


def test_ordinary_strings_and_lookups_still_pass() -> None:
    code = (
        "def compute(inputs):\n"
        "    name = '_'.join(inputs['parts']).replace('_', ' ').split('__')\n"
        "    load = inputs.get('load', 0.0)\n"
        "    print('query', 'eval')\n"
        "    return {'load': load, 'n': len(name)}\n"
    )
    check = model_code.check_code(code)
    assert check.ok, check.problems


def test_kept_paths_never_expose_a_hidden_folder(tmp_path: Path) -> None:
    home = tmp_path / "home"
    venv = home / "project" / ".venv"
    venv.mkdir(parents=True)
    kept = safe_keep_paths(["/", str(home), str(tmp_path), str(venv), "/usr"], [str(home)])
    assert kept == (str(venv), "/usr")


def test_outputs_are_converted_and_bounded() -> None:
    np = pytest.importorskip("numpy")
    out = model_code.to_json({"a": np.float64(1.5), "b": np.arange(3), "c": [True, None]})
    assert out == {"a": 1.5, "b": [0, 1, 2], "c": [True, None]}
    with pytest.raises(ValueError, match="NaN"):
        model_code.to_json({"a": float("nan")})
    with pytest.raises(ValueError, match="deeper"):
        model_code.to_json({"a": [[[[[[1]]]]]]})
    with pytest.raises(ValueError, match="strings"):
        model_code.to_json({"a": "x" * 500})
    with pytest.raises(ValueError, match="keys"):
        model_code.to_json({1: 2})
    with pytest.raises(ValueError, match="object"):
        model_code.to_json({"a": object()})


def test_execute_reports_the_failing_line_without_host_paths() -> None:
    code = "def compute(inputs):\n    x = 1\n    return {'r': x / inputs['zero']}\n"
    with pytest.raises(RuntimeError) as err:
        model_code.execute(code, {"zero": 0})
    assert str(err.value) == "ZeroDivisionError (line 3): division by zero"


def test_runtime_imports_are_restricted_too() -> None:
    # The static check is bypassed here; the import hook still refuses.
    namespace = {"__name__": model_code.MODULE_NAME, "__builtins__": model_code.safe_builtins()}
    with pytest.raises(ImportError, match="not allowed"):
        exec("import os", namespace)


# --------------------------------------------------------------------------------------
# In the sandbox
# --------------------------------------------------------------------------------------


def sandbox(**kw: object) -> SubprocessSandbox:
    return SubprocessSandbox(
        extra_paths=[str(HERE)],
        extra_modules=["planted_calcs"],
        plugins=False,
        startup_allowance_s=30,
        **kw,  # type: ignore[arg-type]
    )


@needs_os
def test_model_code_runs_in_the_strict_sandbox() -> None:
    s = sandbox()
    assert s.accepts_model_code
    out = s.run(model_request(GOOD, returns=[0.01, -0.02, 0.015, 0.03, -0.005]))
    assert out.ok, out.error
    assert out.origin is CodeOrigin.MODEL_WRITTEN
    assert out.sandboxed
    assert out.function_version == "model-written"
    assert out.outputs is not None
    assert out.outputs["n"] == 5
    assert out.outputs["signs"] == [1.0, -1.0, 1.0, 1.0, -1.0]


@needs_os
def test_model_code_failures_are_results() -> None:
    s = sandbox()
    bad = s.run(model_request("import os\ndef compute(i):\n    return {}"))
    assert not bad.ok
    assert "import of 'os'" in (bad.error or "")
    boom = s.run(model_request("def compute(i):\n    return {'x': 1 / 0}"))
    assert not boom.ok
    assert (boom.error or "").startswith("ZeroDivisionError (line 2)")
    nan = s.run(model_request("def compute(i):\n    return {'x': float('nan')}"))
    assert not nan.ok
    assert "NaN" in (nan.error or "")


def test_model_code_is_refused_without_os_isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    import questionme.sandbox.runner as runner_mod

    monkeypatch.setattr(runner_mod, "best_available", lambda *_a, **_k: Isolation.PROCESS)
    s = SubprocessSandbox(plugins=False)
    assert not s.accepts_model_code
    with pytest.raises(SandboxError, match="needs an OS sandbox"):
        s.run(model_request(GOOD, returns=[1.0]))
    with pytest.raises(ValueError, match="never runs without OS isolation"):
        wrap_command(Isolation.PROCESS, ["python"], "/s", strict=StrictPaths(keep=("/s",)))


@needs_os
def test_model_code_can_be_switched_off() -> None:
    s = sandbox(allow_model_code=False)
    assert not s.accepts_model_code
    with pytest.raises(SandboxError, match="switched off"):
        s.run(model_request(GOOD, returns=[1.0]))


@needs_os
@pytest.mark.parametrize("iso", OS_LAYERS)
def test_strict_os_layer_alone_hides_private_files(
    iso: Isolation, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the audit guard and the static checks out of the way (a tested probe function
    in strict mode), the OS layer alone keeps private folders unreadable."""
    home = Path.home()
    secret_dir = tmp_path / "private"
    secret_dir.mkdir()
    (secret_dir / "notes.txt").write_text("private notes")
    s = sandbox(isolation=iso, audit_guard=False, strict_isolation=True)

    def read(path: Path | str) -> tuple[bool, str]:
        out = s.run(CalcRequest(function="testonly.read_path", inputs={"path": str(path)}))
        return out.ok, str((out.outputs or {}).get("detail", out.error))

    ok, detail = read(secret_dir / "notes.txt")
    assert not ok, detail
    assert "private notes" not in detail
    ok, detail = read(secret_dir)
    assert not ok or "notes.txt" not in detail, detail
    # The probe itself works: scratch is writable and the Python installation readable.
    assert s.run(CalcRequest(function="testonly.write_scratch", inputs={})).ok
    ok, detail = read(Path(sys.prefix))
    assert ok, detail
    if iso is Isolation.LINUX_NAMESPACES and os.access(home, os.R_OK):
        # The home folder is an empty mount apart from the folders bound back for Python,
        # QuestionMe's code and the probe module: only their first components show.
        ok, detail = read(home)
        real_home = os.path.realpath(home)
        allowed = {
            os.path.relpath(k, real_home).split(os.sep)[0]
            for k in default_keep_paths([str(HERE)])
            if k.startswith(real_home + os.sep)
        }
        listed = {n for n in detail.removeprefix("entries:").split(",") if n}
        assert ok, detail
        assert listed <= allowed, (listed, allowed)


def test_linux_hide_plan() -> None:
    plan = linux_hide_plan(["/tmp", "/nonexistent-qm"], ["/tmp"])
    assert "/nonexistent-qm" not in plan
    with pytest.raises(ValueError, match="bad path"):
        linux_hide_plan(["relative"], [])
    with pytest.raises(ValueError, match="bad path"):
        linux_hide_plan(["/tmp\nM"], [])


def test_linux_hide_plan_binds_kept_paths_back(tmp_path: Path) -> None:
    hide = tmp_path / "home"
    keep = hide / "venv"
    keep.mkdir(parents=True)
    (hide / "other").mkdir()
    plan = linux_hide_plan([str(hide)], [str(keep), str(keep / "lib")]).splitlines()
    real = os.path.realpath
    assert plan == ["H" + real(hide), "K" + real(keep), "M"]


def test_macos_strict_profile_text() -> None:
    p = macos_strict_profile("/private/var/s", "/usr/bin/python3", ["/opt/py"])
    assert p.startswith("(version 1)\n(deny default)")
    assert '(subpath "/opt/py")' in p
    assert '(allow file-write* (subpath "/private/var/s"))' in p
    # dyld may map code from the Python install, never from the writable scratch folder.
    mapped = p.split("(allow file-map-executable", 1)[1].split(")\n(", 1)[0]
    assert '(subpath "/opt/py")' in mapped
    assert "/private/var/s" not in mapped
    assert "network" not in p
    assert "process-fork" not in p  # denied by default


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_strict_sandbox_runs_on_macos() -> None:
    s = sandbox(isolation=Isolation.SANDBOX_EXEC)
    out = s.run(model_request(GOOD, returns=[0.01, -0.02, 0.015]))
    assert out.ok, out.error


def test_linux_hide_plan_recreates_symlinks_on_the_way(tmp_path: Path) -> None:
    # uv's layout: the venv's python points through a minor-version link to the real folder.
    hide = tmp_path / "home"
    real_py = hide / "uv" / "cpython-3.12.13"
    (real_py / "bin").mkdir(parents=True)
    (real_py / "bin" / "python3.12").touch()
    link = hide / "uv" / "cpython-3.12"
    link.symlink_to(real_py)
    venv = tmp_path / "venv" / "bin"
    venv.mkdir(parents=True)
    exe = venv / "python"
    exe.symlink_to(link / "bin" / "python3.12")
    real = os.path.realpath
    plan = linux_hide_plan([str(hide)], [str(link), str(venv)], links=[str(exe)]).splitlines()
    assert plan == [
        "H" + real(hide),
        "K" + real(real_py),
        f"L{real(hide)}/uv/cpython-3.12\t{real_py}",
        "M",
    ]
    with pytest.raises(ValueError, match="bad path"):
        linux_hide_plan([], [], links=["/a\tb"])


# --------------------------------------------------------------------------------------
# Same code, same inputs, same result (exact replays)
# --------------------------------------------------------------------------------------

RANDOM_DRAWS = """
import random
import numpy as np

def compute(inputs):
    rng = np.random.default_rng()
    return {
        "py": random.random(),
        "np_global": float(np.random.normal()),
        "np_rng": float(rng.normal()),
        "seeded": float(np.random.default_rng(7).normal()),
        "seeded_by_name": float(np.random.default_rng(seed=7).normal()),
        "n": inputs["n"],
    }
"""


@pytest.mark.parametrize(
    "code",
    [
        "import datetime\ndef compute(i):\n    return {'d': datetime.date.today().day}",
        "from datetime import datetime\ndef compute(i):\n    return {'d': datetime.now().day}",
        "from datetime import datetime\ndef compute(i):\n    return {'d': datetime.utcnow().day}",
        "import pandas as pd\ndef compute(i):\n    return {'d': pd.Timestamp.now().day}",
        "import numpy as np\ndef compute(i):\n    return {'d': str(np.datetime64('now'))}",
        "import pandas as pd\ndef compute(i):\n    return {'d': pd.Timestamp(' Today ').day}",
        "import pandas as pd\ndef compute(i):\n    return {'d': pd.to_datetime(arg='now').day}",
    ],
)
def test_reading_the_clock_is_refused(code: str) -> None:
    check = model_code.check_code(code)
    assert not check.ok
    clock = "reading the clock is not allowed; pass the date in inputs"
    assert any(clock in p for p in check.problems)


@pytest.mark.parametrize(
    "code",
    [
        "import random\ndef compute(i):\n    return {'x': random.Random().random()}",
        "import numpy as np\ndef compute(i):\n"
        "    return {'x': np.random.Generator(np.random.PCG64()).random()}",
        "import numpy as np\ndef compute(i):\n    return {'x': np.random.RandomState().rand()}",
        "import numpy as np\ndef compute(i):\n    return {'x': np.random.RandomState(None).rand()}",
        "import numpy as np\ndef compute(i):\n    return {'x': np.random.PCG64(seed=None)}",
    ],
)
def test_generators_that_seed_from_the_system_are_refused(code: str) -> None:
    check = model_code.check_code(code)
    assert not check.ok
    assert any("draws its seed from the system; give it a seed" in p for p in check.problems)


def test_dates_passed_in_and_seeded_generators_still_pass() -> None:
    code = (
        "import random\nimport numpy as np\nimport pandas as pd\n"
        "def compute(inputs):\n"
        "    as_of = pd.Timestamp(inputs['as_of'])\n"
        "    r = random.Random(3).random() + np.random.Generator(np.random.PCG64(5)).random()\n"
        "    return {'days': (as_of - pd.Timestamp('2026-01-01')).days, 'r': r,\n"
        "            'label': 'now and today are fine as words'}\n"
    )
    assert model_code.check_code(code).ok


def test_random_draws_repeat_for_the_same_code_and_inputs() -> None:
    import random

    import numpy as np

    before_py, before_np = random.getstate(), np.random.get_state()[1].copy()
    real_default_rng = np.random.default_rng
    first = model_code.execute(RANDOM_DRAWS, {"n": 1})
    again = model_code.execute(RANDOM_DRAWS, {"n": 1})
    other = model_code.execute(RANDOM_DRAWS, {"n": 2})
    assert first == again
    assert first["py"] != other["py"]
    assert first["np_global"] != other["np_global"]
    assert first["np_rng"] != other["np_rng"]
    # A seed the code gives is kept.
    assert first["seeded"] == other["seeded"] == float(np.random.default_rng(7).normal())
    assert first["seeded_by_name"] == first["seeded"]
    # Nothing leaks out of the run.
    assert random.getstate() == before_py
    assert (np.random.get_state()[1] == before_np).all()
    assert np.random.default_rng is real_default_rng


@needs_os
def test_random_draws_repeat_in_the_strict_sandbox() -> None:
    s = sandbox()
    first = s.run(model_request(RANDOM_DRAWS, n=1))
    again = s.run(model_request(RANDOM_DRAWS, n=1))
    assert first.ok, first.error
    assert first.outputs == again.outputs
    today = "import datetime\ndef compute(i):\n    return {'d': datetime.date.today().day}"
    clock = s.run(model_request(today))
    assert not clock.ok
    assert "reading the clock" in (clock.error or "")
