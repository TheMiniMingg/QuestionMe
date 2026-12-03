"""Free data sources (W5): FRED/ALFRED economic series and SEC EDGAR filings and facts.

Both are read-only, rate-limited, allowlisted to their official hosts, and return
:class:`~questionme.connectors.base.FetchedItem` values cited as untrusted ``free_data``.
"""

from __future__ import annotations

import contextlib
from typing import Any

from questionme.config.secrets import SecretStore
from questionme.config.settings import Settings
from questionme.connectors.base import AccessDeniedError
from questionme.connectors.free_data.edgar import EdgarConnector
from questionme.connectors.free_data.fred import FredConnector

__all__ = ["EdgarConnector", "FredConnector", "free_data_connectors"]


def free_data_connectors(
    settings: Settings, *, secrets: SecretStore | None = None, **kw: Any
) -> list[FredConnector | EdgarConnector]:
    """The free-data connectors this user has set up (FRED needs a key, EDGAR a contact)."""
    out: list[FredConnector | EdgarConnector] = []
    fred = FredConnector(secrets=secrets, **kw)
    if fred.configured:
        out.append(fred)
    with contextlib.suppress(AccessDeniedError):
        out.append(EdgarConnector.from_settings(settings, **kw))
    return out
