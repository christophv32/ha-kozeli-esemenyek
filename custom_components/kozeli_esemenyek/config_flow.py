"""Config flow for Közeli események."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_KATVED_RADIUS,
    CONF_LOCATION,
    CONF_OBSTRUCTIONS,
    CONF_ROAD_RADIUS,
    CONF_SCAN_INTERVAL,
    CONF_SEGMENTS,
    CONF_SOURCES,
    CONF_USE_HOME,
    CONF_WORKS,
    CONF_WORKS_MIN_DAYS,
    DEFAULT_KATVED_RADIUS,
    DEFAULT_ROAD_RADIUS,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_WORKS_MIN_DAYS,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    SOURCE_UTINFORM,
    SOURCES,
)
from .parser import parse_segment


def _schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    loc = d.get(CONF_LOCATION) or {"latitude": hass.config.latitude, "longitude": hass.config.longitude}
    km = lambda lo, hi: selector.NumberSelector(  # noqa: E731
        selector.NumberSelectorConfig(min=lo, max=hi, step=0.5, unit_of_measurement="km", mode=selector.NumberSelectorMode.BOX)
    )
    return vol.Schema(
        {
            vol.Required(CONF_USE_HOME, default=d.get(CONF_USE_HOME, True)): selector.BooleanSelector(),
            vol.Optional(CONF_LOCATION, default=loc): selector.LocationSelector(
                selector.LocationSelectorConfig(radius=False)
            ),
            vol.Required(CONF_SOURCES, default=d.get(CONF_SOURCES, SOURCES)): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=SOURCES, multiple=True, mode=selector.SelectSelectorMode.LIST, translation_key="sources"
                )
            ),
            vol.Required(CONF_ROAD_RADIUS, default=d.get(CONF_ROAD_RADIUS, DEFAULT_ROAD_RADIUS)): km(1, 100),
            vol.Required(CONF_KATVED_RADIUS, default=d.get(CONF_KATVED_RADIUS, DEFAULT_KATVED_RADIUS)): km(1, 50),
            # suggested value, not default: a default would bring back a list the user has emptied
            vol.Optional(
                CONF_SEGMENTS, description={"suggested_value": d.get(CONF_SEGMENTS) or []}
            ): selector.TextSelector(selector.TextSelectorConfig(multiple=True)),
            vol.Required(CONF_WORKS, default=d.get(CONF_WORKS, False)): selector.BooleanSelector(),
            vol.Required(
                CONF_WORKS_MIN_DAYS, default=d.get(CONF_WORKS_MIN_DAYS, DEFAULT_WORKS_MIN_DAYS)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=365, step=1, unit_of_measurement="nap" if hass.config.language == "hu" else "d",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(CONF_OBSTRUCTIONS, default=d.get(CONF_OBSTRUCTIONS, True)): selector.BooleanSelector(),
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=max(MIN_SCAN_INTERVAL, int(d.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL, unit_of_measurement="min", mode=selector.NumberSelectorMode.BOX
                )
            ),
        }
    )


def _segments(user_input: dict[str, Any]) -> list[str]:
    """Non-empty rows, without repeats."""
    return list(dict.fromkeys(s.strip() for s in user_input.get(CONF_SEGMENTS) or [] if s.strip()))


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    if data.get(CONF_USE_HOME, True):
        data.pop(CONF_LOCATION, None)  # nothing to store, the home zone is used
    data[CONF_SEGMENTS] = _segments(user_input)
    return data


def _errors(user_input: dict[str, Any]) -> dict[str, str]:
    if not user_input.get(CONF_SOURCES):
        return {CONF_SOURCES: "no_sources"}
    if not user_input.get(CONF_USE_HOME, True) and not user_input.get(CONF_LOCATION):
        return {CONF_LOCATION: "no_location"}
    segments = _segments(user_input)
    if segments and SOURCE_UTINFORM not in user_input[CONF_SOURCES]:
        return {CONF_SEGMENTS: "segments_need_utinform"}
    if user_input.get(CONF_WORKS) and not segments:
        return {CONF_SEGMENTS: "works_need_segments"}
    try:
        for segment in segments:
            parse_segment(segment)
    except ValueError:
        return {CONF_SEGMENTS: "invalid_segment"}
    return {}


class EventsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _errors(user_input)
            if not errors:
                return self.async_create_entry(title="Közeli események", data={}, options=_clean(user_input))
        return self.async_show_form(step_id="user", data_schema=_schema(self.hass, user_input or {}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EventsOptionsFlow()


class EventsOptionsFlow(OptionsFlow):
    """Change place, radius and sources."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _errors(user_input)
            if not errors:
                return self.async_create_entry(data=_clean(user_input))
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(self.hass, dict(user_input or self.config_entry.options)),
            errors=errors,
        )
