"""Finds the largest part of the road network where every node can reach every other node
(the largest "strongly connected component"). Used once, by tools/build_map.py.

Raw map data has small islands: a road cut off at the city border, or a one-way street
that leaves the map and never comes back. If a user clicked there, no route would exist.
So the map builder keeps only the largest strongly connected component.

Node X is in the same component as a seed node S when both are true:
    1. X can be reached from S   -> BFS on the normal graph
    2. S can be reached from X   -> BFS on the reversed graph ("who can drive to S?")
So: component(S) = reachable_from(S) ∩ reachable_from(S in the reversed graph).
"""

from src.structures import Graph, LinkedQueue

__all__ = ("StrongComponentFinder",)


class StrongComponentFinder:

    def __init__(self, graph: Graph, seeds_to_try: int = 5) -> None:
        self.graph = graph
        self.seeds_to_try = seeds_to_try

    def component_of(self, seed_id: int, reversed_graph: Graph) -> set[int]:
        return self.reachable_from(self.graph, seed_id) & self.reachable_from(
            reversed_graph, seed_id
        )

    def largest_component(self) -> set[int]:
        # Try the best-connected nodes (most outgoing roads) as seeds.
        # A component holding more than half of all nodes must be the largest one
        # (two components cannot both have more than half), so we can stop there.

        reversed_graph = self.graph.reversed()
        seeds = sorted(
            (node.id for node in self.graph.nodes),
            key=lambda node_id: len(self.graph.edges_from(node_id)),
            reverse=True,
        )

        largest: set[int] = set()

        for seed_id in seeds[: self.seeds_to_try]:
            component = self.component_of(seed_id, reversed_graph)
            if len(component) > len(largest):
                largest = component
            if len(largest) > self.graph.node_count / 2:
                break

        return largest

    @staticmethod
    def reachable_from(graph: Graph, start_id: int) -> set[int]:
        # Every node you can drive to from `start_id` (a full breadth-first traversal).

        seen = {start_id}
        queue = LinkedQueue()
        queue.enqueue(start_id)

        while not queue.is_empty():
            node_id = queue.dequeue()
            for edge in graph.edges_from(node_id):
                if edge.target not in seen:
                    seen.add(edge.target)
                    queue.enqueue(edge.target)

        return seen
