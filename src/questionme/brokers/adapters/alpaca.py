"""Alpaca account activities over the read-only REST API.

``GET /v2/account/activities`` with ``activity_types=FILL,OPEXP,OPASN,OPEXC``, oldest first,
100 a page, paged with ``page_token`` (the last activity's id). Only that path is reachable
through :class:`~questionme.brokers.readonly.ReadOnlyHttp`; Alpaca keys can place orders,
so this client is what keeps the session read-only. Paper accounts read
``paper-api.alpaca.markets``.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

import httpx

from questionme.brokers.importers.alpaca import AlpacaJson, add_activities
from questionme.brokers.importers.base import FillBuilder, ImportOptions, ImportResult
from questionme.brokers.readonly import ReadOnlyHttp

LIVE_URL = "https://api.alpaca.markets"
PAPER_URL = "https://paper-api.alpaca.markets"
ACTIVITIES_PATH = "/v2/account/activities"
ACTIVITY_TYPES = "FILL,OPEXP,OPASN,OPEXC"
PAGE_SIZE = 100
MAX_PAGES = 200


class AdapterError(RuntimeError):
    """A broker source could not be read (the message never carries a key)."""


class AlpacaAdapter:
    kind = "alpaca_api"
    importer = AlpacaJson()

    def __init__(
        self,
        *,
        key_id: str,
        secret_key: str,
        paper: bool,
        options: ImportOptions,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._headers = {"APCA-API-KEY-ID": key_id, "APCA-API-SECRET-KEY": secret_key}
        self._base = PAPER_URL if paper else LIVE_URL
        self._options = options
        self._transport = transport

    def _pages(self, since: datetime, until: datetime) -> list[Any]:
        items: list[Any] = []
        token: str | None = None
        with ReadOnlyHttp(
            self._base, (ACTIVITIES_PATH,), headers=self._headers, transport=self._transport
        ) as http:
            for _ in range(MAX_PAGES):
                params = {
                    "activity_types": ACTIVITY_TYPES,
                    "after": since.isoformat(),
                    "until": until.isoformat(),
                    "direction": "asc",
                    "page_size": PAGE_SIZE,
                }
                if token:
                    params["page_token"] = token
                try:
                    resp = http.get(ACTIVITIES_PATH, params=params)
                except httpx.HTTPError as exc:
                    raise AdapterError(
                        f"Alpaca could not be reached ({type(exc).__name__})"
                    ) from None
                if resp.status_code in (401, 403):
                    raise AdapterError("Alpaca refused the key (check the key id and secret)")
                if resp.status_code != 200:
                    raise AdapterError(f"Alpaca answered HTTP {resp.status_code}")
                try:
                    page = resp.json()
                except ValueError:
                    raise AdapterError("Alpaca's answer was not JSON") from None
                if not isinstance(page, list):
                    raise AdapterError("Alpaca's answer was not a list of activities")
                items.extend(page)
                if len(page) < PAGE_SIZE:
                    return items
                last = page[-1]
                token = str(last.get("id")) if isinstance(last, dict) and last.get("id") else None
                if not token:
                    return items
        raise AdapterError(f"more than {MAX_PAGES * PAGE_SIZE} activities; use a shorter range")

    async def fetch(self, since: datetime, until: datetime) -> ImportResult:
        items = await asyncio.to_thread(self._pages, since, until)
        out = FillBuilder(self.importer, name=None, data=None, options=self._options, kind="api")
        out.source = out.source.model_copy(update={"name": "alpaca_api"})
        add_activities(out, items, self._options)
        return out.done()
