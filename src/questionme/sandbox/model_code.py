"""Model-written calculations (roadmap step 6): the contract, the static checks, and the
restricted namespace the sandbox worker runs them in.

When no tested function fits, the review may ask the model to write a short calculation. It
runs only inside the sandbox, only under an OS isolation layer (never the plain-process
fallback), and its results are labelled ``model_written`` everywhere they appear.

The contract: the code defines ``compute(inputs: dict) -> dict``. ``inputs`` is the JSON the
review passed; the returned dict maps output names to numbers, booleans, short strings, or
lists and dicts of them. numpy values and arrays are converted.

Three layers stand between that code and anything it should not touch, strongest first:

1. **The operating system** (``isolation.py``): no network, writes only to scratch, and in
   model-code mode reads limited to the Python installation (macOS: a deny-by-default
   Seatbelt profile; Linux: the user's home, the data folder and temp folders are hidden
   behind empty mounts; Docker: only the image).
2. **The audit hook** (``guard.py``): no sockets, processes or writes outside scratch.
3. **These checks**: imports limited to a list of math and data libraries, no file or
   dynamic-code builtins, no dunder attributes, and no library calls that read or write
   files or evaluate strings as code. They are a convenience and an early, readable refusal;
   the layers above are the barrier, and the tests check them with these checks bypassed.

The same code with the same inputs gives the same result, so an exact replay of a review
reproduces it: reading the clock is refused (the date goes in ``inputs``), and random draws
are seeded from the code and its inputs (``random``, numpy's global generator and
``numpy.random.default_rng()`` without a seed; other generators must be given a seed).
"""

from __future__ import annotations

import ast
import builtins
import hashlib
import json
import math
import random
import sys
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

from pydantic import Field

from questionme.schemas import QMModel

MAX_CODE_CHARS = 20_000
MAX_OUTPUT_ITEMS = 20_000
MAX_STRING_CHARS = 200
MAX_DEPTH = 4
MODULE_NAME = "__qm_model__"
FILENAME = "<model-code>"

#: Top-level modules model-written code may import (and their submodules, minus the
#: blocked ones below).
ALLOWED_MODULES: frozenset[str] = frozenset(
    {
        "math",
        "cmath",
        "statistics",
        "decimal",
        "fractions",
        "itertools",
        "functools",
        "collections",
        "heapq",
        "bisect",
        "datetime",
        "random",
        "numpy",
        "scipy",
        "pandas",
        "statsmodels",
        "arch",
    }
)

#: Submodules refused even under an allowed package: file I/O, foreign code, formula strings
#: (patsy evaluates formulas as Python), and test helpers that spawn processes.
BLOCKED_SUBMODULES: tuple[str, ...] = (
    "numpy.ctypeslib",
    "numpy.distutils",
    "numpy.f2py",
    "numpy.lib.format",
    "numpy.lib.npyio",
    "numpy.testing",
    "scipy.io",
    "scipy.datasets",
    "scipy._lib",
    "pandas.io",
    "pandas.testing",
    "pandas.util",
    "statsmodels.formula",
    "statsmodels.datasets",
    "statsmodels.iolib",
)

#: Builtins that are not available to model-written code.
BLOCKED_BUILTINS: frozenset[str] = frozenset(
    {
        "__import__",
        "open",
        "eval",
        "exec",
        "compile",
        "input",
        "breakpoint",
        "globals",
        "locals",
        "vars",
        "getattr",
        "setattr",
        "delattr",
        "help",
        "exit",
        "quit",
        "memoryview",
        "copyright",
        "credits",
        "license",
        "__loader__",
        "__spec__",
    }
)

#: Attribute names refused on any object: file I/O and string evaluation in numpy and
#: pandas, formula interfaces, and frame or code introspection.
BLOCKED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "load",
        "loads",
        "save",
        "savez",
        "savez_compressed",
        "fromfile",
        "tofile",
        "loadtxt",
        "savetxt",
        "genfromtxt",
        "fromregex",
        "memmap",
        "DataSource",
        "ctypeslib",
        "ctypes",
        "eval",
        "query",
        "formula",
        "from_formula",
        "io",
        "os",
        "sys",
        "subprocess",
        "builtins",
        "importlib",
        "f_globals",
        "f_locals",
        "f_back",
        "f_builtins",
        "gi_frame",
        "gi_code",
        "cr_frame",
        "ag_frame",
        "tb_frame",
        "co_code",
        "func_globals",
        "system",
        "popen",
        "spawn",
        # More file, network and code-evaluation entry points in the allowed libraries.
        "open_memmap",
        "load_pickle",
        "HDFStore",
        "ExcelWriter",
        "ExcelFile",
        "get_rdataset",
        "webdoc",
        "ForwardRef",
        "get_type_hints",
        "safe_eval",
        # Standard modules and helpers that public library modules re-export under plain
        # names (``numpy.ma.core.operator``, ``pandas.core.common.inspect``,
        # ``statsmodels.tsa.x13.Path``): reflection by string and file access.
        "operator",
        "attrgetter",
        "methodcaller",
        "inspect",
        "pathlib",
        "Path",
        "tempfile",
        "webbrowser",
        "codecs",
        "pytest",
        "tests",
        "conftest",
    }
)

#: pandas ``to_*`` methods that write somewhere; the in-memory ones stay allowed.
_WRITE_TO = frozenset(
    {
        "to_csv",
        "to_pickle",
        "to_parquet",
        "to_excel",
        "to_json",
        "to_hdf",
        "to_sql",
        "to_feather",
        "to_html",
        "to_latex",
        "to_markdown",
        "to_stata",
        "to_xml",
        "to_clipboard",
        "to_orc",
        "to_gbq",
        "tofile",
    }
)


#: Dunder names refused even inside strings (``str.format`` can reach attributes by name).
_DUNDER_WORDS = (
    "__class__",
    "__globals__",
    "__subclasses__",
    "__builtins__",
    "__import__",
    "__code__",
    "__dict__",
    "__base__",
    "__mro__",
    "__getattribute__",
)


#: Attributes that read the clock (``datetime.now()``, ``date.today()``,
#: ``pd.Timestamp.utcnow()``): a result that depends on when it ran cannot be replayed.
CLOCK_ATTRIBUTES = frozenset({"now", "today", "utcnow"})

#: Constructors that take a date string, where ``"now"`` or ``"today"`` also read the clock
#: (``np.datetime64("now")``, ``pd.Timestamp("today")``, ``pd.to_datetime("now")``).
_DATE_FROM_TEXT = frozenset(
    {"datetime64", "Timestamp", "to_datetime", "DatetimeIndex", "date_range", "bdate_range"}
)

#: Random generators that draw their seed from the operating system unless given one.
_NEEDS_SEED = frozenset(
    {
        "Random",
        "RandomState",
        "SeedSequence",
        "PCG64",
        "PCG64DXSM",
        "MT19937",
        "Philox",
        "SFC64",
    }
)


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    return func.id if isinstance(func, ast.Name) else ""


def _reads_clock(node: ast.Call) -> bool:
    """``np.datetime64("now")`` and the like."""
    if _call_name(node) not in _DATE_FROM_TEXT:
        return False
    return any(
        isinstance(arg, ast.Constant)
        and isinstance(arg.value, str)
        and arg.value.strip().lower() in ("now", "today")
        for arg in [*node.args, *(k.value for k in node.keywords)]
    )


def _no_seed(node: ast.Call) -> bool:
    """``Random()``, ``RandomState(None)``, ``PCG64(seed=None)``: seeded by the system."""
    given = [*node.args, *(k.value for k in node.keywords)]
    return all(isinstance(a, ast.Constant) and a.value is None for a in given)


_CLOCK = "reading the clock is not allowed; pass the date in inputs"


class CodeCheck(QMModel):
    ok: bool
    problems: list[str] = Field(default_factory=list)
    sha256: str
    imports: list[str] = Field(default_factory=list)

    @property
    def error(self) -> str:
        return "model-written code refused: " + "; ".join(self.problems)


def code_sha256(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def function_name(code: str) -> str:
    """The calculation name model-written code runs under: ``model.code_<hash>``."""
    return f"model.code_{code_sha256(code)[:12]}"


def _private_or_test(part: str) -> bool:
    return part.startswith(("_", "test_")) or part in ("tests", "testing", "conftest")


def module_allowed(name: str) -> bool:
    top = name.split(".")[0]
    if top not in ALLOWED_MODULES:
        return False
    return not any(name == b or name.startswith(b + ".") for b in BLOCKED_SUBMODULES)


def _module_allowed_in_source(name: str) -> bool:
    """:func:`module_allowed`, and not a private module or a test suite.

    Private modules (``numpy.lib._datasource``, ``pandas._testing``) and test suites are
    never needed for a calculation, and they hand out ``open``, ``pathlib``, ``shutil`` and
    ``operator`` under names the attribute checks cannot know. Only imports written in the
    code are held to this: the runtime import hook also sees imports that numpy's C code
    makes on the model code's behalf (``numpy._core._methods``), which must go through.
    """
    return module_allowed(name) and not any(_private_or_test(p) for p in name.split(".")[1:])


#: Last parts of the blocked submodules (``np.testing``, ``sm.datasets``...), refused as
#: attributes too, so the blocked module cannot be reached through its parent. ``format``
#: (numpy.lib.format) stays allowed as a name because ``str.format`` is everywhere.
_BLOCKED_SUBMODULE_NAMES = frozenset(b.rsplit(".", 1)[-1] for b in BLOCKED_SUBMODULES) - {"format"}


def _attr_blocked(attr: str) -> bool:
    # Private and dunder attributes are never needed for a calculation, and they are how
    # introspection escapes start (frames, code objects, ``ForwardRef._evaluate``).
    if attr.startswith("_"):
        return True
    if attr in BLOCKED_ATTRIBUTES or attr in _WRITE_TO or attr in _BLOCKED_SUBMODULE_NAMES:
        return True
    return attr.startswith("read_") or "pickle" in attr


def _method_name_blocked(text: str) -> bool:
    """A string that names a blocked method or builtin (``"eval"``, ``"to_csv"``,
    ``"_evaluate"``). Plain separators such as ``"_"`` or ``"__"`` are fine."""
    if not text.isidentifier() or not text.strip("_"):
        return False
    return _attr_blocked(text) or text in BLOCKED_BUILTINS


def _is_lookup(node: ast.Call) -> bool:
    """``d.get("load")``, ``d.pop(...)`` and ``print(...)`` take keys or text, not names."""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr in ("get", "pop", "setdefault")
    return isinstance(func, ast.Name) and func.id == "print"


def check_code(code: str) -> CodeCheck:
    """Static checks run before the code is sent to the sandbox (and again inside it)."""
    sha = code_sha256(code)
    problems: list[str] = []
    imports: list[str] = []
    if len(code) > MAX_CODE_CHARS:
        return CodeCheck(
            ok=False, problems=[f"longer than {MAX_CODE_CHARS} characters"], sha256=sha
        )
    try:
        tree = ast.parse(code, filename=FILENAME)
    except SyntaxError as exc:
        return CodeCheck(
            ok=False, problems=[f"syntax error on line {exc.lineno}: {exc.msg}"], sha256=sha
        )
    has_compute = any(
        isinstance(n, ast.FunctionDef) and n.name == "compute" and len(n.args.args) == 1
        for n in tree.body
    )
    if not has_compute:
        problems.append("define a top-level function compute(inputs) that returns a dict")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
                if not _module_allowed_in_source(alias.name):
                    problems.append(f"line {node.lineno}: import of {alias.name!r} is not allowed")
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level:
                problems.append(f"line {node.lineno}: relative imports are not allowed")
                continue
            imports.append(mod)
            if not _module_allowed_in_source(mod):
                problems.append(f"line {node.lineno}: import from {mod!r} is not allowed")
            for alias in node.names:
                full = f"{mod}.{alias.name}"
                if alias.name == "*":
                    problems.append(f"line {node.lineno}: star imports are not allowed")
                elif _attr_blocked(alias.name) or (
                    _module_allowed_in_source(mod) and not _module_allowed_in_source(full)
                ):
                    problems.append(f"line {node.lineno}: importing {alias.name!r} is not allowed")
        elif isinstance(node, ast.Attribute) and node.attr in CLOCK_ATTRIBUTES:
            problems.append(f"line {node.lineno}: {_CLOCK} (.{node.attr})")
        elif isinstance(node, ast.Attribute) and _attr_blocked(node.attr):
            problems.append(f"line {node.lineno}: attribute {node.attr!r} is not allowed")
        elif isinstance(node, ast.Name) and (
            node.id in BLOCKED_BUILTINS or (node.id.startswith("__") and node.id.endswith("__"))
        ):
            problems.append(f"line {node.lineno}: name {node.id!r} is not allowed")
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and any(w in node.value for w in _DUNDER_WORDS)
        ):
            problems.append(f"line {node.lineno}: a string naming a dunder attribute")
        elif isinstance(node, ast.Call) and _reads_clock(node):
            problems.append(f"line {node.lineno}: {_CLOCK}")
        elif isinstance(node, ast.Call) and _call_name(node) in _NEEDS_SEED and _no_seed(node):
            problems.append(
                f"line {node.lineno}: {_call_name(node)}() draws its seed from the system; "
                "give it a seed, or use numpy.random.default_rng(), which is seeded for you"
            )
        elif isinstance(node, ast.Call) and not _is_lookup(node):
            # Methods called by name (``df.agg("eval", ...)``, ``s.apply("to_csv")``).
            for arg in [*node.args, *(k.value for k in node.keywords)]:
                if (
                    isinstance(arg, ast.Constant)
                    and isinstance(arg.value, str)
                    and _method_name_blocked(arg.value)
                ):
                    problems.append(
                        f"line {node.lineno}: passing {arg.value!r} as a method name is not allowed"
                    )
    # Keep the list short and stable.
    seen: list[str] = []
    for p in problems:
        if p not in seen:
            seen.append(p)
    return CodeCheck(ok=not seen, problems=seen[:20], sha256=sha, imports=sorted(set(imports)))


# --------------------------------------------------------------------------------------
# Inside the worker
# --------------------------------------------------------------------------------------


def _restricted_import(real_import: Callable[..., Any]) -> Callable[..., Any]:
    def guarded(
        name: str,
        globals: Any = None,
        locals: Any = None,
        fromlist: Any = (),
        level: int = 0,
    ) -> Any:
        # Only imports written in the model's own code are restricted; the libraries it
        # calls import what they need as usual.
        caller = sys._getframe(1).f_globals.get("__name__")
        if caller == MODULE_NAME:
            if level or not module_allowed(name):
                raise ImportError(f"sandbox: import of {name!r} is not allowed")
            for item in fromlist or ():
                if _attr_blocked(str(item)) or not module_allowed(f"{name}.{item}"):
                    raise ImportError(f"sandbox: importing {item!r} from {name!r} is not allowed")
        return real_import(name, globals, locals, fromlist, level)

    return guarded


def safe_builtins() -> dict[str, Any]:
    allowed = {k: v for k, v in vars(builtins).items() if k not in BLOCKED_BUILTINS}
    allowed["__import__"] = _restricted_import(builtins.__import__)
    allowed["__build_class__"] = builtins.__build_class__  # class statements need it
    return allowed


def to_json(value: Any, depth: int = 0, budget: list[int] | None = None) -> Any:
    """Convert a result to JSON-safe values; refuse anything else."""
    budget = budget if budget is not None else [MAX_OUTPUT_ITEMS]
    budget[0] -= 1
    if budget[0] < 0:
        raise ValueError(f"output has more than {MAX_OUTPUT_ITEMS} values")
    if depth > MAX_DEPTH:
        raise ValueError(f"output is nested deeper than {MAX_DEPTH} levels")
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        if abs(value) > 2**63:
            return float(value)
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("output holds NaN or infinity; return None or a string instead")
        return value
    if isinstance(value, str):
        if len(value) > MAX_STRING_CHARS:
            raise ValueError(f"output strings must be at most {MAX_STRING_CHARS} characters")
        return value
    np = sys.modules.get("numpy")
    if np is not None:
        if isinstance(value, np.generic):
            return to_json(value.item(), depth, budget)
        if isinstance(value, np.ndarray):
            return to_json(value.tolist(), depth, budget)
    pd = sys.modules.get("pandas")
    if pd is not None and isinstance(value, pd.Series | pd.Index):
        return to_json(value.tolist(), depth, budget)
    if isinstance(value, list | tuple):
        return [to_json(v, depth + 1, budget) for v in value]
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if not isinstance(k, str) or not k or len(k) > 80:
                raise ValueError("output keys must be strings of 1 to 80 characters")
            out[k] = to_json(v, depth + 1, budget)
        return out
    raise ValueError(f"output holds a {type(value).__name__}; return numbers, strings or lists")


def run_seed(code: str, inputs: dict[str, Any]) -> int:
    """The random seed for one run: the same code with the same inputs draws the same
    numbers, so an exact replay of the review reproduces the result."""
    canonical = json.dumps(inputs, sort_keys=True, default=str, ensure_ascii=False)
    digest = hashlib.sha256(f"{code}\0{canonical}".encode()).digest()
    return int.from_bytes(digest[:4], "big")


@contextmanager
def seeded_randomness(seed: int) -> Iterator[None]:
    """Seed ``random`` and numpy's global generator, and make ``default_rng()`` without a
    seed use ``seed``; put everything back afterwards."""
    py_state = random.getstate()
    random.seed(seed)
    np = sys.modules.get("numpy")
    np_state: Any = None
    real_default_rng: Any = None
    if np is not None:
        np_state = np.random.get_state()
        np.random.seed(seed)
        real_default_rng = np.random.default_rng

        run_seed_value = seed

        def default_rng(seed: Any = None) -> Any:
            return real_default_rng(run_seed_value if seed is None else seed)

        np.random.default_rng = default_rng
    try:
        yield
    finally:
        random.setstate(py_state)
        if np is not None:
            np.random.set_state(np_state)
            np.random.default_rng = real_default_rng


def execute(code: str, inputs: dict[str, Any]) -> dict[str, Any]:
    """Run model-written code (inside the worker, after the guard is installed)."""
    check = check_code(code)
    if not check.ok:
        raise PermissionError(check.error)
    namespace: dict[str, Any] = {"__name__": MODULE_NAME, "__builtins__": safe_builtins()}
    try:
        with seeded_randomness(run_seed(code, inputs)):
            compiled = compile(code, FILENAME, "exec")
            exec(compiled, namespace)  # noqa: S102 - only inside the isolated sandbox worker
            compute = namespace.get("compute")
            if not callable(compute):
                raise TypeError("compute is not a function")
            result = compute(inputs)
    except Exception as exc:
        raise RuntimeError(describe_failure(exc)) from None
    if not isinstance(result, dict):
        raise TypeError("compute must return a dict of named outputs")
    if not result:
        raise ValueError("compute returned no outputs")
    out = to_json(result)
    assert isinstance(out, dict)
    return out


def describe_failure(exc: BaseException) -> str:
    """The error and the line of model code it came from (no host paths)."""
    lines = [
        f.lineno
        for f in traceback.extract_tb(exc.__traceback__)
        if f.filename == FILENAME and f.lineno is not None
    ]
    where = f" (line {lines[-1]})" if lines else ""
    msg = str(exc).replace("\n", " ")[:600]
    return f"{type(exc).__name__}{where}: {msg}"
