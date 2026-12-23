"""Event-count sensors with the event list in the attributes."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SOURCE_KATVED, SOURCE_SEGMENTS, SOURCE_UTINFORM, SOURCE_WORKS
from .coordinator import EventsCoordinator

ATTRIBUTION = {
    SOURCE_UTINFORM: "Adatforrás: utinform.hu (nem hivatalos integráció)",
    SOURCE_SEGMENTS: "Adatforrás: utinform.hu (nem hivatalos integráció)",
    SOURCE_WORKS: "Adatforrás: utinform.hu (nem hivatalos integráció)",
    SOURCE_KATVED: "Adatforrás: katasztrofavedelem.hu (nem hivatalos integráció)",
}
ICON = {SOURCE_WORKS: "mdi:excavator", SOURCE_SEGMENTS: "mdi:road-variant", SOURCE_UTINFORM: "mdi:car-emergency", SOURCE_KATVED: "mdi:fire-truck"}
KEY = {SOURCE_WORKS: "road_works", SOURCE_SEGMENTS: "segment_events", SOURCE_UTINFORM: "road_events", SOURCE_KATVED: "katved_events"}


def device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="Útinform / Katasztrófavédelem",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: EventsCoordinator = entry.runtime_data
    async_add_entities(EventsSensor(coordinator, entry, source) for source in coordinator.views)


class EventsSensor(CoordinatorEntity[EventsCoordinator], SensorEntity):
    """Number of nearby events; the list is in the ``items`` attribute."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "db"

    def __init__(self, coordinator: EventsCoordinator, entry: ConfigEntry, source: str) -> None:
        super().__init__(coordinator)
        self.source = source
        self._attr_unique_id = f"{entry.entry_id}_{KEY[source]}"
        self._attr_translation_key = KEY[source]
        self._attr_icon = ICON[source]
        self._attr_attribution = ATTRIBUTION[source]
        self._attr_device_info = device_info(entry)

    @property
    def _data(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(self.source) or {}

    @property
    def native_value(self) -> int | None:
        return self._data.get("count")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        items = self._data.get("items") or []
        attrs: dict[str, Any] = {
            "items": items,
            "ids": [i for item in items for i in (item.get("ids") or [item["id"]])],
            "ok": self._data.get("ok"),
            "hiba": self._data.get("hiba"),
            "frissitve": (self.coordinator.data or {}).get("updated"),
            "forras": self.source,
        }
        if self.source in (SOURCE_UTINFORM, SOURCE_SEGMENTS):
            attrs["balesetek"] = sum(1 for i in items if i.get("baleset"))
        found = self._data.get("all") or []
        if self.source == SOURCE_WORKS:
            attrs["tervezett"] = sum(1 for i in found if i["tervezett"])
            attrs["folyamatban"] = len(found) - attrs["tervezett"]
        if self.source in (SOURCE_SEGMENTS, SOURCE_WORKS):
            attrs["szakaszok"] = {
                seg["label"]: sum(1 for i in found if seg["label"] in i["szakaszok"])
                for seg in self.coordinator.segments
            }
        return attrs
