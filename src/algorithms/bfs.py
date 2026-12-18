from ..constants import Algorithm
from ..structures import Edge, LinkedQueue
from .base import BaseRouteFinder

__all__ = ("BFSRouteFinder",)


class BFSRouteFinder(BaseRouteFinder):
    algorithm = Algorithm.BFS

    def _search(self, start_id: int, goal_id: int) -> tuple[dict[int, Edge], list[int]]:

        came_from: dict[int, Edge] = {}
        seen = {start_id}  # nodes already put in the queue (never queue a node twice)
        visited: list[int] = []

        queue = LinkedQueue()
        queue.enqueue(start_id)

        while not queue.is_empty():
            node_id = queue.dequeue()
            visited.append(node_id)

            if node_id == goal_id:
                break

            for edge in self.graph.edges_from(node_id):
                if edge.target not in seen:
                    seen.add(edge.target)
                    came_from[edge.target] = edge
                    queue.enqueue(edge.target)

        return came_from, visited
