from abc import ABC, abstractmethod
from dataclasses import dataclass
from time import perf_counter
from typing import Optional

from ..constants import Algorithm
from ..structures import Edge, Graph, Node

__all__ = ("BaseRouteFinder", "RouteResult")


@dataclass
class RouteResult:
    # the route an algorithm found

    algorithm: Algorithm
    nodes: list[Node]  # the route from start to goal; empty when no route exists
    edges: list[Edge]
    visited: list[int]  # node ids in the order the search explored them
    elapsed_ms: float

    @property
    def found(self) -> bool:
        return bool(self.nodes)

    @property
    def distance_m(self) -> float:
        return sum(edge.length_m for edge in self.edges)

    @property
    def visited_count(self) -> int:
        return len(self.visited)


class BaseRouteFinder(ABC):
    algorithm: Algorithm

    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def find_route(self, start_id: int, goal_id: int) -> RouteResult:

        started = perf_counter()
        came_from, visited = self._search(start_id, goal_id)
        edges = self._rebuild_path(came_from, start_id, goal_id)
        elapsed_ms = (perf_counter() - started) * 1000

        if edges is None:
            return RouteResult(self.algorithm, [], [], visited, elapsed_ms)

        nodes = [self.graph.get_node(start_id)] + [
            self.graph.get_node(edge.target) for edge in edges
        ]
        return RouteResult(self.algorithm, nodes, edges, visited, elapsed_ms)

    @abstractmethod
    def _search(self, start_id: int, goal_id: int) -> tuple[dict[int, Edge], list[int]]:
        # Explore the graph from the start until the goal is reached.

        # Returns (came_from, visited):
        #     came_from[node_id] = the edge the search used to reach node_id
        #     visited            = node ids in the order they were explored
        pass

    @staticmethod
    def _rebuild_path(
        came_from: dict[int, Edge], start_id: int, goal_id: int
    ) -> Optional[list[Edge]]:
        # Follow `came_from` backwards from the goal to the start, then reverse the list.

        # Returns None when the search never reached the goal.

        if goal_id == start_id:
            return []

        if goal_id not in came_from:
            return None

        edges = []
        node_id = goal_id

        while node_id != start_id:
            edge = came_from[node_id]
            edges.append(edge)
            node_id = edge.source

        edges.reverse()
        return edges
