"""HTTP endpoints. They stay thin: read the request, ask the Navigator, return a schema."""

from fastapi import APIRouter, HTTPException, Query

from ..core import settings
from ..services import PointTooFarError
from .deps import NavigatorDep
from .schemas import (
    CompareRequest,
    LatLon,
    MapInfoResponse,
    NearestNodeResponse,
    PlaceResponse,
    RouteRequest,
    RouteResponse,
    RouteSummary,
)

__all__ = ("router",)


router = APIRouter()


@router.get("/map", response_model=MapInfoResponse)
def map_info(navigator: NavigatorDep):
    city_map = navigator.city_map
    lat, lon = city_map.center
    return MapInfoResponse(
        name=city_map.name,
        attribution=city_map.attribution,
        bounds=city_map.bounds,
        center=LatLon(lat=lat, lon=lon),
        node_count=navigator.graph.node_count,
        edge_count=navigator.graph.edge_count,
        place_count=len(city_map.places),
        max_snap_distance_m=navigator.max_snap_distance_m,
    )


@router.get("/search", response_model=list[PlaceResponse])
def search_places(
    navigator: NavigatorDep,
    q: str = Query(min_length=1, max_length=100),
    limit: int = Query(settings.SEARCH_LIMIT, ge=1, le=20),
):
    return [
        PlaceResponse.from_place(place) for place in navigator.search_places(q, limit)
    ]


@router.get("/nearest", response_model=NearestNodeResponse)
def nearest_node(
    navigator: NavigatorDep,
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
):
    node, distance_m = navigator.nearest_node(lat, lon)
    return NearestNodeResponse(
        node_id=node.id, lat=node.lat, lon=node.lon, distance_m=round(distance_m, 1)
    )


@router.post("/route", response_model=RouteResponse)
def find_route(request: RouteRequest, navigator: NavigatorDep):

    try:
        result = navigator.find_route(
            request.start.as_tuple(), request.end.as_tuple(), request.algorithm
        )
    except PointTooFarError as error:
        raise HTTPException(status_code=422, detail=str(error))

    visited = (
        navigator.visited_points(result, settings.MAX_VISITED_POINTS)
        if request.include_visited
        else []
    )
    return RouteResponse.build(result, visited)


@router.post("/compare", response_model=list[RouteSummary])
def compare_algorithms(request: CompareRequest, navigator: NavigatorDep):

    try:
        results = navigator.compare(request.start.as_tuple(), request.end.as_tuple())
    except PointTooFarError as error:
        raise HTTPException(status_code=422, detail=str(error))

    return [RouteSummary.from_result(result) for result in results]
