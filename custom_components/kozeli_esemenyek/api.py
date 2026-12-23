"""Async client for the public Útinform and disaster-management (VÉSZ) pages."""
from __future__ import annotations

import asyncio

import aiohttp

from .const import KATVED_URL, USER_AGENT, UTINFORM_URL


class SourceError(Exception):
    """A data source could not be read."""


class EventsClient:
    """Fetches raw data; parsing lives in parser.py."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get(self, url: str, as_json: bool):
        try:
            async with asyncio.timeout(30):
                resp = await self._session.get(
                    url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"}
                )
                resp.raise_for_status()
                if as_json:
                    return await resp.json(content_type=None)
                return await resp.text()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise SourceError(f"{url}: {err}") from err

    async def async_get_utinform(self) -> dict[str, list[dict]]:
        """GeoJSON features of the accident and the active-situation feeds."""
        out: dict[str, list[dict]] = {}
        for kind in ("accident", "active"):
            data = await self._get(UTINFORM_URL.format(path=kind), as_json=True)
            out[kind] = (data or {}).get("features") or []
        return out

    async def async_get_planned(self) -> list[dict]:
        """GeoJSON features of the situations that have not started yet."""
        data = await self._get(UTINFORM_URL.format(path="future"), as_json=True)
        return (data or {}).get("features") or []

    async def async_get_katved_html(self) -> str:
        return await self._get(KATVED_URL, as_json=False)
