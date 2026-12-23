"""Data update coordinator."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
import time
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import EventsClient, SourceError
from .const import (
    CONF_KATVED_RADIUS,
    CONF_LOCATION,
    CONF_USE_HOME,
    CONF_OBSTRUCTIONS,
    CONF_ROAD_RADIUS,
    CONF_SCAN_INTERVAL,
    CONF_SEGMENTS,
    CONF_SOURCES,
    DEFAULT_KATVED_RADIUS,
    DEFAULT_ROAD_RADIUS,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EVENT_NEW,
    MAX_ITEMS,
    MIN_SCAN_INTERVAL,
    SOURCE_KATVED,
    SOURCE_SEGMENTS,
    SOURCE_UTINFORM,
    SOURCES,
    TIMEZONE,
)
from .parser import parse_katved, parse_segment, parse_utinform

_LOGGER = logging.getLogger(__name__)
_TZ = ZoneInfo(TIMEZONE)


def resolve_location(hass: HomeAssistant, options: dict) -> tuple[float, float]:
    """Configured point, or the Home Assistant home location."""
    loc = options.get(CONF_LOCATION) or {}
    if not options.get(CONF_USE_HOME, True) and loc.get("latitude") is not None and loc.get("longitude") is not None:
        return float(loc["latitude"]), float(loc["longitude"])
    return float(hass.config.latitude), float(hass.config.longitude)


class EventsCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the enabled sources and fires an event for every new incident."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        options = {**entry.data, **entry.options}
        self.lat, self.lon = resolve_location(hass, options)
        self.road_radius = float(options.get(CONF_ROAD_RADIUS, DEFAULT_ROAD_RADIUS))
        self.katved_radius = float(options.get(CONF_KATVED_RADIUS, DEFAULT_KATVED_RADIUS))
        self.sources: list[str] = [s for s in SOURCES if s in (options.get(CONF_SOURCES) or SOURCES)]
        self.obstructions = bool(options.get(CONF_OBSTRUCTIONS, True))
        self.segments: list[dict[str, Any]] = []
        if SOURCE_UTINFORM in self.sources:
            self.segments = [parse_segment(s) for s in options.get(CONF_SEGMENTS) or []]
        # What the sensors show: the sources, plus the watched road segments
        self.views = self.sources + ([SOURCE_SEGMENTS] if self.segments else [])
        self.client = EventsClient(async_get_clientsession(hass))
        self._known: dict[str, set[str]] | None = None
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=max(MIN_SCAN_INTERVAL, int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)))
            ),
        )

    async def _fetch(self, source: str) -> dict[str, dict[str, Any]]:
        """Read one source; returns the data of every view that is built from it."""
        views = [source]
        if source == SOURCE_UTINFORM and self.segments:
            views.append(SOURCE_SEGMENTS)
        try:
            if source == SOURCE_UTINFORM:
                raw = await self.client.async_get_utinform()
                found = {
                    view: parse_utinform(
                        raw, self.lat, self.lon, self.road_radius, time.time(), self.obstructions,
                        self.segments, only_segments=view == SOURCE_SEGMENTS,
                    )
                    for view in views
                }
            else:
                html = await self.client.async_get_katved_html()
                found = {source: parse_katved(html, self.lat, self.lon, self.katved_radius)}
        except SourceError as err:
            _LOGGER.warning("%s unavailable: %s", source, err)
            return {
                view: {
                    **((self.data or {}).get(view) or {"items": [], "all": [], "count": None}),
                    "ok": False,
                    "hiba": str(err)[:200],
                }
                for view in views
            }
        return {
            view: {"items": items[:MAX_ITEMS], "all": items, "count": len(items), "ok": True, "hiba": None}
            for view, items in found.items()
        }

    async def _async_update_data(self) -> dict[str, Any]:
        data: dict[str, Any] = {}
        for source in self.sources:
            data.update(await self._fetch(source))
        if self.sources and all(not data[s]["ok"] and data[s]["count"] is None for s in self.sources):
            raise UpdateFailed("; ".join(data[s]["hiba"] for s in self.sources))
        data["updated"] = datetime.now(_TZ).strftime("%H:%M")
        self._announce(data)
        return data

    def _announce(self, data: dict[str, Any]) -> None:
        """Fire kozeli_esemenyek_uj_esemeny for incidents not seen before (not on startup)."""
        current: dict[str, set[str]] = {}
        fired: set[str] = set()  # an event that is both nearby and on a segment is announced once
        for source in self.views:
            current[source] = set()
            for item in data[source]["all"]:
                ids = item.get("ids") or [item["id"]]
                current[source].update(ids)
                if self._known is None or not data[source]["ok"]:
                    continue
                if set(ids) & self._known.get(source, set()) or set(ids) & fired:
                    continue
                fired.update(ids)
                self.hass.bus.async_fire(
                    EVENT_NEW,
                    {
                        "entry_id": self.entry.entry_id,
                        "forras": source,
                        "baleset": bool(item.get("baleset")) or (source == SOURCE_KATVED and "baleset" in (item.get("tipus") or "").lower()),
                        **{k: v for k, v in item.items() if k not in ("ids",)},
                    },
                )
            if not data[source]["ok"] and self._known is not None:
                current[source] |= self._known.get(source, set())
        self._known = current
