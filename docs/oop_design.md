# How the code is organised (OOP design)

The Python code follows the same style as the humo `base_api` and `media_api` projects:

- every module starts with a docstring and declares `__all__ = (...)`;
- every package re-exports its public classes in `__init__.py`, so you write `from src.structures import Graph`;
- base classes are called `Base...` and live in `base.py`;
- settings live in a `Settings` class (pydantic-settings) with one shared `settings` object;
- fixed names are `StrEnum` constants;
- the code is formatted with Black.

## Folder map

```
main.py                    FastAPI app: loads the map on start-up, mounts /api and the frontend
src/
  core/config.py           Settings + `settings` object (paths, limits; overridable by .env)
  constants/               Algorithm (StrEnum); OpenStreetMap tag tables
  structures/              DATA STRUCTURES: Graph, LinkedQueue
  algorithms/              ALGORITHMS: BaseRouteFinder -> BFS / Dijkstra
  utils/geo_utils.py       haversine distance
  services/                MapLoader, PlaceSearch (autocomplete), Navigator (the facade)
  managers/                BaseManager (singleton, same as humo) + NavigatorManager
  api/                     schemas.py (Pydantic), deps.py (Depends), routes.py (endpoints)
tools/                     download_map.py, build_map.py, components.py (run once to make the map file)
frontend/                  index.html, styles.css, app.js (ES6 classes); Dockerfile + nginx.conf
tests/                     pytest: structures, algorithms, map clean-up, services, API
Dockerfile                 the backend container
docker-compose.yml         `docker compose up --build` runs the backend and frontend containers
```

The two packages that matter most for a data-structures course are `structures/` and `algorithms/`. They don't import anything from the web layer, so they can be used and tested on their own.

## Class diagram

```
                   BaseRouteFinder   (abstract: find_route() is fixed, _search() is abstract)
                    ▲            ▲
          BFSRouteFinder    DijkstraRouteFinder      (_search with a queue / with a dict)

  NavigatorManager(BaseManager) ──has──▶ Navigator ──has──▶ Graph ──has──▶ Node, Edge
                                              └──has──▶ PlaceSearch ──has──▶ list of Places
```

## OOP ideas, and where to point when asked

### 1. Encapsulation
Each class hides its internals behind methods. `Graph` keeps `_nodes` and `_adjacency` private (leading underscore), and other code only calls `add_edge`, `edges_from`, `get_node`. `LinkedQueue` hides its `_head` and `_tail`. Callers only `enqueue` and `dequeue`, so nobody can break the links from outside.

### 2. Inheritance
`BFSRouteFinder` and `DijkstraRouteFinder` inherit from `BaseRouteFinder`. Each one writes only its own `_search()`; timing, rebuilding the path and packing the result are inherited.

### 3. Abstract class + Template Method pattern
`BaseRouteFinder` (an `ABC`) defines `find_route()`, the fixed recipe: start the timer → `self._search()` → rebuild the path → build a `RouteResult`. `_search()` is an `@abstractmethod`, which each algorithm writes differently. You can't create a `BaseRouteFinder` directly, because Python refuses to instantiate a class with abstract methods.

### 4. Polymorphism
`Navigator.route_finders` maps a name to a class:

```python
route_finders = {Algorithm.BFS: BFSRouteFinder, Algorithm.DIJKSTRA: DijkstraRouteFinder}
finder = self.route_finders[algorithm](self.graph)
finder.find_route(start, goal)            # the same call, two different behaviours
```

There is no `if algorithm == "bfs": ... elif ...` chain. Adding a new algorithm means adding one class and one dictionary entry.

### 5. Composition ("has-a")
`Navigator` *has* a `Graph` and a `PlaceSearch`, which *has* the list of `Place`s. Small classes with one job each are combined into a bigger one.

### 6. Facade pattern
The API never touches the graph or the place list directly. It only calls `Navigator.find_route()`, `search_places()`, `nearest_node()` and `compare()`. The Navigator hides how the parts work together.

### 7. Singleton pattern (`managers/`)
`BaseManager` is copied from humo: `__new__` always returns the same instance. `NavigatorManager.get_current_instance()` loads the map **once** and then hands the same `Navigator` to every request.

### 8. Dependency injection
API handlers receive the navigator as an argument (`navigator: NavigatorDep`, i.e. `Depends(get_navigator)`) instead of creating it. The tests replace it with a tiny hand-made city: `app.dependency_overrides[get_navigator] = ...`.

### 9. Value objects (`@dataclass`, `__slots__`)
`RouteResult` is a `@dataclass`: a class that mainly holds data, with computed properties (`found`, `distance_m`, `visited_count`). `Node`, `Edge` and `Place` use `__slots__` to save memory, which matters with 113,000 nodes.

### 10. Enums instead of "magic strings"
`Algorithm.BFS` and `Algorithm.DIJKSTRA` are `StrEnum` members (in `constants/`). A typo becomes an error right away. The API also rejects unknown values automatically (`test_unknown_algorithm_is_rejected`).

## The frontend is organised the same way

`frontend/app.js` uses ES6 classes with one job each:

| Class | Job |
|---|---|
| `ApiClient` | the only place that calls `fetch()` |
| `MapView` | everything Leaflet: tiles, A/B pins, route line, search animation |
| `SearchBox` | one input with autocomplete (debounced; old requests are cancelled) |
| `ResultsPanel` | summary card and the algorithm comparison |
| `App` | holds the state (start, end, algorithm) and connects the others |

All computation happens in Python. The JavaScript only asks and draws.

## Questions you may be asked

**How would you add another algorithm, for example A\*?**
Write a class that inherits from `BaseRouteFinder` and implements `_search()`, add an `Algorithm` member, and add one entry to `Navigator.route_finders`. Nothing else changes: the API, the timing and the path rebuilding are shared.

**Why a singleton for the navigator?**
Loading the map and building the graph takes under half a second and around 180 MB of memory. Doing it per request would be slow and wasteful. The data never changes while the server runs, so one shared instance is safe.

**Is it safe that many requests share one Navigator?**
Yes. After loading, the shared structures are only *read*. Each request creates its own route finder, and all search state (`waiting`, `came_from`, `visited`) lives in local variables of that search.

**Why are `structures/` and `algorithms/` separate?**
A data structure stores data and answers questions about it (`edges_from`, `pop`). An algorithm uses structures to solve a problem (find a route). Keeping them apart lets the same `LinkedQueue` serve both BFS and the component finder.
