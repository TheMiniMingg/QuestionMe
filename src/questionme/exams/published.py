"""Exam runs published with QuestionMe, so most people never take the exams themselves.

A topic is inspected only once every model a review uses has passed its exam
(:mod:`questionme.exams.standing`). The exams are the same for everyone with the same
QuestionMe, so one full run per popular model is enough: maintainers take them on their own
key, sign the results with ``questionme exams publish`` and ship them here, in
``published_runs/``. A run shipped this way counts exactly like a run of your own, and only
when all of these hold:

* **Signed by a trusted key.** Each file is signed with an Ed25519 key whose public half is in
  :data:`TRUSTED_SIGNERS`. A file whose signature does not check, or whose signer is not
  listed, counts for nothing (``questionme exams verify`` says why).
* **The same exam.** Each run carries the fingerprint of the exam it was taken on
  (``exam_version``), and your QuestionMe computes the current one from its own code. When a
  pack's exam changes, its published runs stop counting for that topic only, as your own
  runs do.
* **The same model, through the same server.** The provider, the exact model version (or a
  dated snapshot of the name in your settings, the rule your own runs follow) and the server
  address (``base_url``, or the provider's own) must all match. Runs on a local server are
  never published: quantisation and settings vary from one computer to the next.
* **Every run, the failed ones too, with every answer.** A file holds every full run of that
  model on the current exams that kept its answers, failed ones included, so which runs go
  in never depends on how they scored. Each run carries the model's answer to every item:
  the items come back from the run's seed, so ``questionme exams verify`` re-grades each
  answer against its computed key and refuses a file whose grades do not match. (Runs from
  QuestionMe 0.2.0 and earlier kept no answers and are never published.)

Published runs are pooled with yours (every full run counts). ``questionme settings set
published-exams off`` counts only your own runs; ``questionme exams run <pack>`` always takes
an exam on your own key. Each run keeps its seed, so ``questionme exams run <pack> --seed
<seed>`` asks exactly the questions a published run was graded on.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import ipaddress
import json
import logging
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Self
from urllib.parse import urlsplit

from pydantic import AwareDatetime, Field, ValidationError, model_validator

from questionme.i18n import tr
from questionme.schemas import ExamResult
from questionme.schemas.common import QMModel

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from questionme.config.secrets import SecretStore
    from questionme.config.settings import Settings
    from questionme.exams.standing import ExamInfo
    from questionme.schemas import Domain
    from questionme.store import Store

log = logging.getLogger(__name__)

#: The folder of published runs that ships inside the package.
RUNS_DIR = Path(__file__).with_name("published_runs")

#: Version of the file layout below. A file with another number is refused.
FILE_FORMAT = 1

#: What the signature covers, before the payload: a signature made for anything else never
#: checks as one of these.
SIGNED_PREFIX = b"questionme published exam runs v1\n"

#: The keychain item holding a maintainer's signing key (``questionme exams publish``).
SIGNING_ACCOUNT = "exam_signing_seed"

#: Providers whose runs can be published (never the offline mock).
PUBLISHABLE = ("anthropic", "openai", "openai_compatible")


@dataclass(frozen=True)
class TrustedSigner:
    """A key whose published runs QuestionMe counts."""

    public: str
    """The raw 32-byte Ed25519 public key, base64."""
    holder: str
    """Who holds the private half."""


#: Signer id (:func:`signer_id` of the public key) to the key. Adding a signer is a code
#: change, reviewed like any other: a file cannot make itself trusted.
TRUSTED_SIGNERS: dict[str, TrustedSigner] = {
    "157a90c5e385ed1c": TrustedSigner(
        public="/554AgUcK4BDJA9BY/pUsEM5edKzgfPBaazUOxa6ncs=", holder="MiniMe"
    ),
}


#: Built-in exams changed on purpose since the shipped results were made: pack id to why.
#: The shipped results stop counting for these topics until the maintainer re-runs just those
#: exams on each shipped model and publishes again, so until then people on those models are
#: asked to take them. A test fails when an exam changes (or a new one appears) and is not
#: listed here, so no change makes the shipped results stale by accident; and when a listed
#: exam is covered by every shipped file again, so the list stays short.
CHANGED_SINCE_PUBLISHED: dict[str, str] = {}


class PublishedRun(ExamResult):
    """An exam run shipped with QuestionMe (see the module notes). It counts like a run of
    your own; only how it is shown differs."""


class SigningKeyError(ValueError):
    """The signing key in the keychain is damaged."""


class BundleError(ValueError):
    """A published file that cannot count: unreadable, unsigned, signed by an unknown key,
    or holding runs that break the rules above. The message says which."""


# --------------------------------------------------------------------------------------
# Servers
# --------------------------------------------------------------------------------------


def _default_endpoints() -> dict[str, str]:
    from questionme.models.anthropic_provider import DEFAULT_BASE_URL as ANTHROPIC
    from questionme.models.openai_provider import DEFAULT_BASE_URL as OPENAI

    return {"anthropic": ANTHROPIC, "openai": OPENAI}


def endpoint_for(provider: str, base_url: str | None) -> str | None:
    """The server a provider's calls go to, written one way (``https://host[:port]/path``,
    lower-case host, no trailing slash): ``base_url``, else the provider's own address.
    ``None`` for the mock and for an ``openai_compatible`` server with no address."""
    url = base_url or _default_endpoints().get(provider)
    if provider not in PUBLISHABLE or not url:
        return None
    try:
        parts = urlsplit(url.strip())
        number = parts.port  # raises on a port out of range
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"} or not parts.hostname:
        return None
    if parts.query or parts.fragment or parts.username or parts.password:
        return None  # a server named with a query (an API version, say) is never matched
    host = parts.hostname.lower()
    if ":" in host:  # an IPv6 address keeps its brackets
        host = f"[{host}]"
    default = {"https": 443, "http": 80}[scheme]
    port = f":{number}" if number is not None and number != default else ""
    return f"{scheme}://{host}{port}{parts.path.rstrip('/')}"


#: Name endings used on home, office and private networks rather than the public internet.
PRIVATE_SUFFIXES = (
    ".local",
    ".localhost",
    ".internal",
    ".lan",
    ".home",
    ".home.arpa",
    ".intranet",
    ".corp",
    ".private",
    ".ts.net",
    ".test",
    ".invalid",
    ".example",
)


def is_local_endpoint(endpoint: str) -> bool:
    """True for a server on this computer or a private network (Ollama, LM Studio, a lab
    box, a Tailscale address): what answers there depends on that machine, so its runs are
    never published. Any IP address that is not a public one counts as private."""
    try:
        host = (urlsplit(endpoint).hostname or "").lower().rstrip(".")
    except ValueError:
        return True
    if not host or host == "localhost" or host.endswith(PRIVATE_SUFFIXES):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "." not in host  # a bare machine name
    return not ip.is_global


def settings_endpoint(settings: Settings, provider: str) -> str | None:
    """Where ``settings`` send ``provider``'s calls (see :func:`endpoint_for`)."""
    from questionme.config.settings import ProviderKind

    try:
        kind = ProviderKind(provider)
    except ValueError:
        return None
    return endpoint_for(provider, settings.provider_config(kind).base_url)


# --------------------------------------------------------------------------------------
# The file
# --------------------------------------------------------------------------------------


class PublishedBundle(QMModel):
    """What a published file's signature covers: one model's runs on the current exams."""

    format: Literal[1] = 1
    provider: str = Field(min_length=1, max_length=100)
    endpoint: str = Field(min_length=8, max_length=500)
    """The server the runs went to (:func:`endpoint_for`)."""
    model: str = Field(min_length=1, max_length=200)
    """The model name in the maintainer's settings; each run names its exact version."""
    questionme_version: str = Field(min_length=1, max_length=50)
    made_at: AwareDatetime
    runs: list[ExamResult] = Field(min_length=1, max_length=5000)

    @model_validator(mode="after")
    def _rules(self) -> Self:
        from questionme.review.loop import is_version_of

        if self.provider not in PUBLISHABLE:
            raise ValueError(f"runs from provider {self.provider!r} cannot be published")
        if endpoint_for(self.provider, self.endpoint) != self.endpoint:
            raise ValueError(f"endpoint {self.endpoint!r} is not written the standard way")
        if is_local_endpoint(self.endpoint):
            raise ValueError(f"endpoint {self.endpoint!r} is a local server")
        seen: set[str] = set()
        for run in self.runs:
            why = None
            if run.id in seen:
                why = "appears twice"
            elif run.provider != self.provider:
                why = f"is from provider {run.provider!r}"
            elif not is_version_of(run.model, self.model):
                why = f"is from model {run.model!r}, not {self.model!r}"
            elif run.held_out:
                why = "used private held-out items"
            elif run.items_required is None or not run.full_length:
                why = "is not a full-length run"
            elif run.exam_version is None:
                why = "has no exam version"
            elif not run.answers:
                why = "has no recorded answers, so it cannot be re-graded"
            elif run.endpoint != self.endpoint:
                why = f"went to server {run.endpoint!r}, not {self.endpoint!r}"
            if why:
                raise ValueError(f"run {run.id} {why}")
            seen.add(run.id)
        return self


def canonical(payload: Mapping[str, Any]) -> bytes:
    """The bytes a signature covers: :data:`SIGNED_PREFIX`, then ``payload`` as JSON with
    sorted keys and no spaces."""
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return SIGNED_PREFIX + text.encode("utf-8")


def signer_id(public_raw: bytes) -> str:
    """A key's short name: the first 16 hex digits of the SHA-256 of its raw public bytes."""
    return hashlib.sha256(public_raw).hexdigest()[:16]


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: object, size: int, what: str) -> bytes:
    if not isinstance(text, str):
        raise BundleError(tr("the file's {what} is missing", what=what))
    try:
        raw = base64.b64decode(text.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError, ValueError):
        raw = b""
    if len(raw) != size:
        raise BundleError(tr("the file's {what} is not valid", what=what))
    return raw


@dataclass(frozen=True)
class LoadedBundle:
    """A published file whose signature checked."""

    name: str
    signer: str
    holder: str | None
    """Who holds the key, when it is trusted; ``None`` for a key that is not."""
    bundle: PublishedBundle

    @property
    def trusted(self) -> bool:
        return self.holder is not None


def read_bundle(
    text: str,
    *,
    name: str = "",
    trusted: Mapping[str, TrustedSigner] | None = None,
    allow_untrusted: bool = False,
) -> LoadedBundle:
    """Check a published file and return it.

    The signature must check against a key in ``trusted`` (default :data:`TRUSTED_SIGNERS`).
    With ``allow_untrusted`` a file signed by a key that is not listed is checked against the
    key it carries instead, so a maintainer can look at a submitted file before trusting its
    key; it never counts (``holder`` is ``None``). Raises :class:`BundleError`."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    keys = TRUSTED_SIGNERS if trusted is None else trusted
    try:
        raw = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise BundleError(tr("the file is not JSON")) from exc
    if not isinstance(raw, dict) or raw.get("questionme_published_exams") != FILE_FORMAT:
        raise BundleError(tr("the file is not a QuestionMe published exam file of this version"))
    payload = raw.get("payload")
    if not isinstance(payload, dict):
        raise BundleError(tr("the file has no runs"))
    signer = raw.get("signer")
    if not isinstance(signer, str):
        raise BundleError(tr("the file does not say who signed it"))
    carried = _unb64(raw.get("ed25519_public"), 32, tr("public signing key"))
    if signer_id(carried) != signer:
        raise BundleError(tr("the file's signer does not match the key it carries"))
    known = keys.get(signer)
    if known is not None:
        public = _unb64(known.public, 32, tr("trusted signing key"))
        if public != carried:
            raise BundleError(tr("the file's signer does not match the key it carries"))
    elif not allow_untrusted:
        raise BundleError(
            tr(
                "signed by key {signer}, which QuestionMe does not trust (`questionme exams "
                "verify --any-signer` checks it anyway)",
                signer=signer,
            )
        )
    else:
        public = carried
    signature = _unb64(raw.get("signature"), 64, tr("signature"))
    try:
        Ed25519PublicKey.from_public_bytes(public).verify(signature, canonical(payload))
    except (InvalidSignature, UnicodeEncodeError, ValueError) as exc:
        raise BundleError(
            tr("the signature does not check: the file was changed after it was signed")
        ) from exc
    try:
        bundle = PublishedBundle.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first.get("loc", ()))
        detail = f"{where}: {first.get('msg')}" if where else str(first.get("msg"))
        raise BundleError(tr("the runs are not valid: {detail}", detail=detail)) from exc
    return LoadedBundle(
        name=name,
        signer=signer,
        holder=known.holder if known is not None else None,
        bundle=bundle,
    )


@dataclass
class PublishedSet:
    """The published files that ship with this QuestionMe."""

    bundles: list[LoadedBundle] = field(default_factory=list)
    refused: list[tuple[str, str]] = field(default_factory=list)
    """``(file name, why)`` for each file that counts for nothing."""

    def runs_for(self, provider: str, endpoint: str | None) -> list[PublishedRun]:
        """Every run published for ``provider`` through ``endpoint`` (each once)."""
        if endpoint is None:
            return []
        out: dict[str, PublishedRun] = {}
        for loaded in self.bundles:
            b = loaded.bundle
            if not loaded.trusted or b.provider != provider or b.endpoint != endpoint:
                continue
            for run in b.runs:
                if run.id not in out:
                    out[run.id] = PublishedRun.model_validate(run.model_dump())
        return sorted(out.values(), key=lambda r: r.created_at)


def out_of_date(found: PublishedSet, current: Mapping[Domain, Any]) -> list[tuple[str, str]]:
    """``(file name, pack id)`` for each exam in ``current`` (domain to
    :class:`~questionme.exams.standing.ExamInfo`) that a trusted file has no run of on the
    exam's current version: for that topic the file counts for nothing, so people on its
    model would be asked to take the exam. Re-running just those exams and publishing again
    brings the file up to date."""
    out: list[tuple[str, str]] = []
    for loaded in found.bundles:
        if not loaded.trusted:
            continue
        have = {(r.domain, r.exam_version) for r in loaded.bundle.runs}
        for d, info in sorted(current.items(), key=lambda kv: kv[1].pack_id):
            if (d, info.version) not in have:
                out.append((loaded.name, info.pack_id))
    return out


@cache
def _load(folder: str) -> PublishedSet:
    found = PublishedSet()
    base = Path(folder)
    if not base.is_dir():
        return found
    for path in sorted(base.glob("*.json")):
        try:
            text = path.read_text(encoding="utf-8")
            found.bundles.append(read_bundle(text, name=path.name))
        except (OSError, UnicodeDecodeError) as exc:
            found.refused.append((path.name, tr("cannot be read: {error}", error=exc)))
        except BundleError as exc:
            found.refused.append((path.name, str(exc)))
    for name, why in found.refused:
        log.warning("published exam file %s counts for nothing: %s", name, why)
    return found


def load_published(folder: Path | None = None) -> PublishedSet:
    """The published files in ``folder`` (default: the ones shipped, :data:`RUNS_DIR`)."""
    return _load(str(folder or RUNS_DIR))


def reset_cache() -> None:
    """Forget the files read so far (tests, and after a maintainer adds one)."""
    _load.cache_clear()


# --------------------------------------------------------------------------------------
# What counts for a user
# --------------------------------------------------------------------------------------


def published_for(settings: Settings | None, provider: str) -> list[PublishedRun]:
    """The published runs that count for ``provider`` under ``settings``: none when there
    are no settings, when ``review.published_exams`` is off, or for a server that is not
    the one the runs were taken through."""
    if settings is None or not settings.review.published_exams:
        return []
    return load_published().runs_for(provider, settings_endpoint(settings, provider))


def published_for_review(settings: Settings) -> list[PublishedRun]:
    """The published runs that count for every provider a review with ``settings`` uses."""
    providers = dict.fromkeys(c.provider.value for c in settings.review_models())
    return [run for p in providers for run in published_for(settings, p)]


def merged(own: Iterable[ExamResult], published: Iterable[ExamResult]) -> list[ExamResult]:
    """``own`` runs and the ``published`` ones not among them (a maintainer's own store holds
    the runs they published), oldest first."""
    rows = list(own)
    ids = {r.id for r in rows}
    rows += [r for r in published if r.id not in ids]
    return sorted(rows, key=lambda r: r.created_at)


def exam_rows(
    store: Store,
    provider: str,
    settings: Settings | None,
    *,
    domain: Domain | None = None,
) -> list[ExamResult]:
    """Every exam run that counts toward ``provider``'s standing, oldest first: the ones in
    ``store`` and the published ones that count under ``settings`` (:func:`published_for`).
    Every place that asks which topics are on reads runs through here."""
    filters: dict[str, Any] = {"provider": provider}
    if domain is not None:
        filters["domain"] = domain
    own = store.exam_results.find(order_by="created_at", **filters)
    published = [
        r for r in published_for(settings, provider) if domain is None or r.domain == domain
    ]
    return merged(own, published)


def published_count(rows: Iterable[ExamResult]) -> int:
    return sum(isinstance(r, PublishedRun) for r in rows)


# --------------------------------------------------------------------------------------
# Publishing (maintainers)
# --------------------------------------------------------------------------------------


def signing_key(secrets: SecretStore, *, create: bool) -> tuple[Ed25519PrivateKey | None, bool]:
    """The signing key kept in the keychain, and whether it was made just now. With
    ``create`` a missing one is made and stored; otherwise ``(None, False)``."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from questionme.privacy import register_secret

    seed = secrets.get_raw(SIGNING_ACCOUNT)
    if seed:
        register_secret(seed)
        try:
            raw = base64.b64decode(seed.encode("ascii"), validate=True)
            return Ed25519PrivateKey.from_private_bytes(raw), False
        except (binascii.Error, UnicodeEncodeError, ValueError) as exc:
            raise SigningKeyError(
                tr(
                    "The signing key in your keychain (item {name} under questionme) is "
                    "damaged. Delete that item to make a new key; files signed with the old "
                    "one stay valid only while its public half stays in TRUSTED_SIGNERS.",
                    name=SIGNING_ACCOUNT,
                )
            ) from exc
    if not create:
        return None, False
    private = Ed25519PrivateKey.generate()
    seed = _b64(_private_raw(private))
    register_secret(seed)
    secrets.set_raw(SIGNING_ACCOUNT, seed)
    return private, True


def _private_raw(private: Ed25519PrivateKey) -> bytes:
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        NoEncryption,
        PrivateFormat,
    )

    return private.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())


def public_raw(private: Ed25519PrivateKey) -> bytes:
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    return private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


@dataclass
class Selection:
    """Which of a model's own runs can be published, and why the rest cannot."""

    runs: list[ExamResult]
    older: int = 0
    """Runs on an earlier version of the exam."""
    tryouts: int = 0
    held_out: int = 0
    not_builtin: int = 0
    """Runs on an exam QuestionMe does not ship (a pack of the user's own)."""
    no_answers: int = 0
    """Full runs recorded before QuestionMe kept each answer."""
    other_server: int = 0
    """Runs whose calls went to another server, or that do not say which."""


def select_runs(
    rows: Iterable[ExamResult], model: str, exams: Mapping[Domain, ExamInfo], endpoint: str
) -> Selection:
    """Every full run of ``model`` (or a dated snapshot of it) through ``endpoint`` on a
    current built-in exam (``exams``), the failed ones too: leaving a failed run out would
    make the pooled score look better than it is."""
    from questionme.review.loop import is_version_of

    out = Selection(runs=[])
    for r in rows:
        if isinstance(r, PublishedRun) or not is_version_of(r.model, model):
            continue
        info = exams.get(r.domain)
        if r.held_out:
            out.held_out += 1
        elif info is None or info.version is None:
            out.not_builtin += 1
        elif r.exam_version != info.version:
            out.older += 1
        elif r.items_required is None or not r.full_length:
            out.tryouts += 1
        elif not r.answers:
            out.no_answers += 1
        elif r.endpoint != endpoint:
            out.other_server += 1
        else:
            out.runs.append(r)
    return out


# --------------------------------------------------------------------------------------
# Re-grading
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Regrade:
    """A run's answers graded again against items rebuilt from its seed."""

    run_id: str
    current: bool
    """The run is on the exam this QuestionMe has; ``False``: on an earlier version, so its
    items cannot be rebuilt here and nothing was checked."""
    checked: int = 0
    correct: int = 0
    problems: tuple[str, ...] = ()
    """Each answer whose item or grade does not match, and any count that is off."""

    @property
    def ok(self) -> bool:
        return not self.problems


def regrade(run: ExamResult, exam: Any) -> Regrade:
    """Rebuild ``run``'s items from its seed with ``exam`` (the topic's current
    :class:`~questionme.exams.framework.PackExam`), grade each recorded answer again with the
    same code, and compare with what the run recorded."""
    from questionme.exams.framework import grade_answer
    from questionme.exams.standing import exam_version

    if run.exam_version is None or exam_version(exam) != run.exam_version:
        return Regrade(run_id=run.id, current=False)
    if not run.answers:
        return Regrade(run_id=run.id, current=True, problems=(tr("no answers were recorded"),))
    items = exam.generate(run.seed, run.items_total)
    problems: list[str] = []
    correct = 0
    for n, (item, recorded) in enumerate(zip(items, run.answers, strict=False), start=1):
        if item.id != recorded.item_id:
            problems.append(
                tr(
                    "answer {n} is for item {recorded}, but the seed gives item {item}",
                    n=n,
                    recorded=recorded.item_id,
                    item=item.id,
                )
            )
            continue
        grade = grade_answer(item, recorded.answer)
        correct += grade.correct
        if grade.correct != recorded.correct:
            problems.append(
                tr(
                    "answer {n} ({item}) was recorded as {recorded} but grades as {now}",
                    n=n,
                    item=item.id,
                    recorded=tr("right") if recorded.correct else tr("wrong"),
                    now=tr("right") if grade.correct else tr("wrong"),
                )
            )
    if len(items) != len(run.answers):
        problems.append(
            tr(
                "{answers} answers recorded for {items} items",
                answers=len(run.answers),
                items=len(items),
            )
        )
    if correct != run.items_correct:
        problems.append(
            tr(
                "the run says {recorded} right, the answers grade {now} right",
                recorded=run.items_correct,
                now=correct,
            )
        )
    return Regrade(
        run_id=run.id,
        current=True,
        checked=len(items),
        correct=correct,
        problems=tuple(problems),
    )


def make_file(
    private: Ed25519PrivateKey,
    *,
    provider: str,
    endpoint: str,
    model: str,
    runs: Sequence[ExamResult],
    made_at: datetime,
    questionme_version: str,
) -> str:
    """A signed published file for ``runs`` (each loses its cost record ids and notes, which
    point at the maintainer's own records). Raises :class:`BundleError` when the runs break
    a rule."""
    clean = [r.model_copy(update={"cost_record_ids": [], "notes": None}) for r in runs]
    try:
        bundle = PublishedBundle(
            provider=provider,
            endpoint=endpoint,
            model=model,
            questionme_version=questionme_version,
            made_at=made_at,
            runs=clean,
        )
    except ValidationError as exc:
        raise BundleError(str(exc.errors()[0].get("msg"))) from exc
    payload = bundle.model_dump(mode="json")
    public = public_raw(private)
    signed = {
        "questionme_published_exams": FILE_FORMAT,
        "signer": signer_id(public),
        "ed25519_public": _b64(public),
        "signature": _b64(private.sign(canonical(payload))),
        "payload": payload,
    }
    return json.dumps(signed, indent=1, ensure_ascii=False) + "\n"


def file_name(provider: str, model: str) -> str:
    """``<provider>--<model>.json``, with anything but letters, digits, dots and dashes as
    ``-``."""
    safe = "".join(c if c.isalnum() or c in ".-" else "-" for c in model)
    return f"{provider}--{safe}.json"


__all__ = [
    "CHANGED_SINCE_PUBLISHED",
    "FILE_FORMAT",
    "PUBLISHABLE",
    "RUNS_DIR",
    "SIGNING_ACCOUNT",
    "TRUSTED_SIGNERS",
    "BundleError",
    "LoadedBundle",
    "PublishedBundle",
    "PublishedRun",
    "PublishedSet",
    "Regrade",
    "Selection",
    "SigningKeyError",
    "TrustedSigner",
    "canonical",
    "endpoint_for",
    "exam_rows",
    "file_name",
    "is_local_endpoint",
    "load_published",
    "make_file",
    "merged",
    "out_of_date",
    "public_raw",
    "published_count",
    "published_for",
    "published_for_review",
    "read_bundle",
    "regrade",
    "reset_cache",
    "select_runs",
    "settings_endpoint",
    "signer_id",
    "signing_key",
]
