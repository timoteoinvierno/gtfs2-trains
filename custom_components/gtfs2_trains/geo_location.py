"""Geo_location platform: one entity per GeoJSON Feature.

Mirrors the geo_json_events platform: entities are created on demand when the
feed reports a new feature id, and refreshed in place when it changes.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import Gtfs2TrainsLocationEvent
from .manager import Gtfs2TrainsFeedManager

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the gtfs2_trains geo_location platform."""
    manager: Gtfs2TrainsFeedManager = entry.runtime_data

    @callback
    def async_add_geo_locations(feature_id: str) -> None:
        _LOGGER.debug("Adding geo_location %s", feature_id)
        async_add_entities([Gtfs2TrainsLocationEvent(manager, feature_id)])

    entry.async_on_unload(
        async_dispatcher_connect(
            hass, manager.signal_new_entity, async_add_geo_locations
        )
    )
