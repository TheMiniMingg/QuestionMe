"""Interactive Brokers Flex Web Service: run a saved Flex Query and read its statement.

Two read-only GETs, as IBKR documents them (version 3):

1. ``SendRequest?t=TOKEN&q=QUERY_ID&v=3`` answers with a reference code and the URL to
   collect the statement from;
2. ``GetStatement?t=TOKEN&q=REFERENCE&v=3`` answers with the statement, or with error 1019
   ("statement generation in progress"), in which case it is asked again after a pause.

The Flex token can only run reports; it cannot trade. Requests carry a User-Agent (IBKR
refuses requests without one), go only to ``*.interactivebrokers.com`` over https, and the
token never appears in an error message. The statement is read by the Flex XML importer, so
the query needs the Trades section at Execution level.
"""

from __future__ import annotations

import asyncio
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from datetime import datetime

import httpx

from questionme.brokers.adapters.alpaca import AdapterError
from questionme.brokers.importers.base import ImportOptions, ImportResult
from questionme.brokers.importers.ibkr import IbkrFlexXml, refuse_dtd

SEND_URL = "https://ndcdyn.interactivebrokers.com/AccountManagement/FlexWebService/SendRequest"
_PATHS = (r"/AccountManagement/FlexWebService/(SendRequest|GetStatement)",)
IN_PROGRESS = {"1019", "1018"}
"""1019: generation in progress; 1018: too many requests, try again shortly."""
MAX_TRIES = 10


class IbkrFlexAdapter:
    kind = "ibkr_flex"
    importer = IbkrFlexXml()

    def __init__(
        self,
        *,
        token: str,
        query_id: str,
        options: ImportOptions,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._token = token
        self._query = query_id
        self._options = options
        self._transport = transport
        self._sleep = sleep

    def _get(self, url: str, ref: str) -> str:
        from questionme.brokers.readonly import ReadOnlyHttp

        parsed = httpx.URL(url)
        if parsed.scheme != "https" or not (
            parsed.host == "interactivebrokers.com"
            or parsed.host.endswith(".interactivebrokers.com")
        ):
            raise AdapterError(
                "IBKR pointed to a host outside interactivebrokers.com; not followed"
            )
        base = f"https://{parsed.host}"
        with ReadOnlyHttp(
            base, _PATHS, transport=self._transport, timeout=60, secrets=(self._token,)
        ) as http:
            try:
                resp = http.get(parsed.path, params={"t": self._token, "q": ref, "v": "3"})
            except httpx.HTTPError as exc:
                raise AdapterError(
                    f"IBKR's Flex Web Service could not be reached ({type(exc).__name__})"
                ) from None
        if resp.status_code != 200:
            raise AdapterError(f"IBKR's Flex Web Service answered HTTP {resp.status_code}")
        return resp.text

    def _hide(self, message: str | None) -> str:
        """IBKR's error text, without the token (an error can quote the request)."""
        text = " ".join((message or "").split())
        if self._token:
            text = text.replace(self._token, "***")
        return text[:200]

    @staticmethod
    def _status(text: str) -> ET.Element | None:
        if "<FlexStatementResponse" not in text[:2000]:
            return None
        refuse_dtd(text)
        try:
            return ET.fromstring(text)  # noqa: S314 - no DTD (checked above)
        except ET.ParseError:
            raise AdapterError("IBKR's answer was not well-formed XML") from None

    def _statement(self) -> bytes:
        first = self._status(self._get(SEND_URL, self._query))
        if first is None:
            raise AdapterError("IBKR's SendRequest answer was not a Flex response")
        if (first.findtext("Status") or "").strip() != "Success":
            code = (first.findtext("ErrorCode") or "").strip()
            message = self._hide(first.findtext("ErrorMessage"))
            raise AdapterError(f"IBKR refused the Flex request ({code}: {message})")
        ref = (first.findtext("ReferenceCode") or "").strip()
        url = (first.findtext("Url") or "").strip()
        if not ref.isdigit() or not url:
            raise AdapterError("IBKR's SendRequest answer had no reference code")
        delay = 2.0
        for _ in range(MAX_TRIES):
            text = self._get(url, ref)
            status = self._status(text)
            if status is None:
                return text.encode("utf-8")
            code = (status.findtext("ErrorCode") or "").strip()
            if code not in IN_PROGRESS:
                message = self._hide(status.findtext("ErrorMessage"))
                raise AdapterError(f"IBKR could not produce the statement ({code}: {message})")
            self._sleep(delay)
            delay = min(delay * 2, 30.0)
        raise AdapterError("IBKR was still generating the statement; try again in a few minutes")

    async def fetch(self, since: datetime, until: datetime) -> ImportResult:
        """The query's own period decides what is in the statement; ``since`` and ``until``
        only drop fills outside them."""
        data = await asyncio.to_thread(self._statement)
        result = self.importer.parse(data, name=None, options=self._options)
        result.file_name = None
        result.fills = [
            f.model_copy(
                update={"source": f.source.model_copy(update={"kind": "api", "name": "ibkr_flex"})}
            )
            for f in result.fills
            if since <= f.executed_at <= until
        ]
        return result
