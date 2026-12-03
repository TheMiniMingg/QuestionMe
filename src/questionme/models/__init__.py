"""Model layer (W2): one interface over Anthropic, OpenAI, OpenAI-compatible and mock models.

The contract is in ``models/base.py``. Call models through :class:`ModelClient` (built with
:func:`build_client`): it applies spend caps and source policies and writes one cost record
per call. Provider SDKs are imported only when a provider is built.
"""

from questionme.models.client import (
    ModelCall,
    ModelClient,
    SourcePolicyError,
    SpendCapError,
    worst_case_cost,
)
from questionme.models.mock import MockProvider, MockReply
from questionme.models.pricing import PriceTable
from questionme.models.registry import build_client, build_provider

__all__ = [
    "MockProvider",
    "MockReply",
    "ModelCall",
    "ModelClient",
    "PriceTable",
    "SourcePolicyError",
    "SpendCapError",
    "build_client",
    "build_provider",
    "worst_case_cost",
]
