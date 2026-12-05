"""``questionme bundle``: a redacted reproduction to attach to a bug report.

A bundle says what QuestionMe was doing without saying what it was looking at. It is built
from an allowlist: versions, platform, table counts, the shape of the settings, model names,
token counts, costs, and the structure of one review (statuses, kinds, severities, counts,
timestamps, ids). Every other string or number, including all text a model or a source
produced, is replaced by a marker that keeps only its length.

Before anything is written the whole bundle is scanned for key-shaped text, for the exact
values of every secret currently set, and for the user's contact details and home folder.
If any of them shows up, no bundle is written.
"""

from __future__ import annotations

import json
import os
import platform
import re
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from questionme import __version__
from questionme.config.paths import data_dir, ensure_outside_git
from questionme.config.secrets import SecretStore, contains_known_secret
from questionme.config.settings import Settings
from questionme.i18n import N_
from questionme.models.costs import spend_by_model
from questionme.models.pricing import is_local_url
from questionme.schemas import utcnow
from questionme.store import LATEST_VERSION, Store
from questionme.store.sqlite import SPECS

BUNDLE_FORMAT = "questionme-bundle"

#: Keys whose scalar values are structural and safe to keep.
SAFE_KEYS = frozenset(
    {
        "id",
        "version",
        "kind",
        "status",
        "severity",
        "stake_severity",
        "outcome",
        "depth",
        "stop_reason",
        "provider",
        "model",
        "purpose",
        "domain",
        "domains",
        "gate_state",
        "material_change",
        "number",
        "iteration",
        "iterations",
        "created_at",
        "updated_at",
        "started_at",
        "finished_at",
        "target_id",
        "review_id",
        "hypothesis_id",
        "question_id",
        "snapshot_id",
        "parent_id",
        "follow_up_of",
        "revision_of",
        "tool_calls",
        "seconds",
        "cost_usd",
        "max_tool_calls",
        "max_seconds",
        "max_cost_usd",
        "max_questions",
        "input_tokens",
        "output_tokens",
        "cached_input_tokens",
        "cache_write_input_tokens",
        "cost_is_estimate",
        "latency_ms",
        "untrusted",
        "responder_kind",
        "questioned",
        "checked_clear",
        "nothing_to_check",
        "not_inspected",
        "not_examined",
        "left_out",
        "skip_domains",
        "question_ids",
        "finding_ids",
        "hypotheses_added",
        "hypotheses_changed",
    }
)

_ID = re.compile(r"^[a-z]{3}_[0-9a-f]{16,64}$")


class BundleLeakError(RuntimeError):
    """The bundle would have contained something private; nothing was written."""


@dataclass
class BundleResult:
    path: Path
    summary: dict[str, Any]


def redact(value: Any, key: str | None = None) -> Any:
    """Keep structure and safe scalars; replace everything else with a length marker."""
    if isinstance(value, dict):
        return {k: redact(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, key) for v in value]
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str) and _ID.match(value):
        return value
    if key in SAFE_KEYS and isinstance(value, str | int | float):
        return value
    if isinstance(value, str):
        return f"[redacted {len(value)} chars]"
    return "[redacted number]"


def _settings_shape(settings: Settings) -> dict[str, Any]:
    def choice(c: Any) -> Any:
        return None if c is None else {"provider": c.provider.value, "model": c.model}

    providers = {}
    for kind, cfg in settings.providers.items():
        if cfg.base_url is None:
            where = "default endpoint"
        elif is_local_url(cfg.base_url):
            where = "local server"
        else:
            where = "custom remote endpoint"
        providers[kind.value] = {
            "endpoint": where,
            "max_retries": cfg.max_retries,
            "timeout_s": cfg.timeout_s,
        }
    policies: dict[str, int] = {}
    for policy in settings.source_policies.values():
        policies[policy.value] = policies.get(policy.value, 0) + 1
    return {
        "default_model": choice(settings.default_model),
        "step_models": {k: choice(v) for k, v in settings.step_models.items()},
        "providers": providers,
        "spend": json.loads(settings.spend.model_dump_json()),
        "price_overrides": len(settings.prices),
        "sec_edgar_contact": "set" if settings.sec_edgar else "not set",
        "backup": {
            "folder": "set" if settings.backup.folder else "not set",
            "every_hours": settings.backup.every_hours,
            "keep": settings.backup.keep,
        },
        "source_policies": policies,
    }


def _review_part(store: Store, review_id: str) -> dict[str, Any]:
    review = store.reviews.get(review_id)
    if review is None:
        raise ValueError(f"no review {review_id}")

    def dump(records: list[Any]) -> list[Any]:
        return [redact(json.loads(r.model_dump_json())) for r in records]

    return {
        "review": redact(json.loads(review.model_dump_json())),
        "iterations": dump(store.review_iterations.find(review_id=review_id)),
        "hypotheses": dump(store.hypotheses.find(review_id=review_id)),
        "findings": dump(store.findings.find(review_id=review_id)),
        "questions": dump(store.questions.find(review_id=review_id)),
        "cost_records": dump(store.cost_records.find(review_id=review_id)),
    }


def build_bundle(
    settings: Settings,
    *,
    review_id: str | None = None,
    base: Path | None = None,
    secrets: SecretStore | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    secrets = secrets or SecretStore()
    base = base if base is not None else data_dir()
    content: dict[str, Any] = {
        "format": BUNDLE_FORMAT,
        "created_at": (now or utcnow()).isoformat(),
        "questionme_version": __version__,
        "python": platform.python_version(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "schema_version": LATEST_VERSION,
        "settings": _settings_shape(settings),
        "secrets": {
            name.value: (found.source.value if found else "not set")
            for name, found in secrets.status().items()
        },
        "keychain": secrets.keychain_name(),
    }
    with Store.open(base) as store:
        content["table_counts"] = {
            spec.table: store.repository(spec.model).count() for spec in SPECS
        }
        content["spend_by_model"] = [
            {
                "provider": line.provider,
                "model": line.model,
                "calls": line.calls,
                "input_tokens": line.input_tokens,
                "output_tokens": line.output_tokens,
                "cost_usd": str(line.cost_usd),
                "estimated_calls": line.estimated_calls,
            }
            for line in spend_by_model(store)
        ]
        recent = store.cost_records.find(order_by="created_at", descending=True, limit=20)
        content["recent_calls"] = [redact(json.loads(r.model_dump_json())) for r in recent]
        if review_id is not None:
            content["review"] = _review_part(store, review_id)
    return content


def check_for_leaks(text: str, settings: Settings, secrets: SecretStore) -> list[str]:
    """Reasons the text must not be shared (empty when it is clean)."""
    problems: list[str] = []
    if contains_known_secret(text, secrets.known_values()):
        problems.append("a key or token")
    if settings.sec_edgar is not None:
        if settings.sec_edgar.email and settings.sec_edgar.email in text:
            problems.append("your contact email")
        if len(settings.sec_edgar.name) >= 4 and settings.sec_edgar.name in text:
            problems.append("your contact name")
    home = str(Path.home())
    if len(home) > 1 and home in text:
        problems.append("your home folder path")
    if settings.backup.folder is not None and str(settings.backup.folder) in text:
        problems.append("your backup folder path")
    return problems


def write_bundle(
    settings: Settings,
    *,
    out: Path | None = None,
    review_id: str | None = None,
    base: Path | None = None,
    secrets: SecretStore | None = None,
    now: datetime | None = None,
) -> BundleResult:
    secrets = secrets or SecretStore()
    base = base if base is not None else data_dir()
    now = now or utcnow()
    content = build_bundle(settings, review_id=review_id, base=base, secrets=secrets, now=now)
    text = json.dumps(content, indent=2, sort_keys=True, default=_default)
    problems = check_for_leaks(text, settings, secrets)
    if problems:
        raise BundleLeakError(
            "Not written: the bundle would have contained " + ", ".join(problems) + "."
        )
    dest = out or base / "bundles" / f"questionme-bundle-{now.strftime('%Y%m%dT%H%M%SZ')}.zip"
    dest = ensure_outside_git(dest, N_("bundle file"))
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".qm-bundle-", suffix=".tmp", dir=dest.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("bundle.json", text + "\n")
            zf.writestr("README.txt", _README)
        os.chmod(tmp, 0o600)
        os.replace(tmp, dest)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return BundleResult(dest, content)


def _default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value).__name__)


_README = """QuestionMe bug-report bundle

bundle.json holds versions, platform, table counts, the shape of your settings, model names,
token counts and costs, and (if you asked for one) the structure of one review. All text
QuestionMe or a model wrote, and every value from your sources, is replaced by
"[redacted N chars]". No keys, tokens, contact details or file paths are included; the
bundle was checked for them before it was written.

Read bundle.json before you share it.
"""
