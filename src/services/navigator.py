"""The Navigator is the one object the API talks to (the "Facade" design pattern).

It owns the loaded map and the data structures built from it:
    Graph       -> the roads, searched by BFS or Dijkstra
    PlaceSearch -> autocomplete for the search boxes
"""

from math import ceil, inf
from pathlib import Path

from ..algorithms import (
    BaseRouteFinder,
    BFSRouteFinder,
    DijkstraRouteFinder,
    RouteResult,
)
from ..constants import Algorithm
from ..structures import Node
from ..utils import haversine_m
from .map_loader import CityMap, MapLoader
from .place_search import Place, PlaceSearch

__all__ = ("Navigator", "PointTooFarError")


class PointTooFarError(ValueError):
    pass


class Navigator:

    route_finders: dict[Algorithm, type[BaseRouteFinder]] = {
        Algorithm.BFS: BFSRouteFinder,
        Algorithm.DIJKSTRA: DijkstraRouteFinder,
    }

    def __init__(self, city_map: CityMap, max_snap_distance_m: float = 1500) -> None:
        self.city_map = city_map
        self.graph = city_map.graph
        self.max_snap_distance_m = max_snap_distance_m
        self._place_search = PlaceSearch(city_map.places)

    @classmethod
    def from_file(cls, path: Path, max_snap_distance_m: float = 1500) -> "Navigator":
        return cls(MapLoader(path).load(), max_snap_distance_m)

    def nearest_node(self, lat: float, lon: float) -> tuple[Node, float]:
        """The road point closest to (lat, lon), and how far away it is in metres.

        We simply measure the distance to every node and keep the smallest: O(V).
        """

        nearest = None
        nearest_distance_m = inf

        for node in self.graph.nodes:
            distance_m = haversine_m(lat, lon, node.lat, node.lon)
            if distance_m < nearest_distance_m:
                nearest = node
                nearest_distance_m = distance_m

        return nearest, nearest_distance_m

    def search_places(self, query: str, limit: int) -> list[Place]:
        return self._place_search.search(query, limit)

    def find_route(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        algorithm: Algorithm = Algorithm.DIJKSTRA,
    ) -> RouteResult:

        start_node = self._snap(*start)
        end_node = self._snap(*end)

        finder = self.route_finders[algorithm](self.graph)
        return finder.find_route(start_node.id, end_node.id)

    def compare(
        self, start: tuple[float, float], end: tuple[float, float]
    ) -> list[RouteResult]:
        """Run both algorithms on the same trip, to compare their routes and their work."""
        return [self.find_route(start, end, algorithm) for algorithm in Algorithm]

    def visited_points(
        self, result: RouteResult, limit: int
    ) -> list[tuple[float, float]]:
        """Coordinates of the nodes the search explored, thinned out evenly to at most `limit`."""

        step = max(1, ceil(len(result.visited) / limit))
        nodes = (self.graph.get_node(node_id) for node_id in result.visited[::step])
        return [(node.lat, node.lon) for node in nodes]

    def _snap(self, lat: float, lon: float) -> Node:

        node, distance_m = self.nearest_node(lat, lon)
        if distance_m > self.max_snap_distance_m:
            raise PointTooFarError(
                f"That point is {distance_m / 1000:.1f} km from the nearest road on the map."
            )
        return node
