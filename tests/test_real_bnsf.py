"""Parse the real gtfs2-produced bnsf_0.json fixture end to end."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ha_stub

feed = ha_stub.load("feed")

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "bnsf_0.json"


class TestRealBnsfFixture(unittest.TestCase):
    def setUp(self):
        self.raw = FIXTURE.read_text()
        self.features = feed._parse_features(self.raw)

    def test_parses_all_features(self):
        self.assertEqual(len(self.features), 9)

    def test_ids_are_unique_and_stable(self):
        ids = [f.feature_id for f in self.features]
        self.assertEqual(len(ids), len(set(ids)))
        for fid in ids:
            self.assertTrue(fid.startswith("BNSF_0_"))

    def test_point_geometry_yields_latlon(self):
        for f in self.features:
            self.assertEqual(f.geometry_type, "Point")
            self.assertIsInstance(f.latitude, float)
            self.assertIsInstance(f.longitude, float)
            # continental US sanity bounds
            self.assertTrue(25 <= f.latitude <= 50)
            self.assertTrue(-130 <= f.longitude <= -65)

    def test_properties_exposed_verbatim(self):
        f = self.features[0]
        for key in ("id", "title", "trip_id", "route_id", "direction_id",
                    "vehicle_id", "vehicle_label"):
            self.assertIn(key, f.properties)
        self.assertEqual(f.properties["route_id"], "BNSF")
        self.assertEqual(f.properties["direction_id"], 0)

    def test_title_used_as_entity_name(self):
        titles = [f.properties["title"] for f in self.features]
        self.assertTrue(any("train" in t for t in titles))


if __name__ == "__main__":
    unittest.main()
