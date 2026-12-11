"""Config flow for the gtfs2_trains integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
)

from .const import (
    CONF_FILENAME,
    CONF_REMOVE_STALE,
    CONF_SCAN_INTERVAL,
    CONF_SOURCE,
    CONF_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .feed import GeoJsonFileFeed, GeoJsonReadError

_LOGGER = logging.getLogger(__name__)

SOURCE_FILE = "file"
SOURCE_URL = "url"
SOURCE_CONTENT = "content"

SOURCE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SOURCE, default=SOURCE_FILE): SelectSelector(
            SelectSelectorConfig(options=[SOURCE_FILE, SOURCE_URL])
        ),
        vol.Optional(CONF_FILENAME): str,
        vol.Optional(CONF_URL): str,
    }
)


class Gtfs2TrainsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for gtfs2_trains."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the start of the config flow."""
        errors: dict[str, str] = {}
        if user_input is not None:
            source_type = user_input[CONF_SOURCE]
            if source_type == SOURCE_FILE:
                filename = user_input.get(CONF_FILENAME, "").strip()
                unique_id = filename
            else:
                url = user_input.get(CONF_URL, "").strip()
                unique_id = url

            if unique_id:
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()

                source = {
                    CONF_SOURCE: source_type,
                    CONF_FILENAME: filename if source_type == SOURCE_FILE else None,
                    CONF_URL: url if source_type == SOURCE_URL else None,
                }
                feed = GeoJsonFileFeed(self.hass, source)
                try:
                    features = await feed.async_get_features()
                    if not features:
                        errors["base"] = "invalid_geojson"
                    else:
                        return self.async_create_entry(
                            title=feed.title,
                            data=source,
                        )
                except GeoJsonReadError as err:
                    _LOGGER.debug("GeoJSON read error: %s", err)
                    errors["base"] = "cannot_read"
            else:
                errors["base"] = "invalid_geojson"

        data_schema = SOURCE_SCHEMA
        return self.async_show_form(
            step_id="user", data_schema=data_schema, errors=errors
        )

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return Gtfs2TrainsOptionsFlowHandler(config_entry)


class Gtfs2TrainsOptionsFlowHandler(OptionsFlow):
    """Handle gtfs2_trains options."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_REMOVE_STALE,
                        default=self._config_entry.options.get(
                            CONF_REMOVE_STALE, True
                        ),
                    ): BooleanSelector(),
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=int(
                            self._config_entry.options.get(
                                CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                            ).total_seconds()
                        ),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=5, max=3600, step=5, unit_of_measurement="seconds"
                        )
                    ),
                }
            ),
        )
