"""Free data sources: FRED/ALFRED, SEC EDGAR (W5), and the US Treasury, BLS, BEA, the CFTC's
Commitments of Traders, FINRA and the Federal Register (W14).

All are read-only, rate-limited, allowlisted to their official hosts, and return
:class:`~questionme.connectors.base.FetchedItem` values cited as untrusted ``free_data``.
See ``docs/calc.md`` and ``docs/free-data.md``.
"""

from __future__ import annotations

import contextlib
from typing import Any

from questionme.config.secrets import SecretStore
from questionme.config.settings import Settings
from questionme.connectors.base import AccessDeniedError, Connector
from questionme.connectors.free_data.bea import BeaConnector
from questionme.connectors.free_data.bls import BlsConnector
from questionme.connectors.free_data.cftc import CftcConnector
from questionme.connectors.free_data.edgar import EdgarConnector
from questionme.connectors.free_data.fedreg import FederalRegisterConnector
from questionme.connectors.free_data.finra import FinraConnector
from questionme.connectors.free_data.fred import FredConnector
from questionme.connectors.free_data.treasury import TreasuryConnector

__all__ = [
    "FREE_DATA_SOURCES",
    "BeaConnector",
    "BlsConnector",
    "CftcConnector",
    "EdgarConnector",
    "FederalRegisterConnector",
    "FinraConnector",
    "FredConnector",
    "TreasuryConnector",
    "free_data_connectors",
]

#: Every free-data source by connector name, with what it needs before it can run.
FREE_DATA_SOURCES: dict[str, str] = {
    "fred": "FRED API key (free)",
    "edgar": "SEC contact name and email",
    "treasury": "nothing",
    "bls": "nothing (a free key raises the daily limit)",
    "bea": "BEA UserID (free)",
    "cftc": "nothing",
    "finra": "FINRA API public credential (free)",
    "fedreg": "nothing",
}


def free_data_connectors(
    settings: Settings, *, secrets: SecretStore | None = None, **kw: Any
) -> list[Connector]:
    """The free-data connectors this user has set up and not switched off.

    Sources that need a key or contact (FRED, EDGAR, BEA, FINRA) join only once it is set;
    the keyless ones (Treasury, BLS, CFTC, Federal Register) join unless
    ``settings.free_data.disabled`` names them. Each one only contacts its own hosts, listed
    in the transparency log.
    """
    off = set(settings.free_data.disabled)
    store = secrets if secrets is not None else SecretStore()
    out: list[Connector] = []
    if "fred" not in off:
        fred = FredConnector(secrets=store, **kw)
        if fred.configured:
            out.append(fred)
    if "edgar" not in off:
        with contextlib.suppress(AccessDeniedError):
            out.append(EdgarConnector.from_settings(settings, **kw))
    if "treasury" not in off:
        out.append(TreasuryConnector(**kw))
    if "bls" not in off:
        out.append(BlsConnector(secrets=store, **kw))
    if "bea" not in off:
        bea = BeaConnector(secrets=store, **kw)
        if bea.configured:
            out.append(bea)
    if "cftc" not in off:
        out.append(CftcConnector(**kw))
    if "finra" not in off:
        finra = FinraConnector(secrets=store, **kw)
        if finra.configured:
            out.append(finra)
    if "fedreg" not in off:
        out.append(FederalRegisterConnector(**kw))
    return out
