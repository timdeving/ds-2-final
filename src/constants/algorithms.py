"""Names of the route-finding algorithms."""

from enum import StrEnum

__all__ = ("Algorithm",)


class Algorithm(StrEnum):
    BFS = "bfs"
    DIJKSTRA = "dijkstra"
