"""Tests for the GeoJSON feed parsing."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ha_stub

_feed = ha_stub.load("feed")
GeoJsonReadError = _feed.GeoJsonReadError
_parse_features = _feed._parse_features


def sample_route_geojson() -> str:
    """The kind of file gtfs2 writes: <route>_<direction>_route.json."""
    return json.dumps(
        {
            "type": "FeatureCollection",
            "properties": {"trip_id": "T42", "route_id": "R40", "direction_id": "0"},
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [1.924645, 47.884827]},
                    "properties": {
                        "id": "R40_0_17",
                        "title": "Gaston Galloux_stop",
                        "trip_id": "T42",
                        "stop_id": "STOP_1",
                        "stop_name": "Gaston Galloux",
                        "stop_sequence": 17,
                    },
                },
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [1.90578, 47.907085]},
                    "properties": {
                        "id": "R40_0_23",
                        "title": "Gare_stop",
                        "trip_id": "T42",
                        "stop_id": "STOP_2",
                        "stop_name": "Gare d'Orléans",
                        "stop_sequence": 23,
                    },
                },
            ],
        }
    )


class TestParseFeatures(unittest.TestCase):
    def test_parses_features_keyed_by_id(self):
        features = _parse_features(sample_route_geojson())
        self.assertEqual(len(features), 2)
        self.assertEqual(features[0].feature_id, "R40_0_17")
        self.assertEqual(features[0].latitude, 47.884827)
        self.assertEqual(features[0].longitude, 1.924645)
        self.assertEqual(features[1].properties["stop_name"], "Gare d'Orléans")

    def test_missing_id_gets_synthetic_id(self):
        data = {"type": "FeatureCollection", "features": [{"type": "Feature"}]}
        features = _parse_features(json.dumps(data))
        self.assertTrue(features[0].feature_id.startswith("feature_"))

    def test_invalid_json_raises(self):
        with self.assertRaises(GeoJsonReadError):
            _parse_features("not json")

    def test_wrong_type_raises(self):
        with self.assertRaises(GeoJsonReadError):
            _parse_features(json.dumps({"type": "Feature"}))


if __name__ == "__main__":
    unittest.main()
