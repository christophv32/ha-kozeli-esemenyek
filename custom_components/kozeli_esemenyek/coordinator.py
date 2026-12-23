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
    CONF_WORKS,
    CONF_WORKS_MIN_DAYS,
    DEFAULT_KATVED_RADIUS,
    DEFAULT_ROAD_RADIUS,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_WORKS_MIN_DAYS,
    DOMAIN,
    EVENT_NEW,
    EVENT_NEW_WORK,
    MAX_ITEMS,
    MIN_SCAN_INTERVAL,
    SOURCE_KATVED,
    SOURCE_SEGMENTS,
    SOURCE_UTINFORM,
    SOURCE_WORKS,
    SOURCES,
    TIMEZONE,
)
from .parser import parse_katved, parse_segment, parse_utinform, parse_works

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
        self.works = bool(options.get(CONF_WORKS, False)) and bool(self.segments)
        self.works_min_days = float(options.get(CONF_WORKS_MIN_DAYS, DEFAULT_WORKS_MIN_DAYS))
        # What the sensors show: the sources, plus the watched road segments and the works on them
        self.views = list(self.sources)
        if self.segments:
            self.views.append(SOURCE_SEGMENTS)
        if self.works:
            self.views.append(SOURCE_WORKS)
        self.client = EventsClient(async_get_clientsession(hass))
        self._known: dict[str, set[str]] = {}  # only the views that were read at least once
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
        failed: dict[str, dict[str, Any]] = {}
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
                if self.works:
                    views.append(SOURCE_WORKS)
                    try:
                        planned = await self.client.async_get_planned()
                    except SourceError as err:  # the accidents are still good
                        _LOGGER.warning("Planned road works unavailable: %s", err)
                        failed = self._failed([SOURCE_WORKS], err)
                    else:
                        found[SOURCE_WORKS] = parse_works(
                            raw["active"], planned, self.lat, self.lon, time.time(),
                            self.segments, self.works_min_days,
                        )
            else:
                html = await self.client.async_get_katved_html()
                found = {source: parse_katved(html, self.lat, self.lon, self.katved_radius)}
        except SourceError as err:
            _LOGGER.warning("%s unavailable: %s", source, err)
            if source == SOURCE_UTINFORM and self.works and SOURCE_WORKS not in views:
                views.append(SOURCE_WORKS)
            return self._failed(views, err)
        return failed | {
            view: {"items": items[:MAX_ITEMS], "all": items, "count": len(items), "ok": True, "hiba": None}
            for view, items in found.items()
        }

    def _failed(self, views: list[str], err: Exception) -> dict[str, dict[str, Any]]:
        """Keep the last known data of the views, marked as not fresh."""
        return {
            view: {
                **((self.data or {}).get(view) or {"items": [], "all": [], "count": None}),
                "ok": False,
                "hiba": str(err)[:200],
            }
            for view in views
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
        """Fire an event for every incident or road work not seen before (not on startup)."""
        fired: set[str] = set()  # an event that is both nearby and on a segment is announced once
        for source in self.views:
            if not data[source]["ok"]:
                continue
            first_read = source not in self._known
            known = self._known.get(source, set())
            self._known[source] = set()
            for item in data[source]["all"]:
                ids = item.get("ids") or [item["id"]]
                self._known[source].update(ids)
                if first_read or set(ids) & known or set(ids) & fired:
                    continue
                fired.update(ids)
                payload = {
                    "entry_id": self.entry.entry_id,
                    "forras": source,
                    **{k: v for k, v in item.items() if k not in ("ids",)},
                }
                if source == SOURCE_WORKS:
                    self.hass.bus.async_fire(EVENT_NEW_WORK, payload)
                    continue
                payload["baleset"] = bool(item.get("baleset")) or (
                    source == SOURCE_KATVED and "baleset" in (item.get("tipus") or "").lower()
                )
                self.hass.bus.async_fire(EVENT_NEW, payload)
