# Tashkent Navigator: a mini GPS & route-finding engine

Data Structures 2 final project. A route planner on the **real road network of Tashkent**: search a place or click the map, and it finds a route with **BFS** or **Dijkstra**, showing on the map how the algorithm searched.

All the logic is Python, and every data structure is written by hand: graph and linked queue. The web page only draws what the Python API returns.

![Screenshot: a Dijkstra route from Chorsu Bazaar to Tashkent Tower, with the nodes it explored](docs/images/screenshot.jpg)

## Features

- Real map: 112,956 road points and 202,977 one-way road pieces from OpenStreetMap
- Search box with autocomplete over 6,460 streets and landmarks
- Click anywhere on the map: the point snaps to the nearest road
- Two algorithms: BFS (fewest road pieces) and Dijkstra (shortest route)
- "Show how the algorithm searches": the explored nodes appear in the order they were visited
- "Compare all": the same trip with both algorithms, showing nodes explored, milliseconds and route length
- Dark and light theme, works on phones

## Data structures and algorithms

Each one has a full explanation in [`docs/`](docs/README.md) (how it works, complexity, and likely questions).

| Data structure | Used for | Code |
|---|---|---|
| Graph (adjacency list) | the road network | `src/structures/graph.py` |
| Queue on a linked list | BFS, connectivity check | `src/structures/linked_queue.py` |

| Algorithm | Used for | Code |
|---|---|---|
| Breadth-First Search | fewest-roads route (to show why road lengths matter) | `src/algorithms/bfs.py` |
| Dijkstra | shortest route | `src/algorithms/dijkstra.py` |
| Largest strongly connected component | cleaning the map once, when it is built, so every point can reach every other | `tools/components.py` |
| Haversine distance, nearest road point | edge lengths, snapping a click to the road | `src/utils/geo_utils.py`, `src/services/navigator.py` |
| Linear search over place names | search-box autocomplete | `src/services/place_search.py` |

Cross-city trip (Chilonzor → Yunusabad): Dijkstra finds the shortest route, 14.65 km, after exploring 73,195 nodes in 252 ms. BFS's route is 15.08 km: it uses fewer road pieces (250 instead of 259) but ignores how long they are.

## Run it

### With Docker (one command)

```bash
docker compose up --build
```

Open **http://localhost:8080**. Press "Try an example trip", or search for two places.
The API's interactive docs are at http://localhost:8080/docs. Stop with `Ctrl+C`, or `docker compose down`.

This builds and starts two containers:

| Container | What runs in it | Built from |
|---|---|---|
| `backend` | the Python FastAPI app with the map: route finding and search | `Dockerfile` |
| `frontend` | nginx: serves the web page and forwards `/api/...` requests to `backend` | `frontend/Dockerfile`, `frontend/nginx.conf` |

The frontend starts only once the backend is healthy, which means it has loaded the map and answers `/api/map`.

### Without Docker

You need Python 3.11 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip install -r requirements.txt
.venv/bin/uvicorn main:app --reload                # Windows: .venv\Scripts\uvicorn main:app --reload
```

Open **http://127.0.0.1:8000**. Here FastAPI serves the web page itself; the API docs are at http://127.0.0.1:8000/docs.

The processed map (`data/tashkent_map.json.gz`, 1.4 MB) is included. The map tiles in the background are loaded from openstreetmap.org, so the page needs internet for them; routing itself works offline.

### Rebuild the map from OpenStreetMap (optional)

```bash
.venv/bin/python -m tools.download_map     # downloads roads + landmarks into data/raw/ (a few minutes)
.venv/bin/python -m tools.build_map        # builds data/tashkent_map.json.gz
```

To use another city, change `OSM_AREA_ID` and `MAP_NAME` in `src/core/config.py`.

## Tests

```bash
.venv/bin/python -m pytest -q
```

There are 31 tests covering:
- every data structure;
- both algorithms on a small hand-made city with known answers, plus Dijkstra and BFS checked against Bellman-Ford on 50 random trips;
- search, the Navigator and the HTTP API.

## API

| Method | Path | What it returns |
|---|---|---|
| GET | `/api/map` | map name, bounds, counts |
| GET | `/api/search?q=chor` | places whose name starts with the text, shortest first |
| GET | `/api/nearest?lat=..&lon=..` | the nearest road point |
| POST | `/api/route` | `{start, end, algorithm, include_visited}` → path, distance, explored nodes |
| POST | `/api/compare` | `{start, end}` → a summary for each algorithm |

## Project structure

```
main.py            FastAPI app (loads the map once, serves /api, and the page when run without Docker)
src/
  structures/      data structures          algorithms/   route finding (BFS, Dijkstra)
  services/        Navigator, search, map loading
  managers/        singleton holding the loaded map
  api/             schemas + endpoints       core/, constants/, utils/
tools/             download, clean and build the map
frontend/          index.html, styles.css, app.js (Leaflet); Dockerfile + nginx.conf for its container
docs/              explanations of every data structure and algorithm
tests/             pytest
Dockerfile         the backend container
docker-compose.yml runs the backend and frontend containers together
```

See [docs/oop_design.md](docs/oop_design.md) for the class design.

## Credits and licences

- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, available under the Open Database Licence (ODbL).
- Map tiles: the OpenStreetMap standard tile layer, used under the [OSMF tile usage policy](https://operations.osmfoundation.org/policies/tiles/).
- [Leaflet](https://leafletjs.com) 1.9.4 (BSD-2-Clause), included in `frontend/vendor/leaflet/`.
