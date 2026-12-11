"""Tests for the feed manager's feature bookkeeping."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ha_stub

manager_mod = ha_stub.load("manager")
feed_mod = ha_stub.load("feed")
Gtfs2TrainsFeedManager = manager_mod.Gtfs2TrainsFeedManager


class FakeFeed:
    """Feed whose contents a test script drives."""

    def __init__(self):
        self.features = []

    async def async_get_features(self):
        return list(self.features)


class FakeHass:
    pass


class FakeEntry:
    entry_id = "test_entry"
    options = {}


def feature(fid, lat=1.0, lon=2.0):
    return feed_mod.GeoJsonFeature(
        feature_id=fid, geometry_type="Point", coordinates=[lon, lat], properties={"id": fid}
    )


class TestManager(unittest.IsolatedAsyncioTestCase):
    async def test_tracks_added_and_removed_features(self):
        hass = FakeHass()
        feed = FakeFeed()
        mgr = Gtfs2TrainsFeedManager(hass, FakeEntry(), feed)

        feed.features = [feature("a"), feature("b")]
        await mgr.async_update()
        self.assertEqual(mgr.feature_ids(), ["a", "b"])

        # feature c appears, a disappears
        feed.features = [feature("b"), feature("c")]
        await mgr.async_update()
        self.assertEqual(sorted(mgr.feature_ids()), ["b", "c"])

        # lookups work
        self.assertIsNotNone(mgr.get_feature("b"))
        self.assertIsNone(mgr.get_feature("a"))


if __name__ == "__main__":
    unittest.main()
