"""Reads our map file (made by tools/build_map.py) and creates the Graph and the list of Places.

File format (gzip-compressed JSON):
    nodes:  [[lat, lon], ...]                  node id = position in this list
    edges:  [[source, target], ...]            one-way road pieces, as node ids
    places: [[name, category, lat, lon], ...]

Edge lengths are not stored: we compute them here from the node coordinates with the
haversine formula. That keeps the file small.
"""

import gzip
import json
from pathlib import Path

from ..structures import Graph
from ..utils import haversine_m
from .place_search import Place

__all__ = ("CityMap", "MapLoader")


class CityMap:
    """Everything loaded from the map file."""

    def __init__(
        self,
        name: str,
        attribution: str,
        bounds: list[list[float]],
        graph: Graph,
        places: list[Place],
    ) -> None:
        self.name = name
        self.attribution = attribution
        self.bounds = bounds  # [[south, west], [north, east]]
        self.graph = graph
        self.places = places

    @property
    def center(self) -> tuple[float, float]:
        (south, west), (north, east) = self.bounds
        return (south + north) / 2, (west + east) / 2


class MapLoader:

    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> CityMap:

        if not self._path.exists():
            raise FileNotFoundError(
                f"Map file {self._path} not found. Run `python -m tools.download_map` and `python -m tools.build_map`."
            )

        with gzip.open(self._path, "rt", encoding="utf-8") as file:
            data = json.load(file)

        return CityMap(
            name=data["name"],
            attribution=data["attribution"],
            bounds=data["bounds"],
            graph=self._build_graph(data),
            places=[Place(*row) for row in data["places"]],
        )

    @staticmethod
    def _build_graph(data: dict) -> Graph:

        graph = Graph()

        for node_id, (lat, lon) in enumerate(data["nodes"]):
            graph.add_node(node_id, lat, lon)

        for source_id, target_id in data["edges"]:
            source = graph.get_node(source_id)
            target = graph.get_node(target_id)
            length_m = haversine_m(source.lat, source.lon, target.lat, target.lon)
            graph.add_edge(source_id, target_id, length_m)

        return graph
