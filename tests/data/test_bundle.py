from __future__ import annotations

import json
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

from questionme.config.secrets import SecretName, SecretStore
from questionme.config.settings import (
    BackupSettings,
    ModelChoice,
    ProviderConfig,
    ProviderKind,
    SecEdgarContact,
    Settings,
    SourcePolicy,
)
from questionme.data.bundle import BundleLeakError, redact, write_bundle
from questionme.schemas import CostRecord
from questionme.store import Store

from factories import hypothesis, question, review, target
from fakes import FAKE_ANTHROPIC_KEY, MemoryKeyring

PRIVATE = "MY-PRIVATE-THESIS about NVDA calls at 142.50"


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="llama"),
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="https://gw.example.net/v1")
        },
        sec_edgar=SecEdgarContact(name="Pat Example", email="pat@example.com"),
        backup=BackupSettings(folder=tmp_path / "my-backups"),
        source_policies={"mcp:mingstreet": SourcePolicy.LOCAL_ONLY},
    )


def test_bundle_keeps_structure_and_drops_private_text(
    tmp_path: Path, isolated_data_dir: Path
) -> None:
    with Store.open() as store:
        t = store.targets.add(target().model_copy(update={"name": PRIVATE}))
        r = store.reviews.add(review(t))
        h = store.hypotheses.add(
            hypothesis(t).model_copy(update={"statement": PRIVATE, "review_id": r.id})
        )
        q = store.questions.add(
            question(t, hypothesis_id=h.id).model_copy(update={"review_id": r.id})
        )
        store.cost_records.add(
            CostRecord(
                id=CostRecord.make_id(),
                provider="anthropic",
                model="claude-opus-5-5",
                purpose="generate",
                review_id=r.id,
                input_tokens=100,
                output_tokens=20,
                cost_usd=Decimal("0.0008"),
            )
        )
    ring = MemoryKeyring()
    ring.set_password("questionme", SecretName.ANTHROPIC_API_KEY.value, FAKE_ANTHROPIC_KEY)
    secrets = SecretStore(environ={}, keyring_backend=ring)
    result = write_bundle(_settings(tmp_path), review_id=r.id, secrets=secrets)

    assert result.path.parent == isolated_data_dir / "bundles"
    with zipfile.ZipFile(result.path) as zf:
        text = zf.read("bundle.json").decode()
    data = json.loads(text)
    for private in (
        PRIVATE,
        "142.50",
        "NVDA",
        FAKE_ANTHROPIC_KEY,
        "pat@example.com",
        "Pat Example",
        "gw.example.net",
        "mcp:mingstreet",
        "my-backups",
    ):
        assert private not in text, private
    assert data["secrets"]["anthropic_api_key"] == "keychain"
    assert (
        data["settings"]["providers"]["openai_compatible"]["endpoint"] == "custom remote endpoint"
    )
    assert data["review"]["review"]["id"] == r.id
    assert data["review"]["hypotheses"][0]["status"] == h.status.value
    assert data["review"]["questions"][0]["id"] == q.id
    assert data["review"]["cost_records"][0]["model"] == "claude-opus-5-5"
    assert data["table_counts"]["questions"] == 1


def test_bundle_is_not_written_when_a_secret_would_leak(
    tmp_path: Path, isolated_data_dir: Path
) -> None:
    with Store.open() as store:
        store.cost_records.add(
            CostRecord(
                id=CostRecord.make_id(),
                provider="mock",
                model=FAKE_ANTHROPIC_KEY,  # a key pasted where a model name goes
                purpose="x",
                input_tokens=1,
                output_tokens=1,
                cost_usd=Decimal(0),
            )
        )
    with pytest.raises(BundleLeakError, match="key"):
        write_bundle(Settings(), secrets=SecretStore(environ={}, use_keyring=False))
    assert not (isolated_data_dir / "bundles").exists() or not any(
        (isolated_data_dir / "bundles").iterdir()
    )


def test_redact_rules() -> None:
    assert redact({"status": "open", "text": "secret words"}) == {
        "status": "open",
        "text": "[redacted 12 chars]",
    }
    assert redact({"price": 142.5, "input_tokens": 7}) == {
        "price": "[redacted number]",
        "input_tokens": 7,
    }
    assert redact({"links": ["qst_" + "a" * 32, "free text"]}) == {
        "links": ["qst_" + "a" * 32, "[redacted 9 chars]"]
    }
