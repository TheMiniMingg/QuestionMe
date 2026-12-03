"""Model errors that extend :class:`questionme.models.base.ModelError`."""

from __future__ import annotations

from typing import TYPE_CHECKING

from questionme.models.base import ModelError

if TYPE_CHECKING:
    from questionme.schemas import CostRecord


class ModelTransportError(ModelError):
    """The request may have reached the provider before it failed (a timeout or a dropped
    connection), so the provider may have billed it. The client records an estimated cost
    for these, so they still count against spend caps."""

    def __init__(self, message: str) -> None:
        super().__init__(message, retryable=True)
        self.cost: CostRecord | None = None
        """The estimated cost record the client wrote for this call, once it has."""
