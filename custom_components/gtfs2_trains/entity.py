"""The geo_location entity carrying rich GeoJSON attributes."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import SIGNAL_DELETE_ENTITY, SIGNAL_UPDATE_ENTITY, SOURCE
from .manager import Gtfs2TrainsFeedManager

_LOGGER = logging.getLogger(__name__)

_EARTH_RADIUS_KM = 6371.0


def _haversine_km(point_a: tuple[float, float], point_b: tuple[float, float]) -> float:
    """Great-circle distance between (lat, lon) points, in km."""
    from math import asin, cos, radians, sin, sqrt

    lat_1, lon_1 = radians(point_a[0]), radians(point_a[1])
    lat_2, lon_2 = radians(point_b[0]), radians(point_b[1])
    dlat = lat_2 - lat_1
    dlon = lon_2 - lon_1
    a = sin(dlat / 2) ** 2 + cos(lat_1) * cos(lat_2) * sin(dlon / 2) ** 2
    return _EARTH_RADIUS_KM * 2 * asin(sqrt(a))


class Gtfs2TrainsLocationEvent(GeolocationEvent):
    """A geo_location entity backed by one GeoJSON Feature.

    State is the distance to the home location (in km, as provided by the
    geo_location component). All properties of the underlying GeoJSON Feature
    are exposed as extra state attributes, under their original names (e.g.
    ``trip_id``, ``route_id``, ``stop_id``, ``stop_name``, ...).
    """

    _attr_should_poll = False
    _attr_source = SOURCE

    def __init__(
        self, feed_manager: Gtfs2TrainsFeedManager, feature_id: str
    ) -> None:
        """Initialize the entity."""
        self._feed_manager = feed_manager
        self._feature_id = feature_id
        self._attr_unique_id = f"{feed_manager.entry_id}_{feature_id}"
        self._feature_data = None
        self._attr_name = feature_id

    async def async_added_to_hass(self) -> None:
        """Register update and delete signals."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_DELETE_ENTITY.format(self._feature_id),
                self._delete_callback,
            )
        )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_UPDATE_ENTITY.format(self._feature_id),
                self._update_callback,
            )
        )
        await self.async_update()
        self.async_write_ha_state()

    @callback
    def _delete_callback(self) -> None:
        """Remove this entity."""
        self.hass.async_create_task(self.async_remove(force_remove=True))

    @callback
    def _update_callback(self) -> None:
        """Schedule a state refresh."""
        self.async_schedule_update_ha_state(True)

    async def async_update(self) -> None:
        """Update state from the feed manager."""
        self._feature_data = self._feed_manager.get_feature(self._feature_id)
        if self._feature_data is None:
            return

        feature = self._feature_data
        if feature.latitude is not None:
            self._attr_latitude = feature.latitude
            self._attr_longitude = feature.longitude
            if (
                self.hass.config.latitude is not None
                and self.hass.config.longitude is not None
            ):
                self._attr_distance = round(
                    _haversine_km(
                        (self._attr_latitude, self._attr_longitude),
                        (self.hass.config.latitude, self.hass.config.longitude),
                    ),
                    1,
                )
        title = feature.properties.get("title")
        if title:
            self._attr_name = str(title)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return every property of the GeoJSON Feature plus geo info."""
        if self._feature_data is None:
            return {}
        attrs: dict[str, Any] = {}
        attrs.update(self._feature_data.properties)
        if self._attr_latitude is not None:
            attrs[ATTR_LATITUDE] = round(self._attr_latitude, 6)
            attrs[ATTR_LONGITUDE] = round(self._attr_longitude, 6)
        attrs["geometry_type"] = self._feature_data.geometry_type
        attrs["feature_id"] = self._feature_data.feature_id
        return attrs
