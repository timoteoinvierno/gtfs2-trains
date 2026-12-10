"""Read GeoJSON FeatureCollections from local files or HTTP URLs.

This module knows nothing about Home Assistant entities: it turns raw GeoJSON
into plain ``GeoJsonFeature`` dataclass objects, keyed by the ``id`` property
of each Feature so that entities survive reloads and can be matched across
updates.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


@dataclass
class GeoJsonFeature:
    """A single Feature of a GeoJSON FeatureCollection, flattened."""

    feature_id: str
    geometry_type: str | None = None
    coordinates: list[Any] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)

    @property
    def latitude(self) -> float | None:
        """Latitude of a Point geometry."""
        if self.geometry_type == "Point" and len(self.coordinates) >= 2:
            return float(self.coordinates[1])
        return None

    @property
    def longitude(self) -> float | None:
        """Longitude of a Point geometry."""
        if self.geometry_type == "Point" and len(self.coordinates) >= 2:
            return float(self.coordinates[0])
        return None


class GeoJsonReadError(Exception):
    """Raised when GeoJSON data cannot be read or parsed."""


class GeoJsonFileFeed:
    """Read GeoJSON FeatureCollections from disk or over HTTP."""

    def __init__(self, hass: HomeAssistant, source: dict[str, Any]) -> None:
        """Store the source description (filename, url)."""
        self._hass = hass
        self._filename: str | None = source.get("filename")
        self._url: str | None = source.get("url")

    @property
    def title(self) -> str:
        """Human readable description of this feed."""
        return self._filename or self._url or "unknown"

    async def async_get_features(self) -> list[GeoJsonFeature]:
        """Return the features of the FeatureCollection."""
        if self._filename:
            raw = await self._hass.async_add_executor_job(self._read_file)
        else:
            raw = await self._read_url()
        return _parse_features(raw)

    def _read_file(self) -> str:
        if not self._filename:
            raise GeoJsonReadError("no filename configured")
        path = self._hass.config.path(self._filename)
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    async def _read_url(self) -> str:
        import aiohttp

        assert self._url
        session = self._hass.helpers.aiohttp_client.async_get_clientsession(
            self._hass
        )
        async with session.get(self._url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            if resp.status != 200:
                raise GeoJsonReadError(f"HTTP {resp.status}")
            return await resp.text()


def _parse_features(raw: str) -> list[GeoJsonFeature]:
    """Parse a FeatureCollection into features, keyed by id."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as err:
        raise GeoJsonReadError(f"invalid JSON: {err}") from err

    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise GeoJsonReadError("not a GeoJSON FeatureCollection")

    features: list[GeoJsonFeature] = []
    for idx, feature in enumerate(data.get("features", [])):
        properties = dict(feature.get("properties") or {})
        geometry = feature.get("geometry") or {}
        feature_id = str(
            properties.get("id", feature.get("id", f"feature_{idx}"))
        )
        features.append(
            GeoJsonFeature(
                feature_id=feature_id,
                geometry_type=geometry.get("type"),
                coordinates=geometry.get("coordinates") or [],
                properties=properties,
            )
        )
    return features
