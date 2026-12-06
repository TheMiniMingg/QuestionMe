"""Published exam runs: signed files that count as runs of your own only on the exact same
provider, model, server and exam, and whose every answer re-grades from its seed.

Keys are made at runtime; no key material is written in this file."""

from __future__ import annotations

import base64
import json
import re
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from typer.testing import CliRunner

from questionme.config.settings import (
    ModelChoice,
    ProviderConfig,
    ProviderKind,
    ReviewDefaults,
    Settings,
    save_settings,
)
from questionme.exams import published as pub
from questionme.exams.framework import PackExam
from questionme.exams.standing import ExamInfo, exam_version, on_for, on_for_all, standing
from questionme.interfaces.cli.app import build_app
from questionme.packs.loader import load_packs
from questionme.review.loop import ExamPolicy
from questionme.schemas import Domain, ExamAnswer, ExamResult, utcnow
from questionme.store import Store

from fakes import MemoryKeyring

MODEL = "claude-opus-5-5"
ANTHROPIC = "https://api.anthropic.com"
cli_runner = CliRunner()


@pytest.fixture(scope="module")
def exam() -> PackExam:
    found = {p.id: p for p in load_packs()}["core_reasoning"].exam()
    assert isinstance(found, PackExam)
    return found


@pytest.fixture
def maintainer() -> Ed25519PrivateKey:
    return Ed25519PrivateKey.generate()


@pytest.fixture
def shipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, maintainer: Ed25519PrivateKey
) -> Iterator[Path]:
    """An empty folder of published files, and ``maintainer`` trusted."""
    folder = tmp_path / "published_runs"
    folder.mkdir()
    monkeypatch.setattr(pub, "RUNS_DIR", folder)
    monkeypatch.setattr(pub, "TRUSTED_SIGNERS", {_sid(maintainer): _trusted(maintainer)})
    pub.reset_cache()
    yield folder
    pub.reset_cache()


#: The folder of exam results that ships with QuestionMe. Every other test sees none
#: (tests/conftest.py), so only the tests of the shipped files themselves read it.
SHIPPED_RUNS_DIR = Path(pub.__file__).with_name("published_runs")


@pytest.fixture
def the_shipped_files(monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """The exam results that really ship."""
    monkeypatch.setattr(pub, "RUNS_DIR", SHIPPED_RUNS_DIR)
    pub.reset_cache()
    yield SHIPPED_RUNS_DIR
    pub.reset_cache()


def _public(maintainer: Ed25519PrivateKey) -> str:
    return base64.b64encode(pub.public_raw(maintainer)).decode("ascii")


def _sid(maintainer: Ed25519PrivateKey) -> str:
    return pub.signer_id(pub.public_raw(maintainer))


def _trusted(maintainer: Ed25519PrivateKey) -> pub.TrustedSigner:
    return pub.TrustedSigner(public=_public(maintainer), holder="test maintainer")


def _key_answer(spec: dict[str, Any]) -> object:
    return spec["value"]


def _wrong_answer(spec: dict[str, Any]) -> object:
    kind = spec["kind"]
    if kind == "number":
        return float(spec["value"]) * 3 + 7
    if kind == "flag":
        return not spec["value"]
    if kind == "choice":
        return next(o for o in spec["options"] if o != spec["value"])
    return []


def answered_run(
    exam: PackExam,
    *,
    wrong: int = 0,
    seed: int = 11,
    provider: str = "anthropic",
    model: str = MODEL,
    days_ago: float = 0,
    endpoint: str | None = ANTHROPIC,
) -> ExamResult:
    """A full run of ``exam`` whose first ``wrong`` answers are wrong and the rest right."""
    items = exam.generate(seed)
    answers = []
    for n, item in enumerate(items):
        make = _wrong_answer if n < wrong else _key_answer
        answer = {name: make(spec) for name, spec in item.expected.items()}
        answers.append(ExamAnswer(item_id=item.id, answer=answer, correct=n >= wrong))
    correct = len(items) - wrong
    return ExamResult(
        id=ExamResult.make_id(),
        created_at=utcnow() - timedelta(days=days_ago),
        domain=exam.domain,
        pack_ref=exam.pack_ref,
        provider=provider,
        model=model,
        seed=seed,
        items_total=len(items),
        items_correct=correct,
        pass_threshold=exam.pass_threshold,
        passed=correct / len(items) >= exam.pass_threshold,
        items_required=exam.items_per_run,
        exam_version=exam_version(exam),
        endpoint=endpoint,
        answers=answers,
    )


def signed(
    maintainer: Ed25519PrivateKey,
    runs: list[ExamResult],
    *,
    provider: str = "anthropic",
    endpoint: str = ANTHROPIC,
    model: str = MODEL,
) -> str:
    return pub.make_file(
        maintainer,
        provider=provider,
        endpoint=endpoint,
        model=model,
        runs=runs,
        made_at=utcnow(),
        questionme_version="0.2.0",
    )


def settings_for(
    model: str = MODEL, *, base_url: str | None = None, published: bool = True
) -> Settings:
    providers = {ProviderKind.ANTHROPIC: ProviderConfig(base_url=base_url)} if base_url else {}
    return Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model=model),
        providers=providers,
        review=ReviewDefaults(published_exams=published),
    )


def info_of(exam: PackExam) -> dict[Domain, ExamInfo]:
    return {
        exam.domain: ExamInfo(
            pack_id=exam.pack.id,
            version=exam_version(exam),
            threshold=exam.pass_threshold,
            items_per_run=exam.items_per_run,
        )
    }


# -- servers ------------------------------------------------------------------------------


def test_servers_are_written_one_way() -> None:
    assert pub.endpoint_for("anthropic", None) == ANTHROPIC
    assert pub.endpoint_for("anthropic", "https://API.Anthropic.com/") == ANTHROPIC
    assert pub.endpoint_for("openai", None) == "https://api.openai.com/v1"
    assert pub.endpoint_for("openai_compatible", None) is None
    assert pub.endpoint_for("mock", None) is None
    assert (
        pub.endpoint_for("openai_compatible", "https://openrouter.ai/api/v1/")
        == "https://openrouter.ai/api/v1"
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:11434/v1",
        "http://127.0.0.1:1234/v1",
        "http://192.168.1.20:8000/v1",
        "http://10.0.0.5/v1",
        "http://[::1]:8080/v1",
        "http://gpu-box:8000/v1",
        "http://studio.local:1234/v1",
    ],
)
def test_local_servers_are_never_published(url: str) -> None:
    endpoint = pub.endpoint_for("openai_compatible", url)
    assert endpoint is not None
    assert pub.is_local_endpoint(endpoint)


def test_hosted_servers_can_be_published() -> None:
    for url in ("https://api.deepseek.com", "https://openrouter.ai/api/v1", ANTHROPIC):
        assert not pub.is_local_endpoint(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://100.101.1.2/v1",  # Tailscale / carrier-grade NAT
        "https://gpu.lan/v1",
        "https://box.home.arpa",
        "https://studio.tail1234.ts.net/v1",
        "https://llm.corp/v1",
        "http://[fd00::5]:8000",
    ],
)
def test_private_network_servers_are_local(url: str) -> None:
    assert pub.is_local_endpoint(url)


def test_default_ports_and_queries() -> None:
    assert (
        pub.endpoint_for("openai", "https://api.openai.com:443/v1") == "https://api.openai.com/v1"
    )
    assert pub.endpoint_for("openai_compatible", "http://h.example.com:80/v1") == (
        "http://h.example.com/v1"
    )
    assert pub.endpoint_for("openai_compatible", "https://x.example.com/v1?api-version=A") is None


def test_a_port_out_of_range_is_no_server() -> None:
    assert pub.endpoint_for("openai_compatible", "https://host:99999/v1") is None
    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="m"),
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="https://host:99999/v1")
        },
    )
    assert pub.published_for(settings, "openai_compatible") == []


# -- signing ------------------------------------------------------------------------------


def test_a_signed_file_reads_back(exam: PackExam, maintainer: Ed25519PrivateKey) -> None:
    run = answered_run(exam)
    loaded = pub.read_bundle(
        signed(maintainer, [run]), trusted={_sid(maintainer): _trusted(maintainer)}
    )
    assert loaded.trusted
    assert loaded.holder == "test maintainer"
    (back,) = loaded.bundle.runs
    assert back.id == run.id
    assert back.answers == run.answers
    # Pointers into the maintainer's own records are not shipped.
    assert back.cost_record_ids == []
    assert back.notes is None


def test_a_changed_score_breaks_the_signature(
    exam: PackExam, maintainer: Ed25519PrivateKey
) -> None:
    raw = json.loads(signed(maintainer, [answered_run(exam, wrong=4)]))
    run = raw["payload"]["runs"][0]
    run["items_correct"] = run["items_total"]
    run["passed"] = True
    for a in run["answers"]:
        a["correct"] = True
    with pytest.raises(pub.BundleError, match="signature does not check"):
        pub.read_bundle(json.dumps(raw), trusted={_sid(maintainer): _trusted(maintainer)})


def test_a_key_nobody_trusts_counts_for_nothing(
    exam: PackExam, maintainer: Ed25519PrivateKey
) -> None:
    text = signed(maintainer, [answered_run(exam)])
    with pytest.raises(pub.BundleError, match="does not trust"):
        pub.read_bundle(text, trusted={})
    # A maintainer can still check it before trusting the key; it is marked untrusted.
    loaded = pub.read_bundle(text, trusted={}, allow_untrusted=True)
    assert not loaded.trusted


def test_a_file_cannot_swap_in_its_own_key(exam: PackExam, maintainer: Ed25519PrivateKey) -> None:
    other = Ed25519PrivateKey.generate()
    raw = json.loads(signed(other, [answered_run(exam)]))
    raw["signer"] = _sid(maintainer)  # claims to be the trusted signer
    with pytest.raises(pub.BundleError, match="signer does not match"):
        pub.read_bundle(json.dumps(raw), trusted={_sid(maintainer): _trusted(maintainer)})
    raw["ed25519_public"] = _public(maintainer)  # carries the trusted maintainer, signed by another
    with pytest.raises(pub.BundleError, match="signature does not check"):
        pub.read_bundle(json.dumps(raw), trusted={_sid(maintainer): _trusted(maintainer)})


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"provider": "mock"}, "cannot be published"),
        ({"endpoint": "http://localhost:11434/v1", "provider": "openai_compatible"}, "local"),
        ({"model": "claude-sonnet-5-5"}, "is from model"),
    ],
)
def test_files_that_break_a_rule_are_refused(
    exam: PackExam, maintainer: Ed25519PrivateKey, change: dict[str, str], message: str
) -> None:
    run = answered_run(exam)
    if "provider" in change:
        run = run.model_copy(update={"provider": change["provider"]})
    with pytest.raises(pub.BundleError, match=message):
        signed(
            maintainer,
            [run],
            provider=change.get("provider", "anthropic"),
            endpoint=change.get("endpoint", ANTHROPIC),
            model=change.get("model", MODEL),
        )


def test_a_run_through_another_server_is_refused(
    exam: PackExam, maintainer: Ed25519PrivateKey
) -> None:
    local = answered_run(exam, endpoint="http://localhost:11434/v1")
    with pytest.raises(pub.BundleError, match="went to server"):
        signed(maintainer, [local])
    with pytest.raises(pub.BundleError, match="went to server"):
        signed(maintainer, [answered_run(exam, endpoint=None)])


def test_a_file_that_cannot_be_encoded_is_refused(
    exam: PackExam, maintainer: Ed25519PrivateKey
) -> None:
    raw = json.loads(signed(maintainer, [answered_run(exam)]))
    raw["payload"]["model"] = "\ud800"
    text = json.dumps(raw)  # a lone surrogate, written as an escape
    with pytest.raises(pub.BundleError):
        pub.read_bundle(text, trusted={_sid(maintainer): _trusted(maintainer)})
    with pytest.raises(pub.BundleError):
        pub.read_bundle(text, trusted={}, allow_untrusted=True)


def test_runs_without_answers_tryouts_and_held_out_runs_are_refused(
    exam: PackExam, maintainer: Ed25519PrivateKey
) -> None:
    full = answered_run(exam)
    no_answers = full.model_copy(update={"answers": []})
    tryout = full.model_copy(update={"items_required": full.items_total + 5, "passed": False})
    held = full.model_copy(update={"held_out": True})
    for run, message in (
        (no_answers, "no recorded answers"),
        (tryout, "not a full-length run"),
        (held, "held-out"),
    ):
        with pytest.raises(pub.BundleError, match=message):
            signed(maintainer, [run])


def test_answers_must_add_up_to_the_score(exam: PackExam) -> None:
    run = answered_run(exam, wrong=2)
    with pytest.raises(ValueError, match="answers must hold"):
        ExamResult.model_validate({**run.model_dump(), "answers": run.model_dump()["answers"][1:]})
    flipped = [a.model_copy(update={"correct": True}) for a in run.answers]
    with pytest.raises(ValueError, match="answers must hold"):
        ExamResult.model_validate({**run.model_dump(), "answers": flipped})


# -- re-grading ---------------------------------------------------------------------------


def test_every_answer_re_grades_from_the_seed(exam: PackExam) -> None:
    run = answered_run(exam, wrong=3)
    g = pub.regrade(run, exam)
    assert g.current
    assert g.ok
    assert (g.checked, g.correct) == (run.items_total, run.items_total - 3)


def test_a_wrong_answer_marked_right_is_caught(exam: PackExam) -> None:
    run = answered_run(exam, wrong=3)
    answers = list(run.answers)
    answers[0] = answers[0].model_copy(update={"correct": True})
    answers[-1] = answers[-1].model_copy(update={"correct": False})  # the score still adds up
    forged = ExamResult.model_validate({**run.model_dump(), "answers": answers})
    g = pub.regrade(forged, exam)
    assert not g.ok
    assert any("recorded as right but grades as wrong" in p for p in g.problems)
    assert any("recorded as wrong but grades as right" in p for p in g.problems)


def test_answers_for_other_items_are_caught(exam: PackExam) -> None:
    run = answered_run(exam, seed=11)
    other = answered_run(exam, seed=12)
    mixed = ExamResult.model_validate(
        {**run.model_dump(), "answers": other.model_dump()["answers"]}
    )
    assert any("the seed gives item" in p for p in pub.regrade(mixed, exam).problems)


def test_a_run_on_an_earlier_exam_is_not_re_graded(exam: PackExam) -> None:
    run = answered_run(exam).model_copy(update={"exam_version": "0" * 16})
    assert not pub.regrade(run, exam).current


def test_a_real_run_keeps_every_answer(exam: PackExam) -> None:
    import asyncio

    from questionme.models.mock import MockProvider

    done = asyncio.run(
        __import__("questionme.exams.runner", fromlist=["run_exam"]).run_exam(
            exam, MockProvider(), "mock-1", seed=5
        )
    )
    result = done.result
    assert len(result.answers) == result.items_total
    assert [a.item_id for a in result.answers] == [i.id for i in done.items]
    assert sum(a.correct for a in result.answers) == result.items_correct
    for item, a in zip(done.items, result.answers, strict=True):
        if a.answer is not None:  # only the graded keys are kept
            assert set(a.answer) <= set(item.expected)
        else:
            assert a.text is not None
    assert pub.regrade(result, exam).ok


# -- what counts --------------------------------------------------------------------------


def _ship(folder: Path, text: str, name: str = "anthropic--claude-opus-5-5.json") -> None:
    (folder / name).write_text(text, encoding="utf-8")
    pub.reset_cache()


def test_a_published_pass_switches_the_topic_on(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    _ship(shipped, signed(maintainer, [answered_run(exam, wrong=1)]))
    exams = info_of(exam)
    with Store.open() as store:
        assert on_for(store, "anthropic", MODEL, exams) == set()  # no settings: own runs only
        assert on_for(store, "anthropic", MODEL, exams, settings_for()) == {exam.domain}
        assert on_for_all(store, [("anthropic", MODEL)], exams, settings_for()) == {exam.domain}
        # Switched off in settings: only your own runs count.
        assert on_for(store, "anthropic", MODEL, exams, settings_for(published=False)) == set()
        # Another model, another server, another provider: nothing counts.
        assert on_for(store, "anthropic", "claude-sonnet-5-5", exams, settings_for()) == set()
        gateway = settings_for(base_url="https://llm-gateway.example.com")
        assert on_for(store, "anthropic", MODEL, exams, gateway) == set()
        assert on_for(store, "openai", MODEL, exams, settings_for()) == set()


def test_a_changed_exam_stops_its_published_runs_counting(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    changed = {
        exam.domain: ExamInfo(
            pack_id=exam.pack.id, version="f" * 16, threshold=0.8, items_per_run=exam.items_per_run
        )
    }
    with Store.open() as store:
        assert on_for(store, "anthropic", MODEL, changed, settings_for()) == set()


def test_published_and_own_runs_pool(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    items = exam.items_per_run
    _ship(shipped, signed(maintainer, [answered_run(exam, wrong=1)]))
    exams = info_of(exam)
    with Store.open() as store:
        # A poor run of your own on the same model pulls the pooled score under the mark.
        store.exam_results.add(answered_run(exam, wrong=items // 2, seed=99))
        s = standing(
            pub.exam_rows(store, "anthropic", settings_for()),
            exam.domain,
            MODEL,
            exam=exams[exam.domain],
        )
        assert s.runs == 2
        assert s.published == 1
        assert not s.passed
        assert "1 of them published with QuestionMe" in s.line()


def test_published_runs_on_an_earlier_exam_are_not_yours_to_retake(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    changed = ExamInfo(
        pack_id=exam.pack.id, version="f" * 16, threshold=0.8, items_per_run=exam.items_per_run
    )
    with Store.open() as store:
        rows = pub.exam_rows(store, "anthropic", settings_for())
    s = standing(rows, exam.domain, MODEL, exam=changed)
    assert s.older == 0
    assert "earlier" not in s.line()


def test_a_run_both_stored_and_published_counts_once(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    run = answered_run(exam)
    _ship(shipped, signed(maintainer, [run]))
    with Store.open() as store:
        store.exam_results.add(run)  # the maintainer's own store
        rows = pub.exam_rows(store, "anthropic", settings_for())
    assert [r.id for r in rows] == [run.id]


def test_reviews_count_published_runs(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    settings = settings_for()
    with Store.open() as store:
        gate = ExamPolicy(
            store,
            "anthropic",
            MODEL,
            packs=[exam.pack],
            published=pub.published_for_review(settings),
        )
        assert gate.passed(exam.domain)
        assert gate.standing(exam.domain).published == 1
        assert not ExamPolicy(store, "anthropic", MODEL, packs=[exam.pack]).passed(exam.domain)


def test_the_review_engine_gets_the_published_runs(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    from questionme.review.engine import settings_engine_config

    run = answered_run(exam)
    _ship(shipped, signed(maintainer, [run]))
    with Store.open() as store:
        config = settings_engine_config(store, settings_for(), connectors=[])
        assert [r.id for r in config.published_exams] == [run.id]
        off = settings_engine_config(store, settings_for(published=False), connectors=[])
        assert list(off.published_exams) == []


def test_a_tampered_shipped_file_counts_for_nothing(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    raw = json.loads(signed(maintainer, [answered_run(exam, wrong=exam.items_per_run)]))
    run = raw["payload"]["runs"][0]
    run.update(items_correct=run["items_total"], passed=True)
    for a in run["answers"]:
        a["correct"] = True
    _ship(shipped, json.dumps(raw))
    found = pub.load_published()
    assert found.bundles == []
    assert "signature" in found.refused[0][1]
    with Store.open() as store:
        assert on_for(store, "anthropic", MODEL, info_of(exam), settings_for()) == set()


# -- the commands -------------------------------------------------------------------------


def _cli(*args: str) -> Any:
    return cli_runner.invoke(build_app(plugins=False), list(args))


def _plain(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


@pytest.fixture
def keychain(monkeypatch: pytest.MonkeyPatch) -> MemoryKeyring:
    ring = MemoryKeyring()
    monkeypatch.setenv("QUESTIONME_NO_KEYRING", "0")
    monkeypatch.setattr("keyring.get_keyring", lambda: ring)
    return ring


def test_publish_signs_every_full_answered_run_and_verify_accepts_it(
    exam: PackExam, shipped: Path, keychain: MemoryKeyring, tmp_path: Path
) -> None:
    save_settings(settings_for())
    with Store.open() as store:
        failed = answered_run(exam, wrong=exam.items_per_run // 2, seed=3)
        passed = answered_run(exam, seed=4)
        old = answered_run(exam, seed=5).model_copy(update={"answers": []})
        local = answered_run(exam, seed=6, endpoint="http://localhost:11434/v1")
        store.exam_results.add(failed)
        store.exam_results.add(passed)
        store.exam_results.add(ExamResult.model_validate(old.model_dump()))
        store.exam_results.add(local)
    out = tmp_path / "out"
    out.mkdir()
    result = _cli(
        "exams", "publish", "--out", str(out), "--provider", "anthropic", "--model", MODEL
    )
    text = _plain(result.output)
    assert result.exit_code == 0, text
    assert "Made a signing key" in text
    assert "1 taken before QuestionMe kept each answer" in text
    assert "1 through another server" in text
    (path,) = out.glob("*.json")
    assert path.name == "anthropic--claude-opus-5-5.json"
    # Both answered runs go in, the failed one too.
    loaded = pub.read_bundle(path.read_text(), allow_untrusted=True)
    assert {r.id for r in loaded.bundle.runs} == {failed.id, passed.id}
    # Until its key is trusted, the file counts for nothing.
    assert "counts for nothing" in _plain(_cli("exams", "verify", str(path)).output)
    checked = _cli("exams", "verify", "--any-signer", str(path))
    assert checked.exit_code == 0, _plain(checked.output)
    assert f"{2 * exam.items_per_run} answers re-graded" in _plain(checked.output)
    # A second publish reuses the key in the keychain.
    again = _cli("exams", "publish", "--out", str(out))
    assert again.exit_code == 0
    assert "Made a signing key" not in _plain(again.output)


def test_publish_keeps_the_runs_that_already_ship(
    exam: PackExam,
    maintainer: Ed25519PrivateKey,
    shipped: Path,
    keychain: MemoryKeyring,
    tmp_path: Path,
) -> None:
    """After an exam changes only that exam is taken again: the runs that ship for the model
    go into the new file even when this computer's store no longer has them."""
    save_settings(settings_for())
    shipping = answered_run(exam, seed=8)
    _ship(shipped, signed(maintainer, [shipping]))
    with Store.open() as store:
        fresh = answered_run(exam, seed=9)
        store.exam_results.add(fresh)
    out = tmp_path / "out"
    out.mkdir()
    result = _cli(
        "exams", "publish", "--out", str(out), "--provider", "anthropic", "--model", MODEL
    )
    assert result.exit_code == 0, _plain(result.output)
    assert "keeping 1 run(s) from the results that ship" in _plain(result.output)
    (path,) = out.glob("*.json")
    loaded = pub.read_bundle(path.read_text(), allow_untrusted=True)
    assert {r.id for r in loaded.bundle.runs} == {shipping.id, fresh.id}
    # A run both stored and shipped goes in once, and is not called "kept".
    with Store.open() as store:
        store.exam_results.add(shipping)
    again = _cli("exams", "publish", "--out", str(out), "--provider", "anthropic", "--model", MODEL)
    assert "keeping" not in _plain(again.output)
    loaded = pub.read_bundle(path.read_text(), allow_untrusted=True)
    assert sorted(r.id for r in loaded.bundle.runs) == sorted([shipping.id, fresh.id])


def test_verify_names_only_the_exams_to_take_again(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "questionme.interfaces.cli.commands.exams._builtin_exams", lambda: {exam.domain: exam}
    )
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    assert "No run on the current version" not in _plain(_cli("exams", "verify").output)
    stale = answered_run(exam).model_copy(update={"exam_version": "0" * 16})
    _ship(shipped, signed(maintainer, [ExamResult.model_validate(stale.model_dump())]))
    text = _plain(_cli("exams", "verify").output)
    assert "No run on the current version of 1 exam(s)" in text
    assert f"`questionme exams run {exam.pack.id}`" in text
    assert f"--provider anthropic --model {MODEL}" in text


def test_publish_refuses_the_mock_and_local_servers(shipped: Path, keychain: MemoryKeyring) -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock-1")))
    result = _cli("exams", "publish")
    assert result.exit_code == 1
    assert "never published" in _plain(result.output)
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="qwen3"),
            providers={
                ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="http://localhost:11434/v1")
            },
        )
    )
    result = _cli("exams", "publish")
    assert result.exit_code == 1
    assert "local server" in _plain(result.output)
    assert keychain.data == {}  # no key made for nothing


def test_verify_lists_answers_that_do_not_re_grade(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    run = answered_run(exam, wrong=2)
    answers = list(run.answers)
    answers[0] = answers[0].model_copy(update={"correct": True})
    answers[-1] = answers[-1].model_copy(update={"correct": False})
    forged = ExamResult.model_validate({**run.model_dump(), "answers": answers})
    _ship(shipped, signed(maintainer, [forged]))
    result = _cli("exams", "verify")
    assert result.exit_code == 1
    assert "does not match" in _plain(result.output)


def test_verify_refuses_a_topic_with_no_built_in_exam(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    monkeypatch.setattr("questionme.interfaces.cli.commands.exams._builtin_exams", lambda: {})
    result = _cli("exams", "verify")
    assert result.exit_code == 1
    assert "no built-in exam" in _plain(result.output)


def test_verify_with_nothing_shipped(shipped: Path) -> None:
    result = _cli("exams", "verify")
    assert result.exit_code == 0
    assert "No published exam files" in _plain(result.output)


def test_status_marks_published_runs(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    save_settings(settings_for())
    text = _plain(_cli("exams").output)
    assert "published with QuestionMe" in text
    assert "settings set published-exams off" in text
    save_settings(settings_for(published=False))
    text = _plain(_cli("exams").output)
    assert "are not counted" in text


def test_the_setting_switches_published_runs(shipped: Path) -> None:
    save_settings(settings_for())
    assert _cli("settings", "set", "published-exams", "off").exit_code == 0
    from questionme.config.settings import load_settings

    assert load_settings().review.published_exams is False
    assert _cli("settings", "reset", "published-exams").exit_code == 0
    assert load_settings().review.published_exams is True


# -- every place that asks which topics are on -------------------------------------------

#: Modules allowed to read stored exam runs directly: the gate's own reader, the review
#: gate (which merges published runs itself), copies made for replays and planted-suite
#: runs, and commands that deal only in your own runs on purpose (publishing and the PR
#: check's export).
DIRECT_READERS = {
    "exams/published.py",
    "review/loop.py",
    "replay/run.py",
    "replay/saved.py",
    "planted/run.py",
    "interfaces/cli/commands/exams.py",
    "interfaces/cli/commands/pr_check.py",
}


def test_every_gate_reads_runs_through_exam_rows() -> None:
    src = Path(pub.__file__).parents[1]
    readers = {
        str(path.relative_to(src))
        for path in src.rglob("*.py")
        if "exam_results.find(" in path.read_text(encoding="utf-8")
    }
    assert readers <= DIRECT_READERS, readers - DIRECT_READERS


def test_every_shipped_file_counts_and_re_grades(the_shipped_files: Path) -> None:
    """The files that ship: each signed by a trusted maintainer, and every answer in each run on a
    current exam grading again to what it recorded."""
    from questionme.interfaces.cli.commands.exams import _builtin_exams

    assert pub.RUNS_DIR.is_dir()
    assert (pub.RUNS_DIR / "README.md").is_file()
    pub.reset_cache()
    found = pub.load_published()
    assert found.refused == []
    assert len(found.bundles) == len(list(pub.RUNS_DIR.glob("*.json")))
    built_in = _builtin_exams()
    for loaded in found.bundles:
        assert loaded.trusted
        for run in loaded.bundle.runs:
            exam = built_in.get(run.domain)
            if exam is None:
                continue
            g = pub.regrade(run, exam)
            assert g.ok, (loaded.name, run.id, g.problems)


def test_shipped_results_still_count_for_every_built_in_exam(the_shipped_files: Path) -> None:
    """Exams are a one-time cost that only the maintainer pays: the results that ship must
    cover every built-in exam as it is now. A change to what an exam is made of (its spec,
    generators, the calculations they call, the exam framework, the exam prompt) or a new
    exam makes them stop counting for that topic, and people on those models would have to
    take it. Such a change fails here unless it is listed, on purpose, in
    ``CHANGED_SINCE_PUBLISHED``."""
    from questionme.exams.standing import current_exams
    from questionme.packs.configured import exam_packs
    from questionme.packs.loader import load_packs

    pub.reset_cache()
    found = pub.load_published()
    current = current_exams([p for p in exam_packs(load_packs()) if isinstance(p.exam(), PackExam)])
    stale = pub.out_of_date(found, current)
    unlisted = [
        f"{name}: {pack_id}"
        for name, pack_id in stale
        if pack_id not in pub.CHANGED_SINCE_PUBLISHED
    ]
    assert not unlisted, (
        "These exams changed (or are new) since the shipped results were made, so those "
        "results stop counting for them and new users on those models would have to take "
        "them: " + ", ".join(unlisted) + ". If the change was not meant to touch the exam "
        "(a refactor or reformat of a calculation an exam calls, for example), undo that part. "
        "If it was meant, add each pack id with the reason to CHANGED_SINCE_PUBLISHED in "
        "src/questionme/exams/published.py and tell the maintainer, who re-runs only those "
        "exams (docs/exams.md, 'Keeping the shipped results current')."
    )
    known = {info.pack_id for info in current.values()}
    still_stale = {pack_id for _, pack_id in stale}
    for pack_id in pub.CHANGED_SINCE_PUBLISHED:
        assert pack_id in known, f"CHANGED_SINCE_PUBLISHED names {pack_id}: no such exam"
        assert pack_id in still_stale, (
            f"every shipped file covers {pack_id} again: remove it from CHANGED_SINCE_PUBLISHED"
        )


def test_out_of_date_names_changed_and_new_exams(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    from dataclasses import replace

    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    found = pub.load_published()
    now = info_of(exam)
    assert pub.out_of_date(found, now) == []
    # The exam changed: its fingerprint moved, so the shipped run no longer counts.
    changed = {d: replace(i, version="0" * 16) for d, i in now.items()}
    assert pub.out_of_date(found, changed) == [(found.bundles[0].name, exam.pack.id)]
    # A new exam no file has a run of.
    other = next(d for d in Domain if d not in now)
    added = {**now, other: replace(next(iter(now.values())), pack_id="new-pack")}
    assert pub.out_of_date(found, added) == [(found.bundles[0].name, "new-pack")]


# -- the review's other users ------------------------------------------------------------


def test_learning_changes_count_published_runs_and_passes_do_not_expire(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    from questionme.schedule.learning import exam_gate

    proposal = type("P", (), {"domains": [exam.domain]})()

    def gate(settings: Settings) -> tuple[list[str], list[Domain]]:
        with Store.open() as store:
            return exam_gate(
                store,
                proposal,  # type: ignore[arg-type]
                models=[("anthropic", MODEL)],
                exams=info_of(exam),
                settings=settings,
            )

    _ship(shipped, signed(maintainer, [answered_run(exam, days_ago=3)]))
    ids, missing = gate(settings_for())
    assert missing == []
    assert len(ids) == 1
    assert gate(settings_for(published=False))[1] == [exam.domain]
    # Exams are a one-time cost: a pass on the current exam counts however old it is, as it
    # does for reviews, so applying a proposal never asks for the exam again.
    _ship(shipped, signed(maintainer, [answered_run(exam, days_ago=400)]))
    assert gate(settings_for())[1] == []
    # A failing run still does not count.
    _ship(shipped, signed(maintainer, [answered_run(exam, wrong=exam.items_per_run)]))
    assert gate(settings_for())[1] == [exam.domain]


def test_the_doctor_does_not_say_you_took_published_exams(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    from questionme.onboarding.doctor import Context, run_checks

    _ship(shipped, signed(maintainer, [answered_run(exam, wrong=exam.items_per_run)]))
    save_settings(settings_for())
    lines = [c.line() for c in run_checks(Context())]
    assert not any("took" in line and "exam" in line for line in lines)


def test_setup_names_the_models_results_ship_for(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path
) -> None:
    from questionme.onboarding import steps

    assert steps.shipped_note(settings_for()) is None
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    assert steps.shipped_models(settings_for()) == [("anthropic", MODEL)]
    other = steps.shipped_note(settings_for("claude-haiku-5-5"))
    assert other is not None
    assert f"ships exam results for anthropic {MODEL}" in other
    # Your model has shipped results; what is still to take failed there or changed since.
    mine = steps.shipped_note(settings_for())
    assert mine is not None
    assert "ships exam results for your model" in mine
    # Another server, or the setting off: none of them count, so none are named.
    assert steps.shipped_models(settings_for(base_url="https://gateway.example.com")) == []
    assert steps.shipped_note(settings_for(published=False)) is None


def test_setup_says_published_runs_spare_the_exams(
    exam: PackExam, maintainer: Ed25519PrivateKey, shipped: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from questionme.onboarding import steps

    monkeypatch.setattr("questionme.packs.configured.exam_packs", lambda packs: [exam.pack])
    settings = settings_for()
    assert steps.exams_to_take(settings) == {exam.pack.id: exam.items_per_run}
    assert not steps.published_spare(settings)
    _ship(shipped, signed(maintainer, [answered_run(exam)]))
    assert steps.exams_to_take(settings) == {}
    assert steps.published_spare(settings)
    # Your own pass makes the published one beside the point.
    with Store.open() as store:
        store.exam_results.add(answered_run(exam, seed=21))
    assert not steps.published_spare(settings)


def test_a_damaged_signing_key_is_explained(keychain: MemoryKeyring, shipped: Path) -> None:
    from questionme.config.secrets import KEYRING_SERVICE, SecretStore

    keychain.data[(KEYRING_SERVICE, pub.SIGNING_ACCOUNT)] = "not base64 at all!"
    with pytest.raises(pub.SigningKeyError, match="damaged"):
        pub.signing_key(SecretStore(), create=True)


def test_publish_names_a_missing_server(shipped: Path, keychain: MemoryKeyring) -> None:
    save_settings(settings_for())
    result = _cli("exams", "publish", "--provider", "openai_compatible", "--model", "m")
    assert result.exit_code == 1
    assert "no server address" in _plain(result.output)


def test_the_pr_check_export_leaves_out_answers_and_server(exam: PackExam, tmp_path: Path) -> None:
    run = answered_run(exam)
    with Store.open() as store:
        store.exam_results.add(run)
    out = tmp_path / "exam-results.json"
    result = _cli(
        "pr-check", "export-exams", "--provider", "anthropic", "--model", MODEL, "--out", str(out)
    )
    assert result.exit_code == 0, _plain(result.output)
    (row,) = json.loads(out.read_text())
    assert "answers" not in row
    assert "endpoint" not in row
