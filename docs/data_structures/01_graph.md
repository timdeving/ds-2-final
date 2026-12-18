# Graph (adjacency list)

**Code:** `src/structures/graph.py`, classes `Node`, `Edge`, `Graph`

## What it is

A graph is a set of **nodes** (points) joined by **edges** (links). Our road network is a **directed, weighted** graph:

- **Directed:** an edge goes one way only (A → B). A normal two-way street is stored as two edges, A → B and B → A. A one-way street is stored as one edge.
- **Weighted:** every edge has a cost, its length in metres.

```
   (A)──────▶(B)        one-way street: one edge A → B
   (B)◀─────▶(C)        two-way street: two edges B → C and C → B
```

## Why our GPS needs it

Both route-finding algorithms (BFS and Dijkstra) walk this graph. The Tashkent graph has **112,956 nodes** (crossroads and the bends of roads) and **202,977 edges**.

## How it is stored: the adjacency list

For every node we keep the list of edges that **start** at it:

```python
_adjacency = {
    0: [Edge(0 -> 1, 45.2 m), Edge(0 -> 7, 80.0 m)],
    1: [Edge(1 -> 0, 45.2 m)],
    7: [ ... ],
}
```

The outer structure is a Python `dict`, which is a **hash map**: finding the list of any node is O(1) on average.

### Why not an adjacency matrix?

An adjacency matrix has one cell for every pair of nodes:
112,956 × 112,956 ≈ **12.8 billion cells**, or 12.8 GB even at one byte per cell.
Almost every cell would be empty, because a road point is connected to only **1.8 other points on average** (most points are bends in a road, not crossroads). Our graph is very **sparse**, so we only store the edges that exist.

| | Adjacency list (ours) | Adjacency matrix |
|---|---|---|
| Memory | O(V + E) | O(V²) |
| "Which edges leave node u?" | O(number of edges of u) | O(V), scan the whole row |
| "Is there an edge u → v?" | O(number of edges of u) | O(1) |

Route finding asks "which edges leave u?" millions of times and never asks "is there an edge u → v?", so the list is the right choice.

## Our code

```python
class Node:            # one point: id, lat, lon
class Edge:            # one-way road piece: source, target, length_m
class Graph:           # _nodes: dict id -> Node, _adjacency: dict id -> list[Edge]
```

- `Node` and `Edge` use `__slots__`. Python then stores just those fields, without a per-object `__dict__`, so each object uses less memory. That matters with 316,000 objects.
- `Edge.length_m` is the edge's weight. Dijkstra adds these lengths up; BFS ignores them and only counts edges.

| Method | What it does | Time |
|---|---|---|
| `add_node(id, lat, lon)` | stores the node and creates its empty adjacency list | O(1) |
| `add_edge(source, target, length_m)` | appends an `Edge` to the source's list | O(1) |
| `edges_from(id)` | returns the node's adjacency list | O(1) |
| `get_node(id)` | returns the `Node` | O(1) |
| `id in graph` | is this node in the graph? (`__contains__`) | O(1) |
| `reversed()` | a copy with every edge flipped, used to ask "who can reach this node?" | O(V + E) |

`add_edge` refuses edges whose nodes don't exist yet (it raises `KeyError`), so the graph can never contain a broken edge.

## How the Tashkent graph is built

In OpenStreetMap a road is a list of points. `tools/build_map.py` turns each pair of neighbouring points into an edge. It adds two edges if the road is two-way and one if it is one-way (`oneway=yes`, or a roundabout). See [../map_data.md](../map_data.md).

## Complexity

- Memory: **O(V + E)**
- Every operation the algorithms use (`edges_from`, `get_node`) is **O(1)**.

## Questions you may be asked

**Why is the graph directed?**
Because of one-way streets. If we stored only undirected edges, the GPS would send cars the wrong way down one-way roads. There is a test for this: `test_one_way_streets_are_respected`.

**How many edges does a node usually have?**
Counting edges that leave a node: 40,618 nodes have 1 (mostly points inside one-way roads, plus the ends of dead-end streets), 56,762 have 2 (mostly points inside two-way roads), and about 15,600 have 3 or more (crossroads). The average is 1.8.

**Where does an edge's length come from?**
From the coordinates of its two nodes, with the haversine formula ([../algorithms/04_geometry.md](../algorithms/04_geometry.md)). The map file doesn't store lengths: `MapLoader` computes them when it loads the map.

**What is `__slots__`?**
It tells Python exactly which attributes an object has. Python then stores them in a fixed small array instead of a dictionary, which saves memory and makes attribute access a little faster.
