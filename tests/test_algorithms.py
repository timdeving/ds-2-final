"""Route-finding algorithms on the hand-made city (see conftest.py) and on random graphs."""

import random
from math import inf

import pytest

from src.algorithms import BFSRouteFinder, DijkstraRouteFinder
from src.utils import haversine_m

from .conftest import LONELY, POINTS, A, B, C, G, S, X, make_graph


def path_ids(result):
    return [node.id for node in result.nodes]


class TestOnTheSmallCity:

    def test_bfs_takes_the_fewest_roads(self, small_graph):
        assert path_ids(BFSRouteFinder(small_graph).find_route(S, G)) == [S, X, G]

    def test_dijkstra_takes_the_shortest_route(self, small_graph):
        result = DijkstraRouteFinder(small_graph).find_route(S, G)

        assert path_ids(result) == [S, A, B, C, G]
        assert result.distance_m == pytest.approx(haversine_m(*POINTS[S], *POINTS[G]))

    def test_one_way_streets_are_respected(self, small_graph):
        # The road via X is one-way S -> X -> G. Going back, BFS would love its
        # 2 roads, but it must take the 4 roads of the two-way street.
        assert path_ids(BFSRouteFinder(small_graph).find_route(G, S)) == [
            G,
            C,
            B,
            A,
            S,
        ]

    def test_unreachable_goal(self, small_graph):
        for finder_class in (BFSRouteFinder, DijkstraRouteFinder):
            result = finder_class(small_graph).find_route(S, LONELY)
            assert not result.found
            assert result.edges == []

    def test_start_equals_goal(self, small_graph):
        result = DijkstraRouteFinder(small_graph).find_route(B, B)

        assert result.found
        assert path_ids(result) == [B]
        assert result.distance_m == 0


def random_city(seed: int, size: int = 150):
    """Random points in a 5 x 5 km square; each point linked to its 4 nearest neighbours.
    Roads are 0-50% longer than the straight line (streets are rarely perfectly straight).
    """

    rng = random.Random(seed)
    points = {
        index: (41.28 + rng.uniform(0, 0.045), 69.22 + rng.uniform(0, 0.06))
        for index in range(size)
    }

    graph = make_graph(points, [])
    for a, point in points.items():
        nearest = sorted(points, key=lambda b: haversine_m(*point, *points[b]))[1:5]
        for b in nearest:
            length = haversine_m(*point, *points[b]) * rng.uniform(1.0, 1.5)
            graph.add_edge(a, b, length)
            # 20% of the roads are one-way.
            if rng.random() >= 0.2:
                graph.add_edge(b, a, length)
    return graph


def bellman_ford(graph, start, weight):
    """Slow but simple reference answer: relax every edge again and again (V - 1 rounds).

    `weight(edge)` is the cost of one edge: its length, or 1 to count road pieces.
    """

    cost = {node.id: inf for node in graph.nodes}
    cost[start] = 0.0
    edges = [edge for node in graph.nodes for edge in graph.edges_from(node.id)]

    for _ in range(graph.node_count - 1):
        changed = False
        for edge in edges:
            if cost[edge.source] + weight(edge) < cost[edge.target]:
                cost[edge.target] = cost[edge.source] + weight(edge)
                changed = True
        if not changed:
            break

    return cost


def test_dijkstra_and_bfs_agree_with_bellman_ford_on_random_cities():

    for seed in range(5):
        graph = random_city(seed)
        rng = random.Random(seed)

        for _ in range(10):
            start = rng.randrange(graph.node_count)
            goal = rng.randrange(graph.node_count)
            shortest_m = bellman_ford(graph, start, lambda edge: edge.length_m)[goal]
            fewest_pieces = bellman_ford(graph, start, lambda edge: 1)[goal]

            dijkstra = DijkstraRouteFinder(graph).find_route(start, goal)
            bfs = BFSRouteFinder(graph).find_route(start, goal)

            if shortest_m == inf:
                assert not dijkstra.found and not bfs.found
                continue

            # Dijkstra finds the shortest route; BFS the route with the fewest pieces.
            assert dijkstra.distance_m == pytest.approx(shortest_m)
            assert len(bfs.edges) == fewest_pieces
            # BFS ignores road lengths, so its route can only be longer.
            assert bfs.distance_m >= shortest_m - 1e-6
