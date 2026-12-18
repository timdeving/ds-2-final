"""Shared test helpers: a tiny hand-made "city" whose correct answers we know by heart.

          X                 X is far north: S -> X -> G uses only 2 roads but is ~2.4 km long
         / \
        /   \
       S-A-B-C-G            S -> A -> B -> C -> G uses 4 roads but is only ~840 m long

The road via X is one-way (S -> X -> G); the straight road is two-way.
So: fewest roads (BFS) = via X, shortest (Dijkstra) = straight.
"""

import pytest

from src.services import CityMap, Navigator, Place
from src.structures import Graph
from src.utils import haversine_m

S, A, B, C, G, X, LONELY = range(7)

POINTS = {
    S: (41.3000, 69.2000),
    A: (41.3000, 69.2025),
    B: (41.3000, 69.2050),
    C: (41.3000, 69.2075),
    G: (41.3000, 69.2100),
    X: (41.3100, 69.2050),
    LONELY: (41.3050, 69.2300),  # a node with no roads at all
}

# (from, to, one_way)
ROADS = [
    (S, A, False),
    (A, B, False),
    (B, C, False),
    (C, G, False),
    (S, X, True),
    (X, G, True),
]


def make_graph(points: dict, roads: list) -> Graph:
    graph = Graph()
    for node_id, (lat, lon) in points.items():
        graph.add_node(node_id, lat, lon)
    for a, b, one_way in roads:
        length = haversine_m(*points[a], *points[b])
        graph.add_edge(a, b, length)
        if not one_way:
            graph.add_edge(b, a, length)
    return graph


@pytest.fixture
def small_graph() -> Graph:
    return make_graph(POINTS, ROADS)


@pytest.fixture
def small_navigator(small_graph) -> Navigator:
    places = [
        Place("Amir Temur Square", "Attraction", 41.3000, 69.2050),
        Place("Mahalla Street", "Street", 41.3000, 69.2030),
        Place("North Metro", "Metro station", 41.3100, 69.2050),
    ]
    city_map = CityMap(
        "Test city", "test data", [[41.30, 69.20], [41.31, 69.23]], small_graph, places
    )
    return Navigator(city_map, max_snap_distance_m=1500)
