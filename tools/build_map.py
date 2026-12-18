"""Turn the raw OpenStreetMap download into our own compact map file.

Steps:
  1. read every road (OSM "way") and the points (OSM "nodes") it passes through
  2. skip roads cars may not use and work out which roads are one-way
  3. add an edge for each pair of neighbouring points to our Graph (two edges for two-way streets)
  4. keep only the largest strongly connected component (tools/components.py), so every point
     can reach every other point
  5. collect searchable places: named streets + landmarks (metro stations, universities, parks, ...)
  6. save everything to data/tashkent_map.json.gz

Run from the project root (after tools/download_map.py):  python -m tools.build_map
"""

import gzip
import json
import logging
from pathlib import Path

from src.constants.osm import (
    NO_ACCESS_VALUES,
    ONEWAY_BACKWARD_VALUES,
    ONEWAY_FORWARD_VALUES,
    PLACE_CATEGORIES,
)
from src.core import settings
from src.structures import Graph
from src.utils import haversine_m

from .components import StrongComponentFinder

__all__ = ("MapBuilder",)

logger = logging.getLogger(__name__)


class MapBuilder:

    attribution: str = "Map data © OpenStreetMap contributors (ODbL)"

    def __init__(self, raw_dir: Path, output_file: Path, map_name: str) -> None:
        self._raw_dir = raw_dir
        self._output_file = output_file
        self._map_name = map_name

    def build(self) -> None:

        roads = self._read_elements("roads.json")
        graph, streets = self._build_graph(roads)
        logger.info(
            "Road graph: %d nodes, %d edges", graph.node_count, graph.edge_count
        )

        keep = StrongComponentFinder(graph).largest_component()
        logger.info(
            "Largest strongly connected component: %d of %d nodes (%.1f%%)",
            len(keep),
            graph.node_count,
            100 * len(keep) / graph.node_count,
        )

        places = streets + self._landmarks(self._read_elements("places.json"))
        self._save(graph, keep, places)

    # ---------------------------------------------------------------- reading

    def _read_elements(self, file_name: str) -> list[dict]:
        path = self._raw_dir / file_name
        if not path.exists():
            raise FileNotFoundError(
                f"{path} is missing. Run `python -m tools.download_map` first."
            )
        return json.loads(path.read_text(encoding="utf-8"))["elements"]

    # ---------------------------------------------------------------- roads

    def _build_graph(self, elements: list[dict]) -> tuple[Graph, list[list]]:

        points = {
            element["id"]: (element["lat"], element["lon"])
            for element in elements
            if element["type"] == "node"
        }

        graph = Graph()
        # street name -> node ids of its longest road piece
        longest_piece: dict[str, list[int]] = {}

        for road in elements:
            if road["type"] != "way" or not self._is_drivable(road["tags"]):
                continue

            node_ids = [node_id for node_id in road["nodes"] if node_id in points]
            direction = self._oneway_direction(road["tags"])

            for node_id in node_ids:
                if node_id not in graph:
                    graph.add_node(node_id, *points[node_id])

            for a, b in zip(node_ids, node_ids[1:]):
                if a == b:
                    continue
                length = haversine_m(*points[a], *points[b])
                if direction >= 0:
                    graph.add_edge(a, b, length)
                if direction <= 0:
                    graph.add_edge(b, a, length)

            street = self._display_name(road["tags"])
            if street and len(node_ids) > len(longest_piece.get(street, [])):
                longest_piece[street] = node_ids

        # One search entry per street name, in the middle of its longest piece.
        streets = []
        for street, node_ids in longest_piece.items():
            lat, lon = points[node_ids[len(node_ids) // 2]]
            streets.append([street, "Street", lat, lon])

        return graph, streets

    @staticmethod
    def _is_drivable(tags: dict) -> bool:
        return not any(
            tags.get(key) in NO_ACCESS_VALUES
            for key in ("access", "motor_vehicle", "motorcar")
        )

    @staticmethod
    def _oneway_direction(tags: dict) -> int:
        """1 = only forward (along the way's point order), -1 = only backward, 0 = both directions."""

        oneway = tags.get("oneway", "")
        if oneway in ONEWAY_FORWARD_VALUES:
            return 1
        if oneway in ONEWAY_BACKWARD_VALUES:
            return -1
        # In OSM a roundabout is one-way unless it says otherwise.
        if tags.get("junction") in ("roundabout", "circular") and oneway != "no":
            return 1
        return 0

    # ---------------------------------------------------------------- places

    def _landmarks(self, elements: list[dict]) -> list[list]:

        landmarks = []
        seen: set[tuple[str, str]] = set()

        for element in elements:
            tags = element.get("tags", {})
            name = self._display_name(tags)
            category = self._category(tags)
            point = self._point(element)

            if (
                not name
                or category is None
                or point is None
                or (name, category) in seen
            ):
                continue

            seen.add((name, category))
            landmarks.append([name, category, point[0], point[1]])

        logger.info("Landmarks: %d", len(landmarks))
        return landmarks

    @staticmethod
    def _point(element: dict) -> tuple[float, float] | None:
        """A node has its own lat/lon; a way or relation (a park, a campus) has a `center`."""

        if "lat" in element:
            return element["lat"], element["lon"]

        center = element.get("center")
        if center:
            return center["lat"], center["lon"]

        return None

    @staticmethod
    def _category(tags: dict) -> str | None:
        for (key, value), label in PLACE_CATEGORIES.items():
            if tags.get(key) == value:
                return label
        return None

    @staticmethod
    def _display_name(tags: dict) -> str:
        """The English name when the map has one, otherwise the local name."""
        return (tags.get("name:en") or tags.get("name") or "").strip()

    # ---------------------------------------------------------------- saving

    def _save(self, graph: Graph, keep: set[int], places: list[list]) -> None:

        # Give the kept nodes new small ids 0, 1, 2, ... (their position in the "nodes" list).
        new_id: dict[int, int] = {}
        nodes = []
        for node in graph.nodes:
            if node.id in keep:
                new_id[node.id] = len(nodes)
                nodes.append([round(node.lat, 6), round(node.lon, 6)])

        edges = []
        for node_id in new_id:
            for edge in graph.edges_from(node_id):
                if edge.target in keep:
                    edges.append([new_id[edge.source], new_id[edge.target]])

        lats = [lat for lat, _ in nodes]
        lons = [lon for _, lon in nodes]

        data = {
            "name": self._map_name,
            "attribution": self.attribution,
            "bounds": [[min(lats), min(lons)], [max(lats), max(lons)]],
            "nodes": nodes,
            "edges": edges,
            "places": [
                [name, category, round(lat, 6), round(lon, 6)]
                for name, category, lat, lon in places
            ],
        }

        self._output_file.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(self._output_file, "wt", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, separators=(",", ":"))

        logger.info(
            "Saved %s: %d nodes, %d edges, %d places (%.1f MB)",
            self._output_file,
            len(nodes),
            len(edges),
            len(places),
            self._output_file.stat().st_size / 1e6,
        )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    MapBuilder(settings.RAW_DATA_DIR, settings.MAP_FILE, settings.MAP_NAME).build()
