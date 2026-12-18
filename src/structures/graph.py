__all__ = ("Node", "Edge", "Graph")


class Node:
    # One point of the road network.

    __slots__ = ("id", "lat", "lon")

    def __init__(self, node_id: int, lat: float, lon: float) -> None:
        self.id = node_id
        self.lat = lat
        self.lon = lon

    def __repr__(self) -> str:
        return f"Node({self.id}, lat={self.lat:.6f}, lon={self.lon:.6f})"


class Edge:
    # A one-way piece of road from `source` to `target`.
    # Its weight is its length in metres.

    __slots__ = ("source", "target", "length_m")

    def __init__(self, source: int, target: int, length_m: float) -> None:
        self.source = source
        self.target = target
        self.length_m = length_m

    def __repr__(self) -> str:
        return f"Edge({self.source} -> {self.target}, {self.length_m:.1f} m)"


class Graph:
    # """Directed graph stored as an adjacency list."""

    def __init__(self) -> None:
        self._nodes: dict[int, Node] = {}
        self._adjacency: dict[int, list[Edge]] = {}
        self._edge_count = 0

    def __contains__(self, node_id: int) -> bool:
        return node_id in self._nodes

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return self._edge_count

    @property
    def nodes(self):
        return self._nodes.values()

    def add_node(self, node_id: int, lat: float, lon: float) -> Node:
        node = Node(node_id, lat, lon)
        self._nodes[node_id] = node
        self._adjacency[node_id] = []
        return node

    def add_edge(self, source: int, target: int, length_m: float) -> Edge:

        if source not in self._nodes or target not in self._nodes:
            raise KeyError(
                f"Both nodes must be added before the edge {source} -> {target}"
            )

        edge = Edge(source, target, length_m)
        self._adjacency[source].append(edge)
        self._edge_count += 1
        return edge

    def get_node(self, node_id: int) -> Node:
        return self._nodes[node_id]

    def edges_from(self, node_id: int) -> list[Edge]:
        # """The adjacency list of a node: every edge that starts at it."""
        return self._adjacency[node_id]

    def reversed(self) -> "Graph":
        # """A copy with every edge pointing the other way (used to ask "who can reach this node?")."""

        reversed_graph = Graph()

        for node in self.nodes:
            reversed_graph.add_node(node.id, node.lat, node.lon)

        for edges in self._adjacency.values():
            for edge in edges:
                reversed_graph.add_edge(edge.target, edge.source, edge.length_m)

        return reversed_graph
