"""HTTP API, using the small hand-made city instead of the real Tashkent map."""

import pytest
from fastapi.testclient import TestClient

from main import app
from src.api.deps import get_navigator


@pytest.fixture
def client(small_navigator):
    app.dependency_overrides[get_navigator] = lambda: small_navigator
    # Not used as a context manager, so the start-up hook (loading the real map) never runs.
    yield TestClient(app)
    app.dependency_overrides.clear()


ROUTE = {"start": {"lat": 41.3, "lon": 69.2}, "end": {"lat": 41.3, "lon": 69.21}}


def test_map_info(client):
    body = client.get("/api/map").json()

    assert body["name"] == "Test city"
    assert body["node_count"] == 7


def test_search(client):
    body = client.get("/api/search", params={"q": "amir"}).json()

    assert body[0]["name"] == "Amir Temur Square"


def test_nearest(client):
    body = client.get("/api/nearest", params={"lat": 41.3101, "lon": 69.2051}).json()

    assert body["node_id"] == 5  # X
    assert body["distance_m"] < 20


def test_route(client):
    response = client.post("/api/route", json={**ROUTE, "include_visited": True})
    body = response.json()

    assert response.status_code == 200
    # Dijkstra is the default algorithm.
    assert body["algorithm"] == "dijkstra"
    assert body["found"] is True
    assert len(body["path"]) == 5
    assert len(body["visited"]) == body["visited_count"]


def test_compare(client):
    body = client.post("/api/compare", json=ROUTE).json()

    assert [result["algorithm"] for result in body] == ["bfs", "dijkstra"]
    bfs, dijkstra = body
    # BFS takes the 2-road detour via X, so its route is longer.
    assert bfs["distance_m"] > dijkstra["distance_m"]


def test_point_outside_the_map(client):
    response = client.post(
        "/api/route", json={**ROUTE, "end": {"lat": 41.6, "lon": 69.6}}
    )

    assert response.status_code == 422
    assert "from the nearest road" in response.json()["detail"]


def test_unknown_algorithm_is_rejected(client):
    assert (
        client.post("/api/route", json={**ROUTE, "algorithm": "teleport"}).status_code
        == 422
    )
