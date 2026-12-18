# Geometry: distance on the Earth and the nearest road point

**Code:** `src/utils/geo_utils.py`, function `haversine_m`, and `Navigator.nearest_node` in `src/services/navigator.py`

Map points are **latitude/longitude**: angles on a sphere, not x/y on paper. We need one formula that turns two such points into metres. We use it in two places:

| Where | Question |
|---|---|
| `MapLoader` | how long is each road piece (edge)? |
| `Navigator.nearest_node` | which road point is closest to where the user clicked? |

## Haversine distance

The great-circle ("as the crow flies") distance between two points on a sphere with radius R = 6,371 km:

```
a = sin²(Δφ/2) + cos φ₁ · cos φ₂ · sin²(Δλ/2)        φ = latitude, λ = longitude (in radians)
d = 2R · asin(√a)
```

**Why not Pythagoras on the degrees?**
At Tashkent's latitude (41.3°), one degree of longitude is about 84 km, but one degree of latitude is about 111 km. Plain √(Δlat² + Δlon²) on degrees would get distances wrong depending on the direction.

## The nearest road point

A click (or a searched place) is almost never exactly on a road point. Before routing, `Navigator` **snaps** the start and the end to the closest node of the graph.

We do the simplest thing: **measure the distance to every node and keep the smallest** (a linear scan).

```python
nearest = None
nearest_distance_m = inf

for node in self.graph.nodes:
    distance_m = haversine_m(lat, lon, node.lat, node.lon)
    if distance_m < nearest_distance_m:
        nearest = node
        nearest_distance_m = distance_m
```

If even the nearest node is more than 1.5 km away (`MAX_SNAP_DISTANCE_M` in the settings), the point is outside the map, and the API answers with an error instead of a route.

Measured on Tashkent: **33 ms** per click for 112,956 nodes. That feels instant.

## Complexity

- `haversine_m`: **O(1)**, a few sin/cos/sqrt operations.
- `nearest_node`: **O(V)**, one haversine per node.

## Questions you may be asked

**How accurate is haversine?**
It treats the Earth as a perfect sphere. The real Earth is slightly flattened, so the error is up to about 0.5%. That's fine for a city GPS.

**Checking all 113,000 nodes on every click: isn't that slow?**
It takes about 33 ms, once per click (and twice per route, for A and B). A spatial data structure such as a **k-d tree** would answer in well under a millisecond, but it is extra code this app doesn't need. If the server had to answer thousands of clicks per second, that is what we would add.

**Why snap to a node and not to the nearest point on a road?**
Our algorithms start and end at nodes, and road points are close together, so the nearest node is close enough. The page draws a dashed line from each pin to the road.
