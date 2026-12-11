"""The gtfs2_trains integration.

Creates geo_location entities from the train-position GeoJSON
FeatureCollections written by the gtfs2 custom integration
(``www/gtfs2/<route>_<direction>.json``, e.g. ``bnsf_0.json``). Each
Feature is one train; every property found on it is exposed as a rich state
attribute on the matching geo_location entity.

Refresh triggers for automations:
- service ``gtfs2_trains.reload``: refresh all configured entries now
- service ``gtfs2_trains.refresh``: refresh one entry (by entry_id or title)
- event ``gtfs2_trains_refresh``: same as reload; fires the same path
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .feed import GeoJsonFileFeed
from .manager import Gtfs2TrainsFeedManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.GEO_LOCATION]

SERVICE_REFRESH = "refresh"
SERVICE_RELOAD = "reload"
EVENT_REFRESH = "gtfs2_trains_refresh"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up gtfs2_trains from a config entry."""
    feed = GeoJsonFileFeed(hass, entry.data)
    manager = Gtfs2TrainsFeedManager(hass, entry, feed)

    entry.runtime_data = manager
    entry.async_on_unload(entry.add_update_listener(async_update_options))
    entry.async_on_unload(manager.async_stop)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await manager.async_init()
    return True


async def async_update_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when its options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register the refresh service and event trigger."""

    def _managers() -> list[Gtfs2TrainsFeedManager]:
        return [
            entry.runtime_data
            for entry in hass.config_entries.async_entries(DOMAIN)
            if getattr(entry, "runtime_data", None) is not None
        ]

    async def handle_refresh(call: ServiceCall) -> None:
        """Refresh the requested entries (all, by entry_id, or by title)."""
        entry_id = call.data.get("entry_id")
        title = call.data.get("title")
        managers = _managers()
        if entry_id:
            managers = [m for m in managers if m.entry_id == entry_id]
        elif title:
            managers = [m for m in managers if m._feed.title == title]
        if not managers:
            raise HomeAssistantError("No matching gtfs2_trains entry found")
        for manager in managers:
            await manager.async_update()

    async def handle_event(event: Event) -> None:
        """Refresh all entries when the event fires."""
        _LOGGER.debug("gtfs2_trains_refresh event received")
        for manager in _managers():
            await manager.async_update()

    hass.services.async_register(
        DOMAIN, SERVICE_REFRESH, handle_refresh, schema=None
    )
    hass.services.async_register(DOMAIN, SERVICE_RELOAD, handle_refresh)
    hass.bus.async_listen(EVENT_REFRESH, handle_event)
    return True
