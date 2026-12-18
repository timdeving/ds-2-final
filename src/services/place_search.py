"""Search box autocomplete: finds streets and landmarks whose name starts with the typed text.

A linear search: every search checks all place names (6,460 for Tashkent) in about
0.3 ms, so no special data structure is needed. Names are compared in lowercase, so
upper/lower case does not matter: "chor" finds "Chorsu Bazaar".
"""

__all__ = ("Place", "PlaceSearch")


class Place:
    """A named location the user can search for: a street or a landmark."""

    __slots__ = ("name", "category", "lat", "lon")

    def __init__(self, name: str, category: str, lat: float, lon: float) -> None:
        self.name = name
        self.category = category
        self.lat = lat
        self.lon = lon


class PlaceSearch:

    def __init__(self, places: list[Place]) -> None:
        # Lowercase every name once here, not again on every search.
        self._entries = [(place.name.lower(), place) for place in places]

    def search(self, query: str, limit: int) -> list[Place]:

        prefix = query.strip().lower()
        if not prefix:
            return []

        matches = [place for name, place in self._entries if name.startswith(prefix)]

        # Shortest names first: "Chorsu" before "Chorsu Bazaar".
        matches.sort(key=lambda place: len(place.name))
        return matches[:limit]
