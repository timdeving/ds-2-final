"""Each data structure on its own."""

import pytest

from src.structures import Graph, LinkedQueue


class TestLinkedQueue:

    def test_first_in_first_out(self):
        queue = LinkedQueue()
        for value in range(5):
            queue.enqueue(value)

        assert [queue.dequeue() for _ in range(5)] == [0, 1, 2, 3, 4]
        assert queue.is_empty()

    def test_can_be_reused_after_becoming_empty(self):
        queue = LinkedQueue()
        queue.enqueue("a")
        queue.dequeue()
        queue.enqueue("b")

        assert queue.dequeue() == "b"
        assert queue.is_empty()

    def test_empty_queue_raises(self):
        with pytest.raises(IndexError):
            LinkedQueue().dequeue()


class TestGraph:

    def test_adjacency_list(self):
        graph = Graph()
        for node_id in (1, 2, 3):
            graph.add_node(node_id, 41.0, 69.0 + node_id / 100)
        graph.add_edge(1, 2, 100)
        graph.add_edge(1, 3, 200)

        assert [edge.target for edge in graph.edges_from(1)] == [2, 3]
        assert graph.edges_from(2) == []
        assert (graph.node_count, graph.edge_count) == (3, 2)

    def test_edge_needs_existing_nodes(self):
        graph = Graph()
        graph.add_node(1, 41.0, 69.0)

        with pytest.raises(KeyError):
            graph.add_edge(1, 99, 10)

    def test_reversed_flips_every_edge(self):
        graph = Graph()
        for node_id in (1, 2):
            graph.add_node(node_id, 41.0, 69.0 + node_id / 100)
        graph.add_edge(1, 2, 100)

        flipped = graph.reversed()

        assert flipped.edges_from(1) == []
        assert [edge.target for edge in flipped.edges_from(2)] == [1]
