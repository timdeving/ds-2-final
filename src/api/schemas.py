"""Pydantic models: the exact JSON shapes the API accepts and returns."""

from pydantic import BaseModel, Field

from ..algorithms import RouteResult
from ..constants import Algorithm
from ..services import Place

__all__ = (
    "LatLon",
    "MapInfoResponse",
    "PlaceResponse",
    "NearestNodeResponse",
    "RouteRequest",
    "CompareRequest",
    "RouteSummary",
    "RouteResponse",
)


class LatLon(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)

    def as_tuple(self) -> tuple[float, float]:
        return self.lat, self.lon


class MapInfoResponse(BaseModel):
    name: str
    attribution: str
    bounds: list[list[float]]
    center: LatLon
    node_count: int
    edge_count: int
    place_count: int
    max_snap_distance_m: float


class PlaceResponse(BaseModel):
    name: str
    category: str
    lat: float
    lon: float

    @classmethod
    def from_place(cls, place: Place) -> "PlaceResponse":
        return cls(
            name=place.name, category=place.category, lat=place.lat, lon=place.lon
        )


class NearestNodeResponse(BaseModel):
    node_id: int
    lat: float
    lon: float
    distance_m: float


class RouteRequest(BaseModel):
    start: LatLon
    end: LatLon
    algorithm: Algorithm = Algorithm.DIJKSTRA
    # Also send the explored nodes, for the search animation.
    include_visited: bool = False


class CompareRequest(BaseModel):
    start: LatLon
    end: LatLon


class RouteSummary(BaseModel):
    algorithm: Algorithm
    found: bool
    distance_m: float
    visited_count: int
    elapsed_ms: float

    @classmethod
    def summary_fields(cls, result: RouteResult) -> dict:
        return {
            "algorithm": result.algorithm,
            "found": result.found,
            "distance_m": round(result.distance_m, 1),
            "visited_count": result.visited_count,
            "elapsed_ms": round(result.elapsed_ms, 2),
        }

    @classmethod
    def from_result(cls, result: RouteResult) -> "RouteSummary":
        return cls(**cls.summary_fields(result))


class RouteResponse(RouteSummary):
    # [lat, lon] of every node on the route.
    path: list[tuple[float, float]]
    # [lat, lon] of the explored nodes (only when include_visited is true).
    visited: list[tuple[float, float]]

    @classmethod
    def build(
        cls, result: RouteResult, visited: list[tuple[float, float]]
    ) -> "RouteResponse":
        return cls(
            **cls.summary_fields(result),
            path=[(node.lat, node.lon) for node in result.nodes],
            visited=visited,
        )
