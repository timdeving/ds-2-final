# How the Tashkent Navigator works

This folder explains every data structure and algorithm in the project. Every file has the same parts:

1. **What it is**, in plain words
2. **Why our GPS needs it**
3. **How it works**, step by step with a small example
4. **Where it is in our code**
5. **Complexity** (time and memory)
6. **Questions you may be asked**, with answers

## Reading order

| # | File | Topic | Code |
|---|------|-------|------|
| 1 | [data_structures/01_graph.md](data_structures/01_graph.md) | Graph (adjacency list) | `src/structures/graph.py` |
| 2 | [data_structures/02_linked_queue.md](data_structures/02_linked_queue.md) | Queue on a linked list | `src/structures/linked_queue.py` |
| 3 | [algorithms/01_bfs.md](algorithms/01_bfs.md) | Breadth-First Search | `src/algorithms/bfs.py` |
| 4 | [algorithms/02_dijkstra.md](algorithms/02_dijkstra.md) | Dijkstra's algorithm | `src/algorithms/dijkstra.py` |
| 5 | [algorithms/03_largest_component.md](algorithms/03_largest_component.md) | Largest strongly connected component (map clean-up) | `tools/components.py` |
| 6 | [algorithms/04_geometry.md](algorithms/04_geometry.md) | Haversine distance, nearest road point | `src/utils/geo_utils.py`, `src/services/navigator.py` |
| 7 | [algorithms/05_place_search.md](algorithms/05_place_search.md) | Place search (autocomplete) | `src/services/place_search.py` |
| 8 | [map_data.md](map_data.md) | Where the Tashkent map comes from | `tools/download_map.py`, `tools/build_map.py` |
| 9 | [oop_design.md](oop_design.md) | How the code is organised (OOP patterns) | all of `src/` |

## The journey of one route request

The user types "chor", picks **Chorsu Bazaar**, then **Tashkent Tower**, and the route appears:

```
 Browser (frontend/app.js)                       Python (src/)
 ─────────────────────────                       ──────────────────────────────────────────────
 types "chor"      ── GET /api/search?q=chor ──▶ PlaceSearch.search("chor")                     [7]
                                                   (check every name, shortest first)
 picks A and B     ── POST /api/route ─────────▶ api/routes.py ─▶ Navigator.find_route()
                                                   1. snap A and B to the nearest road point  [6]
                                                      (check every node with haversine)
                                                   2. pick the algorithm class by name
                                                      BFSRouteFinder        uses LinkedQueue  [3][2]
                                                      DijkstraRouteFinder   uses a dict       [4]
                                                      both walk the Graph                     [1]
                                                   3. rebuild the path from `came_from`
 draws explored    ◀── JSON: path, distance, ─────┘
 nodes + route         explored nodes, stats
```

Before any of this, once:

- `tools/download_map.py` downloads Tashkent's roads and landmarks from OpenStreetMap.
- `tools/build_map.py` builds the graph and keeps only its largest strongly connected component [6]. It then saves `data/tashkent_map.json.gz` ([map_data.md](map_data.md)).
- When the server starts, `NavigatorManager` loads that file **once**. It builds the Graph and the list of places, which takes under half a second.

## The map in numbers

| | |
|---|---|
| Road points (graph nodes) | 112,956 |
| One-way road pieces (graph edges) | 202,977 |
| Average edges leaving a node | 1.8 |
| Searchable places | 6,460 (4,535 streets + 1,925 landmarks) |
| Map file size | 1.4 MB (gzip-compressed JSON) |
| Start-up time (load + build all structures) | ~0.4 s |

## How fast is it? (measured on a MacBook)

| Trip | Algorithm | Route length | Road pieces | Nodes explored | Time |
|---|---|---|---|---|---|
| Chilonzor → Yunusabad | BFS | 15.08 km (longer!) | 250 | 63,441 | 33 ms |
| | Dijkstra | **14.65 km** | 259 | 73,195 | 252 ms |
| Chorsu → Amir Temur Square | BFS | 6.02 km (longer!) | 149 | 22,096 | 10 ms |
| | Dijkstra | **5.70 km** | 242 | 21,241 | 61 ms |

| Operation | How | Time |
|---|---|---|
| Autocomplete "chor" | check all 6,460 names | 0.3 ms |
| Nearest road point to a click | check all 112,956 nodes | 33 ms |

## Check it yourself

```bash
.venv/bin/python -m pytest -q        # 31 tests: every structure, both algorithms, the API
```

`tests/test_algorithms.py` compares Dijkstra and BFS with the Bellman-Ford algorithm on 5 random cities, 10 trips each. Bellman-Ford is slow but simple, so it serves as the reference answer: Dijkstra must find the same shortest distance, and BFS the same smallest number of road pieces.
