"""Project settings.

All paths and tunable numbers live here, so the rest of the code never hard-codes them.
Any value can be overridden with an environment variable of the same name (or a `.env` file).
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ("settings", "BASE_DIR")


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    MAP_NAME: str = "Tashkent"

    # OpenStreetMap area id of the Tashkent city boundary (relation 2216724 + 3_600_000_000).
    OSM_AREA_ID: int = 3602216724

    # The public Overpass server. If it is busy, put a mirror in .env, for example
    # OVERPASS_URL=https://maps.mail.ru/osm/tools/overpass/api/interpreter
    OVERPASS_URL: str = "https://overpass-api.de/api/interpreter"
    OVERPASS_TIMEOUT_SECONDS: int = 300

    RAW_DATA_DIR: Path = BASE_DIR / "data" / "raw"
    MAP_FILE: Path = BASE_DIR / "data" / "tashkent_map.json.gz"
    FRONTEND_DIR: Path = BASE_DIR / "frontend"

    # How many suggestions the search box shows.
    SEARCH_LIMIT: int = 8

    # A clicked point farther than this from every road is rejected ("outside the map").
    MAX_SNAP_DISTANCE_M: float = 1500

    # The "show search" animation draws at most this many explored nodes (keeps the browser fast).
    MAX_VISITED_POINTS: int = 12000


settings = Settings()
