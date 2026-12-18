from math import inf

from ..constants import Algorithm
from ..structures import Edge
from .base import BaseRouteFinder

__all__ = ("DijkstraRouteFinder",)


class DijkstraRouteFinder(BaseRouteFinder):
    algorithm = Algorithm.DIJKSTRA

    def _search(self, start_id: int, goal_id: int) -> tuple[dict[int, Edge], list[int]]:

        # Shortest known distance (metres) from the start to each node.
        distance_so_far: dict[int, float] = {start_id: 0.0}
        came_from: dict[int, Edge] = {}
        visited: list[int] = []

        # Nodes we have reached but not settled yet: {node id: distance}.
        waiting: dict[int, float] = {start_id: 0.0}

        while waiting:
            node_id = self._closest(waiting)
            del waiting[node_id]

            # Settled: every other waiting node is at least as far, and road
            # lengths are never negative, so no shorter way to node_id can exist.
            visited.append(node_id)

            if node_id == goal_id:
                break

            for edge in self.graph.edges_from(node_id):
                new_distance = distance_so_far[node_id] + edge.length_m

                # "Relaxation": we found a shorter way to reach edge.target.
                # A settled node never passes this test, its distance is final.
                if new_distance < distance_so_far.get(edge.target, inf):
                    distance_so_far[edge.target] = new_distance
                    came_from[edge.target] = edge
                    waiting[edge.target] = new_distance

        return came_from, visited

    @staticmethod
    def _closest(waiting: dict[int, float]) -> int:
        # Check every waiting node and keep the one with the smallest distance.
        closest_id = -1
        closest_distance = inf

        for node_id, distance in waiting.items():
            if distance < closest_distance:
                closest_id = node_id
                closest_distance = distance

        return closest_id
