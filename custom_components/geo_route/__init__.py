"""The geo_route integration.

Creates geo_location entities from GeoJSON FeatureCollections, e.g. the
``<route>_<direction>_route.json`` and vehicle position files written by the
gtfs2 custom integration. Every property found on a GeoJSON Feature is exposed
as a rich state attribute on the matching geo_location entity.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from .feed import GeoJsonFileFeed
from .manager import GeoRouteFeedManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.GEO_LOCATION]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up geo_route from a config entry."""
    feed = GeoJsonFileFeed(hass, entry.data)
    manager = GeoRouteFeedManager(hass, entry, feed)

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
