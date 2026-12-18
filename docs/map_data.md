# Where the Tashkent map comes from

**Code:** `tools/download_map.py` (`MapDownloader`) and `tools/build_map.py` (`MapBuilder`)

## OpenStreetMap

[OpenStreetMap](https://www.openstreetmap.org) (OSM) is a free world map made by volunteers, like Wikipedia for maps. Its data has three kinds of objects:

- **node**: a point with lat/lon (a bend of a road, a bus stop, ...)
- **way**: an ordered list of nodes, such as a road or a building outline
- **tag**: key=value labels on nodes and ways, for example `highway=primary`, `name=Bobur ko'chasi`, `oneway=yes`

License: ODbL. We must credit "© OpenStreetMap contributors", which the website and the README do.

## Step 1: download (`python -m tools.download_map`)

We ask the **Overpass API**, a public read-only OSM database, two questions:

1. **Roads:** every way with a drivable `highway` type inside the official Tashkent city boundary (OSM relation 2216724), plus all the nodes those roads use. Result: 21,890 roads and 114,593 points (18.7 MB of JSON).
2. **Landmarks:** named metro stations, universities, bazaars, parks, hospitals, museums, malls, districts, ... (1,925 kept).

The answers are saved unchanged in `data/raw/`. The public server is sometimes busy: if a download fails, run the command again, or put a mirror in `OVERPASS_URL` (in a `.env` file). One trap: when a query takes too long, Overpass still answers "200 OK", but with no data and a "runtime error" remark. The downloader stops with an error in that case, instead of saving an empty file.

## Step 2: build (`python -m tools.build_map`)

`MapBuilder.build()`:

| Step | What | Why |
|---|---|---|
| 1 | Skip roads marked `access=private/no` | cars may not use them |
| 2 | One-way? `oneway=yes` → forward only, `oneway=-1` → backward only, roundabouts → forward only | so the graph is directed correctly |
| 3 | One edge per pair of neighbouring points (two if two-way), with the haversine length | builds our `Graph` |
| 4 | Keep only the **largest strongly connected component** (98.8% of nodes) | every point must reach every other ([algorithms/03_largest_component.md](algorithms/03_largest_component.md)) |
| 5 | Collect searchable places: each street name (at the middle of its longest piece) + landmarks. A name is the English one when the map has it, otherwise the local one. | for the search-box autocomplete |
| 6 | Re-number the kept nodes 0, 1, 2, ... and save `data/tashkent_map.json.gz` | small file (1.4 MB) that loads in under half a second |

## The map file format

Gzip-compressed JSON. Real first entries of the Tashkent file:

```json
{
  "name": "Tashkent",
  "attribution": "Map data © OpenStreetMap contributors (ODbL)",
  "bounds": [[41.156566, 69.122925], [41.400937, 69.541436]],
  "nodes":  [[41.178838, 69.202238], [41.178761, 69.202103], "..."],
  "edges":  [[0, 1], [0, 178], [1, 0], "..."],
  "places": [["Navruz Street", "Street", 41.213887, 69.187631], "..."]
}
```

- A node's id is its **position** in `nodes`, so ids don't need to be stored.
- An edge is `[source, target]`, one way only. `[0, 1]` and `[1, 0]` together are a two-way street; `[0, 178]` alone is one-way.
- **Edge lengths are not stored.** `MapLoader` computes them from the node coordinates when it loads the file, which keeps the file small.
- A place is `[name, category, lat, lon]`, for example `["Chorsu Bazaar", "Bazaar", 41.326172, 69.236526]`.

## Questions you may be asked

**Can it work for another city?**
Yes. Change `OSM_AREA_ID` and `MAP_NAME` in `src/core/config.py` (or in a `.env` file), then run the two tools again. No routing code depends on Tashkent.

**Is the data up to date?**
It is a snapshot from the day it was downloaded. Run `tools/download_map.py` again to refresh it.

**Why does the search show both "Navoi Street" and "Navoiy Street"?**
Volunteers spelled the name differently on different pieces of the same street, and we use the names exactly as they are in the map data.
