"""'Accident nearby' binary sensor."""
from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import SOURCE_KATVED, SOURCE_UTINFORM
from .coordinator import EventsCoordinator
from .sensor import device_info


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([AccidentNearby(entry.runtime_data, entry)])


class AccidentNearby(CoordinatorEntity[EventsCoordinator], BinarySensorEntity):
    """On while there is an accident within the configured radius."""

    _attr_has_entity_name = True
    _attr_translation_key = "accident_nearby"
    _attr_device_class = BinarySensorDeviceClass.SAFETY
    _attr_icon = "mdi:alert-octagon"

    def __init__(self, coordinator: EventsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_accident_nearby"
        self._attr_device_info = device_info(entry)

    def _accidents(self) -> list[dict[str, Any]]:
        data = self.coordinator.data or {}
        road = [i for i in (data.get(SOURCE_UTINFORM) or {}).get("items") or [] if i.get("baleset")]
        kat = [
            i for i in (data.get(SOURCE_KATVED) or {}).get("items") or [] if "baleset" in (i.get("tipus") or "").lower()
        ]
        return sorted(road + kat, key=lambda i: i.get("tav_km") or 0)

    @property
    def is_on(self) -> bool:
        return bool(self._accidents())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        acc = self._accidents()
        first = acc[0] if acc else {}
        return {
            "darab": len(acc),
            "legkozelebbi": first.get("hely") or first.get("cim"),
            "tav_km": first.get("tav_km"),
        }
