# geo_route — Home Assistant GeoJSON location integration

Creates `geo_location` entities from GeoJSON `FeatureCollection` files,
designed to pair with the [gtfs2](https://github.com/vingerha/gtfs2) custom
integration, which writes one GeoJSON file per route
(`<route>_<direction>_route.json`) into `www/gtfs2`.

Modeled on Home Assistant's built-in `geo_json_events` component, but instead
of a single event entity per feed it creates **one geo_location entity per
GeoJSON Feature**, and exposes every property of the feature as a rich state
attribute:

| Attribute | Source |
|-----------|--------|
| `latitude` / `longitude` | Point geometry coordinates |
| `state` | Distance to Home (km) |
| `source` | `geo_route` |
| *all GeoJSON properties* | e.g. `id`, `title`, `trip_id`, `route_id`, `stop_id`, `stop_name`, `stop_sequence`, `departure_time` |
| `geometry_type`, `feature_id` | added for convenience |

## Installation

### HACS (custom repository)
Add this repository as a custom repository in HACS and install
"GeoJSON Route Locations".

### Manual
Copy `custom_components/geo_route` into your Home Assistant
`custom_components` directory and restart.

## Configuration

1. Add the **GeoJSON Route Locations** integration.
2. Choose a **file** source (path relative to the HA config dir, e.g.
   `www/gtfs2/R40_0_route.json`) or an **http(s) URL** to any GeoJSON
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
