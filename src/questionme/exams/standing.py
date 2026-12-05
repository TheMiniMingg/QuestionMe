"""Which topics a model's exams have switched on: one rule for reviews, setup, the doctor,
``questionme exams``, learning proposals and the PR check.

Two parts:

* **A pass belongs to the exam it was taken on.** :func:`exam_version` fingerprints a pack's
  exam from what decides its items and their grading: the exam spec, the generator
  modules (with the helper modules they import), the source of every calculation they
  call or that the spec's answer checks name, the exam framework and the exam prompt. Each
  run stores that fingerprint (``ExamResult.exam_version``). When any of those changes (a
  pack audit corrects an answer key, say), runs on the old exam stop counting and only that
  topic's exam has to be taken again. The fingerprint reads source text, so it is the same
  on every computer with the same QuestionMe, and a comment-only edit to one of those
  files also asks for a new run. Each calculation is read with everything it uses from the
  calculation modules: its helpers, constants and input and output models, and theirs in
  turn, so fixing a helper that an answer key depends on asks for a new run too.
* **Every model a review uses.** A review whose steps use several models
  (``review:<step>`` in ``step_models``) inspects a topic only when each of them has it on
  (:func:`on_for_all`); each model's runs are pooled on their own.
* **Runs are pooled.** Every full-length run of one exact model version on the current exam
  counts, the failed ones too: the topic is on while the pooled score (all right answers
  over all questions) is at or above the pass mark. A lucky run no longer switches a topic
  on for good, and a later poor run can switch it off again. Short try-outs
  (``exams run --items N``) are kept but never count.
* **Published runs count too.** Runs shipped with QuestionMe for the same model, server and
  exam (:mod:`questionme.exams.published`) are pooled with your own, so a popular model
  needs no exams of your own. Every place that asks which topics are on reads runs through
  :func:`questionme.exams.published.exam_rows`.

Runs recorded before exams were fingerprinted have no ``exam_version`` and do not count.
An exam this module cannot fingerprint (a test fake) has no version, and every run counts.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import re
import types
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from questionme.i18n import N_
from questionme.schemas import Domain, ExamResult

#: Changing how the fingerprint is made changes every fingerprint, so every exam is taken
#: again: bump only for a deliberate change.
FINGERPRINT_FORMAT = "2"

_CALC_CALL = re.compile(r"""\bcalc\(\s*["']([A-Za-z0-9_]+\.[A-Za-z0-9_]+)["']""")
_CACHE: dict[tuple[Any, ...], str] = {}


# --------------------------------------------------------------------------------------
# The exam's fingerprint
# --------------------------------------------------------------------------------------


def _text(obj: Any) -> str:
    """Source text of a module, class or function, with line endings normalised."""
    try:
        return inspect.getsource(obj).replace("\r\n", "\n")
    except (OSError, TypeError):
        return f"<no source: {getattr(obj, '__qualname__', getattr(obj, '__name__', obj))}>"


def _name(fn: Any) -> str | None:
    return getattr(fn, "__qualname__", None)


_CALC_PACKAGE = "questionme.calc"
#: Per calculation module: its top-level definitions' source by name, and the names it
#: imports from other calculation modules (local name -> (module, name), or (module, None)
#: for a module imported whole).
_MODULE_INDEX: dict[str, tuple[dict[str, str], dict[str, tuple[str, str | None]]]] = {}


def _module_index(
    modname: str,
) -> tuple[dict[str, str], dict[str, tuple[str, str | None]]]:
    found = _MODULE_INDEX.get(modname)
    if found is not None:
        return found
    import ast
    import importlib

    defs: dict[str, str] = {}
    imports: dict[str, tuple[str, str | None]] = {}
    try:
        source = _text(importlib.import_module(modname))
        tree = ast.parse(source)
    except (ImportError, SyntaxError):
        _MODULE_INDEX[modname] = (defs, imports)
        return defs, imports
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            defs[node.name] = ast.get_source_segment(source, node) or node.name
        elif isinstance(node, ast.Assign | ast.AnnAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            text = ast.get_source_segment(source, node) or ""
            for t in targets:
                for n in ast.walk(t):
                    if isinstance(n, ast.Name):
                        defs[n.id] = text
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = modname.split(".")
                base = ".".join(parts[: len(parts) - node.level] + ([base] if base else []))
            for alias in node.names:
                local = alias.asname or alias.name
                if base.startswith(_CALC_PACKAGE):
                    target = f"{base}.{alias.name}"
                    if target.startswith(_CALC_PACKAGE + ".") and _is_module(target):
                        imports[local] = (target, None)
                    else:
                        imports[local] = (base, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(_CALC_PACKAGE + "."):
                    imports[alias.asname or alias.name] = (alias.name, None)
    _MODULE_INDEX[modname] = (defs, imports)
    return defs, imports


def _is_module(name: str) -> bool:
    import importlib.util

    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _calc_sources(fn: Any) -> str:
    """The source of a calculation function and of everything it uses from the calculation
    modules (helpers, constants, input and output models), followed transitively. Names are
    matched by their text, so a local variable that shares a helper's name adds that helper
    too: harmless, the fingerprint only gets wider."""
    import ast

    start_mod = getattr(fn, "__module__", "") or ""
    start = getattr(fn, "__name__", "") or ""
    if not start_mod.startswith(_CALC_PACKAGE):
        return _text(fn)
    seen: dict[tuple[str, str], str] = {}
    todo: list[tuple[str, str]] = [(start_mod, start)]
    while todo:
        mod, name = todo.pop()
        if (mod, name) in seen:
            continue
        defs, imports = _module_index(mod)
        if name in defs:
            # The function itself is read like every other source in the fingerprint.
            src = _text(fn) if (mod, name) == (start_mod, start) else defs[name]
            seen[(mod, name)] = src
            try:
                tree = ast.parse(src)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    ref = node.id
                    if ref in defs and (mod, ref) not in seen:
                        todo.append((mod, ref))
                    elif ref in imports:
                        tmod, tname = imports[ref]
                        if tname is not None:
                            todo.append((tmod, tname))
                elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                    imp = imports.get(node.value.id)
                    if imp is not None and imp[1] is None:
                        todo.append((imp[0], node.attr))
        elif name in imports and imports[name][1] is not None:
            todo.append(imports[name])  # type: ignore[arg-type]
        else:
            seen[(mod, name)] = ""
    return "\n".join(f"# {mod}.{name}\n{src}" for (mod, name), src in sorted(seen.items()) if src)


def _modules_of(generator: Any) -> list[types.ModuleType]:
    """The generator's own module and the sibling helper modules it imports from."""
    mod = inspect.getmodule(generator)
    if mod is None:
        return []
    package = mod.__name__.rpartition(".")[0]
    found = {mod.__name__: mod}
    for value in vars(mod).values():
        other = value if isinstance(value, types.ModuleType) else inspect.getmodule(value)
        if other is None or other is mod or not package:
            continue
        if other.__name__.startswith(package + "."):
            found[other.__name__] = other
    return [found[name] for name in sorted(found)]


def exam_version(exam: Any) -> str | None:
    """A 16-character fingerprint of a pack exam (``None`` for an exam that is not a
    :class:`~questionme.exams.framework.PackExam`)."""
    from questionme.exams.framework import PackExam

    if not isinstance(exam, PackExam):
        return None
    spec = exam.pack.exam_spec
    gens = {f.id: exam._gens[f.id] for f in spec.families if f.id in exam._gens}
    own = _own_pack_files(exam.pack)
    key = (
        exam.pack.ref,
        str(getattr(exam.pack, "path", "")),
        tuple(sorted((fid, id(fn)) for fid, fn in gens.items())),
        tuple((name, len(data)) for name, data in own),
        hashlib.sha256(b"".join(data for _, data in own)).hexdigest() if own else "",
    )
    cached = _CACHE.get(key)
    if cached is None:
        cached = _CACHE[key] = _fingerprint(exam, gens)
    return cached


#: A pack of the user's own is read whole into its exam's fingerprint; past this size the
#: rest of a file is left out (packs are a few hundred KB at most).
OWN_PACK_FILE_LIMIT = 2_000_000


def _own_pack_files(pack: Any) -> list[tuple[str, bytes]]:
    """Every file of a pack from the user's own folders (``[]`` for a built-in pack), so a
    user's edit to any of its knowledge, checks or exam asks for a new exam run: Roadmap v3's
    "edit knowledge and checks (versioned, re-examined)"."""
    from pathlib import Path

    from questionme.packs.configured import is_builtin_folder

    folder = getattr(pack, "path", None)
    if not isinstance(folder, Path) or not folder.is_dir() or is_builtin_folder(folder):
        return []
    out: list[tuple[str, bytes]] = []
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if not path.is_file() or any(
            part.startswith(".") or part == "__pycache__" for part in rel.parts
        ):
            continue
        try:
            with path.open("rb") as fh:
                data = fh.read(OWN_PACK_FILE_LIMIT)
        except OSError:
            data = b"<unreadable>"
        out.append((rel.as_posix(), data.replace(b"\r\n", b"\n")))
    return out


def _fingerprint(exam: Any, gens: Mapping[str, Any]) -> str:
    from questionme import calc as calc_registry
    from questionme.calc.capabilities import functions_for
    from questionme.exams import framework, runner

    spec = exam.pack.exam_spec
    parts: list[tuple[str, str]] = [("format", FINGERPRINT_FORMAT)]
    parts.append(
        (
            "spec",
            json.dumps(
                {
                    "pass_threshold": spec.pass_threshold,
                    "items_per_run": spec.items_per_run,
                    "families": [
                        [f.id, f.answer_check, f.planted_flaw, _name(gens.get(f.id))]
                        for f in spec.families
                    ],
                },
                sort_keys=True,
            ),
        )
    )
    modules: dict[str, types.ModuleType] = {framework.__name__: framework}
    names: set[str] = set()
    for f in spec.families:
        if f.id in gens:
            for mod in _modules_of(gens[f.id]):
                modules[mod.__name__] = mod
        if f.answer_check.startswith("calc:"):
            try:
                names.update(functions_for(f.answer_check.removeprefix("calc:")))
            except KeyError:
                names.add(f"<unknown capability {f.answer_check}>")
    for name in sorted(modules):
        source = _text(modules[name])
        parts.append((f"module:{name}", source))
        if name != framework.__name__:
            names.update(_CALC_CALL.findall(source))
    calcs = {c.name: c for c in calc_registry.all_calcs()}
    for name in sorted(names):
        found = calcs.get(name)
        if found is None:
            parts.append((f"calc:{name}", "<missing>"))
            continue
        # The function and everything it uses from the calculation modules (each module is
        # parsed once and cached, so this stays fast).
        parts.append((f"calc:{name}", _calc_sources(type(found)._fn)))
    parts.append(("system", runner.EXAM_SYSTEM))
    for name, raw in _own_pack_files(exam.pack):
        parts.append((f"own-pack:{name}", raw.decode("utf-8", errors="replace")))
    h = hashlib.sha256()
    for label, text in parts:
        data = text.encode("utf-8")
        h.update(f"{label}\0{len(data)}\0".encode())
        h.update(data)
    return h.hexdigest()[:16]


# --------------------------------------------------------------------------------------
# Pooled standing per topic
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ExamInfo:
    """What the current exam for a topic is: its fingerprint and pass mark."""

    pack_id: str
    version: str | None
    threshold: float
    items_per_run: int


def current_exams(packs: Iterable[Any]) -> dict[Domain, ExamInfo]:
    """The current exam of each topic among ``packs`` (packs without an exam are left out).

    One exam per topic: a built-in pack's (or the user's pack that replaces it, with the
    same id) wins over a pack the user added to the topic, then the first one found."""
    from questionme.packs.configured import builtin_ids

    builtin = builtin_ids()
    out: dict[Domain, ExamInfo] = {}
    for pack in packs:
        pid = str(getattr(pack, "id", pack.domain.value))
        held = out.get(pack.domain)
        if held is not None and (held.pack_id in builtin or pid not in builtin):
            continue
        try:
            exam = pack.exam()
        except Exception:  # a pack whose exam cannot be built has no exam to pass
            exam = None
        if exam is None:
            continue
        out[pack.domain] = ExamInfo(
            pack_id=pid,
            version=exam_version(exam),
            threshold=float(exam.pass_threshold),
            items_per_run=int(exam.items_per_run),
        )
    return out


@dataclass(frozen=True)
class Standing:
    """A topic's exam standing for one model: pooled over the runs that count."""

    domain: Domain
    passed: bool
    threshold: float
    correct: int = 0
    total: int = 0
    model: str | None = None
    """The exact model version whose runs were pooled."""
    result_ids: tuple[str, ...] = ()
    latest: datetime | None = None
    older: int = 0
    """Runs on an earlier version of this exam (or from before exams had versions)."""
    tryouts: int = 0
    """Runs shorter than the exam (``--items N``)."""
    others: tuple[str, ...] = field(default=())
    """Other exact versions of the model with runs that count, not pooled with this one."""
    published: int = 0
    """How many of the pooled runs were published with QuestionMe rather than taken here."""

    @property
    def runs(self) -> int:
        return len(self.result_ids)

    @property
    def score(self) -> float:
        return self.correct / self.total if self.total else 0.0

    def line(self) -> str:
        """One line for ``questionme exams``."""
        from questionme.i18n import tr

        older = (
            tr(
                "; {runs} on an earlier exam version not counted",
                runs=_runs(self.older),
            )
            if self.older
            else ""
        )
        if not self.runs:
            text = (
                tr("no full run yet ({runs})", runs=_runs(self.tryouts, "try-out"))
                if self.tryouts
                else tr("not taken")
            )
            return text + older
        published = ""
        if self.published == self.runs:
            published = tr("; published with QuestionMe")
        elif self.published:
            published = tr("; {count} of them published with QuestionMe", count=self.published)
        return (
            tr(
                "{state} ({correct}/{total} over {runs}, needs {threshold})",
                state=tr("passed") if self.passed else tr("not passed"),
                correct=self.correct,
                total=self.total,
                runs=_runs(self.runs, "full run"),
                threshold=f"{self.threshold:.0%}",
            )
            + published
            + older
        )


#: ``(one, several)`` for each kind of run, as catalog keys.
_RUN_WORDS = {
    "run": (N_("{count} run"), N_("{count} runs")),
    "try-out": (N_("{count} try-out"), N_("{count} try-outs")),
    "full run": (N_("{count} full run"), N_("{count} full runs")),
}


def _runs(n: int, what: str = "run") -> str:
    from questionme.i18n import tr

    return tr(_RUN_WORDS[what][n != 1], count=n)


def standing(
    results: Iterable[ExamResult],
    domain: Domain,
    model: str,
    *,
    exam: ExamInfo | None = None,
) -> Standing:
    """``domain``'s standing for ``model`` (the configured name; dated snapshots of it
    count). ``results`` may hold any runs: those for other domains or models are skipped.

    Each exact model version is pooled on its own; the topic is on when any version's pooled
    score reaches the pass mark (the current exam's, or the runs' own when ``exam`` is not
    known), and the standing shown is that version's, else the best-scoring one's.
    """
    from questionme.exams.published import PublishedRun, published_count
    from questionme.review.loop import is_version_of

    groups: dict[str, list[ExamResult]] = {}
    older = tryouts = 0
    for r in results:
        if r.domain != domain or not is_version_of(r.model, model):
            continue
        if exam is not None and exam.version is not None and r.exam_version != exam.version:
            # A published run on an earlier exam is not one you took or can take again.
            older += not isinstance(r, PublishedRun)
            continue
        if not r.full_length:
            tryouts += not isinstance(r, PublishedRun)
            continue
        groups.setdefault(r.model, []).append(r)
    default_threshold = exam.threshold if exam is not None else 0.8
    candidates: list[Standing] = []
    for exact, runs in groups.items():
        threshold = exam.threshold if exam is not None else max(r.pass_threshold for r in runs)
        correct = sum(r.items_correct for r in runs)
        total = sum(r.items_total for r in runs)
        candidates.append(
            Standing(
                domain=domain,
                passed=total > 0 and correct / total >= threshold,
                threshold=threshold,
                correct=correct,
                total=total,
                model=exact,
                result_ids=tuple(r.id for r in sorted(runs, key=lambda r: r.created_at)),
                latest=max(r.created_at for r in runs),
                published=published_count(runs),
            )
        )
    if not candidates:
        return Standing(
            domain=domain, passed=False, threshold=default_threshold, older=older, tryouts=tryouts
        )
    best = max(candidates, key=lambda s: (s.passed, s.score, s.latest or datetime.min))
    others = tuple(sorted(s.model for s in candidates if s is not best and s.model))
    return Standing(
        domain=best.domain,
        passed=best.passed,
        threshold=best.threshold,
        correct=best.correct,
        total=best.total,
        model=best.model,
        result_ids=best.result_ids,
        latest=best.latest,
        older=older,
        tryouts=tryouts,
        others=others,
        published=best.published,
    )


def standings(
    results: Iterable[ExamResult],
    model: str,
    exams: Mapping[Domain, ExamInfo],
    domains: Sequence[Domain] | None = None,
) -> dict[Domain, Standing]:
    """:func:`standing` for each of ``domains`` (default: every topic in ``exams``)."""
    rows = list(results)
    wanted = list(domains) if domains is not None else list(exams)
    return {d: standing(rows, d, model, exam=exams.get(d)) for d in wanted}


def on_for(
    store: Any,
    provider: str,
    model: str,
    exams: Mapping[Domain, ExamInfo],
    settings: Any = None,
) -> set[Domain]:
    """The topics among ``exams`` switched on for ``model``: its runs in ``store`` and the
    published runs that count under ``settings`` (none without settings)."""
    from questionme.exams.published import exam_rows

    rows = exam_rows(store, provider, settings)
    return {d for d, s in standings(rows, model, exams).items() if s.passed}


def on_for_all(
    store: Any,
    models: Sequence[tuple[str, str]],
    exams: Mapping[Domain, ExamInfo],
    settings: Any = None,
) -> set[Domain]:
    """The topics among ``exams`` switched on for every one of ``models`` (provider, model):
    what a review that uses all of them inspects."""
    out: set[Domain] | None = None
    for provider, model in models:
        on = on_for(store, provider, model, exams, settings)
        out = on if out is None else out & on
    return out or set()


def builtin_exams() -> dict[Domain, ExamInfo]:
    """:func:`current_exams` of the installed packs: the built-in ones and the user's own
    pack folders, including packs turned off (empty when none load)."""
    try:
        from questionme.packs.configured import load_installed
    except ImportError:  # pragma: no cover - packs always ship today
        return {}
    return current_exams(load_installed())


__all__ = [
    "FINGERPRINT_FORMAT",
    "ExamInfo",
    "Standing",
    "builtin_exams",
    "current_exams",
    "exam_version",
    "on_for",
    "on_for_all",
    "standing",
    "standings",
]
