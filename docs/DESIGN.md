# gtfs2_trains — Design Documentation

Last updated: 2026-05-17 · Component version: 0.1.0 · Tests: 7 passing (Python ≥3.11, no HA install required)

## 1. Purpose

`gtfs2_trains` is a Home Assistant custom integration that turns the GeoJSON
`FeatureCollection` files written by the [gtfs2](https://github.com/vingerha/gtfs2)
custom integration into `geo_location` entities — one entity per **train** —
with **every property of each GeoJSON Feature exposed as rich state
attributes**.

Primary use case: tracking train positions. gtfs2 writes one file per
train line into `<config>/www/gtfs2/`, named (after filename sanitization)
`<route>_<direction>.json` (e.g. `bnsf_0.json`). Each Feature is one train
with properties `id`, `title`, `trip_id`, `route_id`, `direction_id`,
`vehicle_id`, `vehicle_label`; `gtfs2_trains` makes each of them a
first-class HA entity.

Secondary use case: any local file or http(s)-served GeoJSON FeatureCollection
(the config flow validates on entry, so bad sources are rejected up front).

## 2. Relationship to geo_json_events

The integration is modeled on HA core's `geo_json_events`
(`/tmp/ha-core/homeassistant/components/geo_json_events/`, cloned for
reference). Differences:

| Aspect | geo_json_events | gtfs2_trains |
|---|---|---|
| Entities per feed | one per feed entry | **one per GeoJSON Feature**, keyed by feature `id` |
| Attributes | `external_id` only | every GeoJSON property, verbatim, plus `latitude`/`longitude`/`geometry_type`/`feature_id` |
| Entity naming | feed title | Feature `title` property when present, else feature id |
| State | distance to home (feed-provided) | distance to home in km, computed locally (haversine) |
| Source config | YAML `event:`/feed | config flow: local file **or** http(s) URL |

## 3. Architecture

Layered so the GeoJSON logic is transport-agnostic and testable without HA:

```
config_flow.py ── validates source ──► __init__.py (entry setup)
                                            │
                                       manager.py            state bookkeeping
                                       (Gtfs2TrainsFeedManager)  diff added/removed,
                                            │                  signal dispatch
                                       feed.py                 transport + parsing
                                       (GeoJsonFileFeed,        (file / http,
                                        GeoJsonFeature)           FeatureCollection)
                                            │
geo_location.py ──► entity.py (Gtfs2TrainsLocationEvent : GeolocationEvent)
```

### 3.1 Module responsibilities

| Module | Responsibility |
|---|---|
| `const.py` | domain (`gtfs2_trains`), config keys, signals (`gtfs2_trains_delete_{}`, `gtfs2_trains_update_{}`), defaults (30 s poll, stale removal on) |
| `feed.py` | `GeoJsonFileFeed` reads file (via `hass.async_add_executor_job`) or URL (via HA aiohttp session) and parses to `GeoJsonFeature` dataclass objects. `_parse_features()` is pure stdlib and fully unit-tested |
| `manager.py` | `Gtfs2TrainsFeedManager` polls the feed every 30 s (`async_track_time_interval`), diffs old vs new feature-id sets, dispatches `signal_new_entity` (platform listens; creates entities on demand) and update/delete signals per feature |
| `geo_location.py` | platform: connects the dispatcher listener, adds entities when new ids appear |
| `entity.py` | `Gtfs2TrainsLocationEvent(GeolocationEvent)`: one entity per feature. Owns attribute mapping, `_haversine_km()` for state, delete/update callbacks |
| `config_flow.py` | UI flow: file-vs-URL selector, unique id = filename or URL, `abort_if_unique_id_configured`, first read validates parseability; options flow exposes `remove_stale_entities` |
| `__init__.py` | `async_setup_entry` / `async_update_options` (reload) / `async_unload_entry`; stores manager in `entry.runtime_data` |

### 3.2 Refresh triggers (automation integration)

Three ways an automation can force an immediate refresh:

| Trigger | Scope | Notes |
|---|---|---|
| `gtfs2_trains.reload` service | all entries | no fields |
| `gtfs2_trains.refresh` service | one entry (`entry_id` or `title` field) | raises `HomeAssistantError` if nothing matches |
| `gtfs2_trains_refresh` event | all entries | `hass.bus.fire` / automation trigger |

Services are registered once in `async_setup()` (integration-level, not
per-entry) and resolve managers via `hass.config_entries.async_entries(DOMAIN)`
at call time, so they work after reloads and for entries added later.

### 3.3 Data flow per update

1. Timer fires → `manager.async_update()` → `feed.async_get_features()`.
2. Manager computes `added` / `removed` / `kept` id sets.
3. Added ids → dispatcher signal `gtfs2_trains_new_geo_location_{entry_id}` →
   platform creates entity (entity is created immediately; first state written
   in `async_added_to_hass`).
4. Kept ids → `gtfs2_trains_update_{feature_id}` → entity reschedules
   `async_update` → re-reads feature from manager, updates
   lat/lon/distance/name, writes HA state.
5. Removed ids → `gtfs2_trains_delete_{feature_id}` → entity removes itself
   (only when the `remove_stale_entities` option is on).

### 3.4 Identity & persistence

- Feature identity is the GeoJSON feature's `properties.id` (falling back to
  feature-level `id`, then a synthetic `feature_{idx}`).
- Entity `unique_id` = `{entry_id}_{feature_id}` → entities keep their
  registry entry (entity id, history, areas/devices) across HA restarts and
  feed reloads, provided the feed keeps using the same ids. gtfs2's
  `safe_file_part` naming convention means one train line always maps to one
  file and therefore to a stable id namespace.
- A new feature id appearing mid-session creates a new entity; a disappearing
  id removes it only if the stale-removal option is enabled (default on).

## 4. Attribute contract

For a feature with properties
`{"id", "title", "trip_id", "stop_id", "stop_name", "stop_sequence", ...}`
the entity's state attributes are:

| Attribute | Source / guarantee |
|---|---|
| `state` | distance to home, km, 1 decimal |
| `latitude`, `longitude` | Point geometry; rounded to 6 decimals; also set as HA state attrs by the geo_location component |
| `source` | `"gtfs2_trains"` (set by the component) |
| every GeoJSON property | verbatim, original key names — no renaming, no filtering |
| `geometry_type` | e.g. `"Point"`, `"LineString"` |
| `feature_id` | the identity string used for unique_id |

Non-Point geometries (e.g. the LineString trip shapes gtfs2 can produce)
still get an entity: lat/lon are `None`, state is `None`, and all properties
plus `geometry_type` are still exposed. `coordinates` are deliberately **not**
duplicated into attributes (they'd bloat state for large geometries); the
geometry type tells map cards what to expect.

## 5. Error handling & failure modes

| Failure | Behaviour |
|---|---|
| File missing / unparseable at config time | config flow shows `cannot_read` / `invalid_geojson` error; entry not created |
| File missing / parse error at poll time | manager logs a warning once per cycle at debug/warning level; keeps last-known feature set; entities stay with stale data (deliberate: a transient gtfs2 rewrite should not delete entities) |
| HTTP non-200 / timeout | raises `GeoJsonReadError`; same stale-data behaviour as above |
| Feature id changes between updates | old id removed (if stale removal on), new id creates a new entity |

Known limitation (0.1.0): there is no orphaned-entity cleanup at setup like
`geo_json_events` does — entities from a deleted config entry linger until
manually removed. See §7.

## 6. History & recorder interaction

**The integration cannot delete an entity's history, and must not try to.**

- When a feature disappears from the GeoJSON and `remove_stale_entities` is
  on (default), the entity is removed with `async_remove(force_remove=True)`:
  the *entity registry entry* goes away, but states already recorded by the
  **recorder** integration remain in its database. There is no public HA API
  for one integration to purge another's recorded data, by design.
- Deletion timing: on the next poll after the id disappears (up to
  `scan_interval` later). A missing/unparseable file does *not* trigger
  deletion — the manager keeps the last-known set (§5).
- If the same feature id reappears later, the entity is recreated with the
  same `unique_id`, so HA reuses the entity id; recorded history under that
  entity id persists in the recorder regardless.

What users can do (all recorder-side, no integration changes):

| Goal | Lever |
|---|---|
| Bound history age | `recorder: purge_keep_days: N` (default 10) |
| Record nothing for these entities | `recorder: exclude: domains: [geo_location]` — note: excludes *all* geo_location entities, including other integrations' |
| Purge now | service `recorder.purge` (keep_days), or `recorder.purge_entities` on newer HA to target specific entity ids |

Design rule captured here: layering violations (reaching into recorder
internals from a custom integration) are rejected; history policy belongs to
the recorder configuration, not to gtfs2_trains.

## 7. Testing strategy

No Home Assistant install is required to run the suite:

- `tests/ha_stub.py` registers minimal stub modules for the handful of
  `homeassistant.*` imports the component touches, and loads component modules
  under a synthetic package so relative imports resolve without executing the
  package `__init__.py`. If real HA is installed, the stub steps aside.
  (Same idea as `/tmp/gtfs2/tests/ha_stub.py`.)
- `test_feed.py` — parsing, id keying, synthetic ids, invalid JSON/type.
- `test_manager.py` — add/remove bookkeeping across updates.
- `test_entity.py` — attribute contract, haversine distance sanity.
- `test_real_bnsf.py` — parses the real gtfs2-produced `bnsf_0.json`
  (copied to `fixtures/`): 9 unique Point features (one per train), id
  pattern `BNSF_0_<vehicle>`, properties `id/title/trip_id/route_id/
  direction_id/vehicle_id/vehicle_label` plus a coordinate-array property.

Run: `python3 tests/test_feed.py tests/test_manager.py tests/test_entity.py`
(plain unittest; no pytest needed).

What the stubs deliberately do **not** check: HA API signature drift. Tests
that exercise hass itself want the real thing (see §7).

## 8. Known limitations & roadmap

1. **No orphaned-entity cleanup.** `geo_json_events` removes registry entries
   whose config entry no longer exists; we don't yet. Plan: replicate its
   `remove_orphaned_entities()` in `async_setup_entry`.
2. **Only Point geometries yield a usable state.** LineString/Polygon support
   (state = None) works but entities for non-Point features may be noise for
   map cards. Plan: option to skip non-Point features.
3. **`coordinates` not exposed.** Large LineStrings would bloat state; consider
   a capped preview attribute or an attribute entity for the full geometry.
4. ~~Single scan interval (30 s) for all sources.~~ Done: per-entry
   `scan_interval` option (5–3600 s) in the options flow.
5. **No device grouping yet.** Plan: create/update a device per config entry
   and assign entities to it.
6. **Options flow**: now has `remove_stale_entities` and `scan_interval`
   (§3.2, §6); prefix/suffix filename matching and multi-file glob sources
   are future work.
7. **Translation files**: only `strings.json` (English) exists; gtfs2 ships
   fr/de/es/pt — same pattern can be copied.

## 9. Reference sources

- HA core `geo_json_events`: `/tmp/ha-core/homeassistant/components/geo_json_events/`
  (sparse clone; the pattern for entity lifecycle + config entry)
- gtfs2: `/tmp/gtfs2/custom_components/gtfs2/` — GeoJSON producer.
  Key facts: `DEFAULT_PATH_GEOJSON = "www/gtfs2"`; `safe_file_part()`
  sanitizes ids to `[a-z0-9._-]+`; train-position files written by
  `rt_estimated_positions.create_estimated_vehicle_geojson()` (and route
  shapes by `gtfs_helper.update_route_geojson()`).
- Web fetch of GitHub is unavailable in this environment; all reference
  reading is from the local clones.
