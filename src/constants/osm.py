"""OpenStreetMap tag values used when we turn raw map data into our road graph.

OSM describes every road with a `highway=<type>` tag. We keep only roads a car can drive on.
"""

__all__ = (
    "DRIVABLE_ROAD_TYPES",
    "ONEWAY_FORWARD_VALUES",
    "ONEWAY_BACKWARD_VALUES",
    "NO_ACCESS_VALUES",
    "PLACE_CATEGORIES",
)


DRIVABLE_ROAD_TYPES = (
    "motorway",
    "motorway_link",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
    "unclassified",
    "residential",
    "living_street",
)

ONEWAY_FORWARD_VALUES = ("yes", "true", "1")
ONEWAY_BACKWARD_VALUES = ("-1", "reverse")
NO_ACCESS_VALUES = ("no", "private")

# (OSM key, OSM value) -> category label shown in the search box.
PLACE_CATEGORIES = {
    ("station", "subway"): "Metro station",
    ("railway", "station"): "Railway station",
    ("aeroway", "aerodrome"): "Airport",
    ("amenity", "university"): "University",
    ("amenity", "college"): "College",
    ("amenity", "hospital"): "Hospital",
    ("amenity", "marketplace"): "Bazaar",
    ("amenity", "theatre"): "Theatre",
    ("amenity", "cinema"): "Cinema",
    ("amenity", "library"): "Library",
    ("amenity", "bus_station"): "Bus station",
    ("amenity", "place_of_worship"): "Place of worship",
    ("amenity", "embassy"): "Embassy",
    ("tourism", "attraction"): "Attraction",
    ("tourism", "museum"): "Museum",
    ("tourism", "hotel"): "Hotel",
    ("tourism", "zoo"): "Zoo",
    ("tourism", "theme_park"): "Theme park",
    ("leisure", "park"): "Park",
    ("leisure", "stadium"): "Stadium",
    ("leisure", "water_park"): "Water park",
    ("shop", "mall"): "Shopping mall",
    ("historic", "monument"): "Monument",
    ("place", "suburb"): "District",
    ("place", "quarter"): "Neighbourhood",
    ("place", "neighbourhood"): "Neighbourhood",
}
