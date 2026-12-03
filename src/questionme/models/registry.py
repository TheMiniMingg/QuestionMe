"""Build providers and the model client from settings and the secret store."""

from __future__ import annotations

from typing import Any

from questionme.config.secrets import SecretStore
from questionme.config.settings import PROVIDER_SECRET, ProviderKind, Settings
from questionme.models.base import ModelError, ModelProvider
from questionme.models.client import ModelClient, price_table_from
from questionme.models.pricing import PriceTable
from questionme.store import Store


def build_provider(
    kind: ProviderKind,
    settings: Settings,
    secrets: SecretStore,
    *,
    prices: PriceTable | None = None,
    http_client: Any | None = None,
) -> ModelProvider:
    """One provider, configured from settings, with its key read from the secret store."""
    cfg = settings.provider_config(kind)
    prices = prices or price_table_from(settings)
    secret_name = PROVIDER_SECRET[kind]
    found = secrets.get(secret_name) if secret_name is not None else None
    key = found.value if found is not None else None
    common: dict[str, Any] = {
        "max_retries": cfg.max_retries,
        "timeout_s": cfg.timeout_s,
        "prices": prices,
        "http_client": http_client,
    }
    if kind is ProviderKind.ANTHROPIC:
        from questionme.models.anthropic_provider import AnthropicProvider

        return AnthropicProvider(key, base_url=cfg.base_url, **common)
    if kind is ProviderKind.OPENAI:
        from questionme.models.openai_provider import OpenAIProvider

        return OpenAIProvider(key, base_url=cfg.base_url, **common)
    if kind is ProviderKind.OPENAI_COMPATIBLE:
        from questionme.models.openai_provider import OpenAICompatibleProvider

        return OpenAICompatibleProvider(key, base_url=cfg.base_url, **common)
    if kind is ProviderKind.MOCK:
        from questionme.models.mock import MockProvider

        return MockProvider()
    raise ModelError(f"unknown provider {kind!r}")  # pragma: no cover


def configured_kinds(settings: Settings) -> set[ProviderKind]:
    choices = [settings.default_model, *settings.step_models.values()]
    return {c.provider for c in choices if c is not None}


def build_client(
    store: Store,
    settings: Settings,
    secrets: SecretStore | None = None,
    *,
    providers: dict[ProviderKind, ModelProvider] | None = None,
) -> ModelClient:
    """A :class:`ModelClient` with every provider the settings use."""
    secrets = secrets or SecretStore()
    prices = price_table_from(settings)
    built: dict[ProviderKind, ModelProvider] = dict(providers or {})
    for kind in configured_kinds(settings):
        if kind not in built:
            built[kind] = build_provider(kind, settings, secrets, prices=prices)
    return ModelClient(store, settings, built, prices=prices)
