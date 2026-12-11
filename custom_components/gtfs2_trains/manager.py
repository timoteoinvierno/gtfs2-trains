"""Track GeoJSON features and dispatch create/update/delete events."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    CONF_REMOVE_STALE,
    CONF_SCAN_INTERVAL,
    DEFAULT_REMOVE_STALE,
    DEFAULT_SCAN_INTERVAL,
    SIGNAL_DELETE_ENTITY,
    SIGNAL_UPDATE_ENTITY,
)
from .feed import GeoJsonFeature, GeoJsonFileFeed

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)


class Gtfs2TrainsFeedManager:
    """Maintains the current feature set for one config entry."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, feed: GeoJsonFileFeed
    ) -> None:
        """Initialize."""
        self._hass = hass
        self.entry_id: str = entry.entry_id
        self._remove_stale = entry.options.get(CONF_REMOVE_STALE, DEFAULT_REMOVE_STALE)
        self._update_interval = entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        self._feed = feed
        self._features: dict[str, GeoJsonFeature] = {}
        self._stop_callbacks: list = []
        self._track_remove_callback = None
        self.signal_new_entity = f"gtfs2_trains_new_geo_location_{self.entry_id}"

    async def async_init(self) -> None:
        """Do the first update and schedule regular polling."""

        async def update(event_time: datetime) -> None:
            await self.async_update()

        try:
            await self.async_update()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Error on initial GeoJSON read: %s", err)

        self._track_remove_callback = async_track_time_interval(
            self._hass, update, self._update_interval
        )
        _LOGGER.debug("gtfs2_trains manager initialized for %s", self._feed.title)

    async def async_stop(self) -> None:
        """Stop polling."""
        if self._track_remove_callback:
            self._track_remove_callback()
            self._track_remove_callback = None

    def get_feature(self, feature_id: str) -> GeoJsonFeature | None:
        """Return the current feature data for an id."""
        return self._features.get(feature_id)

    def feature_ids(self) -> list[str]:
        """Return all currently known feature ids."""
        return list(self._features.keys())

    async def async_update(self) -> None:
        """Refresh the feature set from the feed."""
        new_features: dict[str, GeoJsonFeature] = {}
        for feature in await self._feed.async_get_features():
            new_features[feature.feature_id] = feature

        added = set(new_features) - set(self._features)
        removed = set(self._features) - set(new_features)
        kept = set(new_features) & set(self._features)

        self._features = new_features

        for feature_id in added:
            _LOGGER.debug("gtfs2_trains new feature %s", feature_id)
            async_dispatcher_send(
                self._hass, self.signal_new_entity, feature_id
            )

        for feature_id in kept:
            async_dispatcher_send(
                self._hass,
                SIGNAL_UPDATE_ENTITY.format(feature_id),
                self.entry_id,
            )

        if self._remove_stale:
            for feature_id in removed:
                async_dispatcher_send(
                    self._hass,
                    SIGNAL_DELETE_ENTITY.format(feature_id),
                    self.entry_id,
                )
