# gtfs2_trains — Home Assistant train position locations

Creates `geo_location` entities from the GeoJSON `FeatureCollection` files
written by the [gtfs2](https://github.com/vingerha/gtfs2) custom integration
for **train positions** (`www/gtfs2/<route>_<direction>.json`, e.g.
`bnsf_0.json`). Each Feature is one train; the integration exposes every
property of the feature as a rich state attribute, so automations, map cards
and the GTFS2 Live Card can track trains by entity.

Modeled on Home Assistant's built-in `geo_json_events` component, but instead
of a single event entity per feed it creates **one geo_location entity per
GeoJSON Feature** (one per train):

| Attribute | Source |
|-----------|--------|
| `latitude` / `longitude` | Point geometry coordinates |
| `state` | Distance to Home (km) |
| `source` | `gtfs2_trains` |
| *all GeoJSON properties* | e.g. `id`, `title`, `trip_id`, `route_id`, `direction_id`, `vehicle_id`, `vehicle_label` |
| `geometry_type`, `feature_id` | added for convenience |

## Installation

See [INSTALL.md](INSTALL.md) for HACS and manual installation,
configuration, updating and troubleshooting.

## Configuration

1. Add the **GTFS2 Train Positions** integration.
2. Choose a **file** source (path relative to the HA config dir, e.g.
   `www/gtfs2/bnsf_0.json`) or an **http(s) URL** to any GeoJSON
   FeatureCollection.
3. Entities `geo_location.<title>` appear for each Feature; new ids are added
   and (optionally) stale ones removed as the feed updates every 30 seconds.

## Development

```
python3 tests/test_feed.py tests/test_manager.py tests/test_entity.py
```

Tests run without a Home Assistant install (see `tests/ha_stub.py`).

See [docs/DESIGN.md](docs/DESIGN.md) for the architecture, the attribute
contract, failure modes, and the roadmap.
