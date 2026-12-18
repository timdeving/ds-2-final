"""Place search and the Navigator facade."""

import pytest

from src.constants import Algorithm
from src.services import Place, PlaceSearch, PointTooFarError
from src.utils import haversine_m

from .conftest import POINTS, X


class TestPlaceSearch:

    @pytest.fixture
    def search(self):
        return PlaceSearch(
            [
                Place("Amir Temur Square", "Attraction", 41.31, 69.27),
                Place("Amir Temur Avenue", "Street", 41.32, 69.28),
                Place("Chorsu Bazaar", "Bazaar", 41.33, 69.23),
            ]
        )

    def test_finds_names_that_start_with_the_text(self, search):
        assert {place.name for place in search.search("amir", 10)} == {
            "Amir Temur Square",
            "Amir Temur Avenue",
        }
        assert [place.name for place in search.search("chor", 10)] == ["Chorsu Bazaar"]

    def test_only_the_start_of_the_name_matches(self, search):
        assert search.search("temur", 10) == []

    def test_case_and_outer_spaces_do_not_matter(self, search):
        assert [place.name for place in search.search("  AMIR temur sq ", 10)] == [
            "Amir Temur Square"
        ]

    def test_empty_query(self, search):
        assert search.search("   ", 10) == []

    def test_shortest_names_come_first_and_limit_is_kept(self):
        search = PlaceSearch(
            [
                Place("Chorsu Gold Center", "Shop", 41.33, 69.23),
                Place("Chorsu", "Metro", 41.32, 69.23),
                Place("Chorsu Bazaar", "Bazaar", 41.33, 69.23),
            ]
        )

        assert [place.name for place in search.search("chor", 10)] == [
            "Chorsu",
            "Chorsu Bazaar",
            "Chorsu Gold Center",
        ]
        assert [place.name for place in search.search("chor", 2)] == [
            "Chorsu",
            "Chorsu Bazaar",
        ]


class TestNavigator:

    def test_nearest_node_checks_every_node(self, small_navigator):
        node, distance_m = small_navigator.nearest_node(41.3101, 69.2051)

        assert node.id == X
        assert distance_m == pytest.approx(haversine_m(41.3101, 69.2051, *POINTS[X]))

    def test_route_between_two_clicked_points(self, small_navigator):
        # Clicks a few metres away from S and G get snapped to the nearest road nodes.
        result = small_navigator.find_route(
            (41.30003, 69.20001), (41.29998, 69.20998), Algorithm.DIJKSTRA
        )

        assert result.found
        assert result.distance_m == pytest.approx(838, abs=5)

    def test_point_far_from_every_road_is_rejected(self, small_navigator):
        with pytest.raises(PointTooFarError):
            small_navigator.find_route((41.30, 69.20), (41.50, 69.50))

    def test_compare_runs_both_algorithms(self, small_navigator):
        results = small_navigator.compare((41.30, 69.20), (41.30, 69.21))

        assert [result.algorithm for result in results] == list(Algorithm)
        assert all(result.found for result in results)

    def test_visited_points_are_thinned_out(self, small_navigator):
        result = small_navigator.find_route(
            (41.30, 69.20), (41.30, 69.21), Algorithm.DIJKSTRA
        )

        assert len(small_navigator.visited_points(result, limit=2)) <= 2
        assert (
            len(small_navigator.visited_points(result, limit=1000))
            == result.visited_count
        )

    def test_search_places(self, small_navigator):
        assert small_navigator.search_places("amir", 5)[0].name == "Amir Temur Square"
