"""Download the Tashkent road network and named places from OpenStreetMap.

We ask the public Overpass API (a read-only OpenStreetMap database) for:
  1. every drivable road inside the Tashkent city boundary, plus the points those roads are made of;
  2. well-known named places (metro stations, universities, parks, ...) for the search box.

The answers are saved unchanged to `data/raw/`. `tools/build_map.py` then turns them into our own map file.
The public server is sometimes busy: if a download fails, just run the command again.

Run from the project root:  python -m tools.download_map
Map data © OpenStreetMap contributors, available under the Open Database Licence (ODbL).
"""

import json
import logging
import urllib.parse
import urllib.request
from pathlib import Path

from src.constants.osm import DRIVABLE_ROAD_TYPES, PLACE_CATEGORIES
from src.core import settings

__all__ = ("MapDownloader",)

logger = logging.getLogger(__name__)


class MapDownloader:
    """Builds the two queries for our city, sends them to Overpass and saves the answers."""

    user_agent: str = "mini-gps-route-engine/0.1"

    def __init__(
        self, url: str, area_id: int, raw_dir: Path, timeout_seconds: int
    ) -> None:
        self._url = url
        self._area_id = area_id
        self._raw_dir = raw_dir
        self._timeout_seconds = timeout_seconds

    def download(self) -> None:

        self._raw_dir.mkdir(parents=True, exist_ok=True)

        roads = self._fetch_and_save("roads.json", self.roads_query())
        bbox = self._bounding_box(roads)
        self._fetch_and_save("places.json", self.places_query(bbox))

    def roads_query(self) -> str:
        road_types = "|".join(DRIVABLE_ROAD_TYPES)
        # Roads inside the official city boundary. `(._;>;)` also returns the points every road is made of.
        return (
            self._header()
            + f"area(id:{self._area_id})->.city;\n"
            + f'way(area.city)["highway"~"^({road_types})$"];\n(._;>;);\nout body qt;'
        )

    def places_query(self, bbox: tuple[float, float, float, float]) -> str:
        """Landmarks inside the box (south, west, north, east) around our roads.

        A box is much faster for the server than the exact city boundary, and one question
        per OSM key (e.g. amenity=university|hospital|...) is faster than one per value.
        """

        values_by_key: dict[str, list[str]] = {}
        for key, value in PLACE_CATEGORIES:
            values_by_key.setdefault(key, []).append(value)

        box = ",".join(f"{coordinate:.5f}" for coordinate in bbox)
        lines = [
            f'  nwr["name"]["{key}"~"^({"|".join(values)})$"]({box});'
            for key, values in values_by_key.items()
        ]
        # `out center` gives one point even for places drawn as areas (parks, campuses).
        return self._header() + "(\n" + "\n".join(lines) + "\n);\nout tags center qt;"

    def _header(self) -> str:
        return f"[out:json][timeout:{self._timeout_seconds}];\n"

    def _fetch_and_save(self, file_name: str, query: str) -> dict:

        logger.info("Downloading %s (this can take a few minutes) ...", file_name)

        body = urllib.parse.urlencode({"data": query}).encode()
        request = urllib.request.Request(
            self._url, data=body, headers={"User-Agent": self.user_agent}
        )
        with urllib.request.urlopen(
            request, timeout=self._timeout_seconds + 60
        ) as response:
            data = json.loads(response.read())

        # When a query is too slow, Overpass still answers "200 OK", with no elements
        # and a "runtime error" remark. Stop, instead of saving an empty file.
        if "runtime error" in data.get("remark", ""):
            raise RuntimeError(f"Overpass gave up ({data['remark']}). Run it again.")

        path = self._raw_dir / file_name
        path.write_text(json.dumps(data), encoding="utf-8")
        logger.info("Saved %s (%.1f MB)", path, path.stat().st_size / 1e6)
        return data

    @staticmethod
    def _bounding_box(roads: dict) -> tuple[float, float, float, float]:
        points = [element for element in roads["elements"] if element["type"] == "node"]
        lats = [point["lat"] for point in points]
        lons = [point["lon"] for point in points]
        return min(lats), min(lons), max(lats), max(lons)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    MapDownloader(
        settings.OVERPASS_URL,
        settings.OSM_AREA_ID,
        settings.RAW_DATA_DIR,
        settings.OVERPASS_TIMEOUT_SECONDS,
    ).download()
