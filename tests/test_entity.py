"""Tests for the geo_location entity's attribute mapping."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ha_stub

entity_mod = ha_stub.load("entity")
feed_mod = ha_stub.load("feed")
manager_mod = ha_stub.load("manager")


class FakeFeed:
    def __init__(self, features):
        self.entry_id = "test_entry"
        self._features = {f.feature_id: f for f in features}

    def get_feature(self, feature_id):
        return self._features.get(feature_id)


def feature(fid, lat=47.884827, lon=1.924645, **props):
    properties = {"id": fid, "title": "Test stop", **props}
    return feed_mod.GeoJsonFeature(
        feature_id=fid, geometry_type="Point", coordinates=[lon, lat], properties=properties
    )


class TestGtfs2TrainsLocationEvent(unittest.TestCase):
    def test_distance_and_attributes(self):
        feed = FakeFeed([feature("R40_0_17", stop_name="Gaston Galloux", route_id="R40")])
        entity = entity_mod.Gtfs2TrainsLocationEvent(feed, "R40_0_17")
        entity._feature_data = feed.get_feature("R40_0_17")

        # emulate what async_update does without a hass object
        f = entity._feature_data
        entity._attr_latitude = f.latitude
        entity._attr_longitude = f.longitude
        distance = entity_mod._haversine_km(
            (f.latitude, f.longitude), (47.907085, 1.90578)
        )
        self.assertGreater(distance, 0)
        self.assertLess(distance, 100)  # a few km in Orléans

        entity._feature_data = f
        attrs = entity.extra_state_attributes
        self.assertEqual(attrs["id"], "R40_0_17")
        self.assertEqual(attrs["route_id"], "R40")
        self.assertEqual(attrs["stop_name"], "Gaston Galloux")
        self.assertIn("latitude", attrs)
        self.assertIn("geometry_type", attrs)

    def test_empty_without_data(self):
        feed = FakeFeed([])
        entity = entity_mod.Gtfs2TrainsLocationEvent(feed, "missing")
        self.assertEqual(entity.extra_state_attributes, {})


if __name__ == "__main__":
    unittest.main()
