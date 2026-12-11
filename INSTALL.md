# Installing gtfs2_trains in Home Assistant

The integration lives in `custom_components/gtfs2_trains/`. Pick either method.

## Option A — HACS (recommended)

1. In HA: **Settings → Devices & Services → ⋮ → Custom repositories**.
2. Add `https://github.com/timoteoinvierno/ha-gtfs-geojson-entities` as a repository of type
   **Integration**, then install **GTFS2 Train Positions**.
3. Restart Home Assistant.

> Until this repository is published on GitHub under that name, use Option B
> or add your own fork's URL here.

## Option B — Manual copy

1. Copy the integration folder into your HA config directory:

   ```bash
   # on the HA machine, from a clone of this repo:
   cp -r custom_components/gtfs2_trains /config/custom_components/
   ```

   Result: `/config/custom_components/gtfs2_trains/manifest.json` exists.
2. Restart Home Assistant (Settings → System → Restart, or
   `ha core restart`). A reload of automations is **not** sufficient — new
   integrations require a full restart.

## Verify the installation

1. **Settings → Devices & Services → Add Integration**, search for
   **"GTFS2 Train Positions"** (`gtfs2_trains`).
2. If it does not appear, check the HA log (`logger.default: debug` for
   `custom_components`) for an import error, and confirm the path from
   Option B step 1 — the folder must contain `manifest.json` directly, not a
   nested `custom_components/custom_components/...`.

## Configure a source

1. Add the integration and choose the source:
   - **file** — path relative to the HA config dir, e.g.
     `www/gtfs2/bnsf_0.json` (the train-position files written by gtfs2), or
   - **url** — any http(s) URL serving a GeoJSON `FeatureCollection`
     (e.g. `/local/gtfs2/bnsf_0.json`).
2. The flow validates the data on entry: a file that cannot be read or is not
   a FeatureCollection is rejected with an error instead of creating an empty
   entry.
3. One `geo_location` entity appears per GeoJSON Feature, refreshed every
   30 seconds. New ids are added automatically; stale ones are removed unless
   you disable **remove_stale_entities** in the entry's options.

## Using with gtfs2

If the [gtfs2 integration](https://github.com/vingerha/gtfs2) runs on the
same HA instance it writes train-position files to `www/gtfs2/`
automatically; point the file source at them, or the URL source at
`/local/gtfs2/<file>.json`. See `fixtures/bnsf_0.json` in this repo for the
expected shape (one Feature per train, with `vehicle_id`, `vehicle_label`,
`trip_id`, `route_id`, `direction_id` properties).

## Updating

Replace the `custom_components/gtfs2_trains/` folder with the new version and
restart Home Assistant. Entity unique ids are stable across updates as long as
the GeoJSON feature ids are unchanged.

## Uninstalling

1. Remove the config entry: **Settings → Devices & Services → gtfs2_trains →
   ⋮ → Delete**.
2. Delete the folder (`/config/custom_components/gtfs2_trains`) and restart.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Integration not listed after restart | Folder copied to the wrong level — `manifest.json` must be directly inside `/config/custom_components/gtfs2_trains/`; restart required |
| `cannot_read` in the config flow | File path wrong, permissions, or not valid JSON; test with `python3 -m json.tool` |
| Entities appear then vanish | The feed's feature ids changed between updates; disable **remove_stale_entities** in entry options if transient |
| `state` is `unknown` | Feature has a non-Point geometry (e.g. LineString); attributes still carry all properties |
