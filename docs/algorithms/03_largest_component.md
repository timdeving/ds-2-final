# Largest strongly connected component (cleaning the map)

**Code:** `tools/components.py`, class `StrongComponentFinder`. Used once, by `tools/build_map.py`, when the map file is built. The web app never runs it, so it lives in `tools/` and not in `src/algorithms/`.

## What it is

In a directed graph, two nodes are **strongly connected** if you can drive from each one to the other. A **strongly connected component** (SCC) is a group of nodes where every node can reach every other node.

We keep only the **largest** SCC of the Tashkent road graph, and throw away everything else.

## Why our GPS needs it

Raw map data contains little "islands" that break routing:

```
  city ═══▶ (P) ──▶ (Q)        one-way street leaving the city: you can get to Q,
                                 but nothing leads back. A trip starting at Q has no route.

  (R) ═══ (T)                    a road piece cut off by the city boundary: not connected
                                 to anything. No route to or from it at all.
```

If a user clicked near such a node, the answer would be "no route found". After the cleanup, **any** two road points on our map are connected both ways.

Tashkent: **114,308** nodes in the raw graph, **112,956 kept (98.8%)**, 1,352 removed.

## How it works: two BFS walks

Pick a seed node S. A node X is in the same SCC as S exactly when:

1. **X can be reached from S**: BFS from S on the normal graph.
2. **S can be reached from X**: BFS from S on the **reversed** graph (every edge flipped). In the reversed graph, "S reaches X" means "X reaches S" in the real one.

```
component(S) = reachable_from(S)  ∩  reachable_from(S in the reversed graph)
```

### Which seed?

We try the best-connected nodes first: the ones with the most outgoing roads, which are big crossroads. We stop as soon as a component holds **more than half** of all nodes. Two different components can't both have more than half, so that one must be the largest. In Tashkent the very first seed already gives 98.8%.

## Our code

```python
class StrongComponentFinder:
    reachable_from(graph, start_id)        # full BFS with our LinkedQueue -> set of node ids
    component_of(seed_id, reversed_graph)  # forward ∩ backward
    largest_component()                    # try up to 5 seeds, stop at > 50%
```

`Graph.reversed()` builds the flipped copy once, in O(V + E).

`tools/build_map.py` then saves only the kept nodes. It also gives them new small ids 0, 1, 2, ... so the map file stays compact.

## Complexity

- Each seed tried: two BFS walks = **O(V + E)**, plus the set intersection O(V).
- In practice one seed is enough, so the whole cleanup is O(V + E): about 0.4 s for Tashkent.
- Memory: O(V + E) for the reversed graph and the two sets.

## Questions you may be asked

**Why not just keep the largest *connected* part, ignoring direction?**
That's the "weakly connected" component, and it would keep the one-way trap above: P → Q is connected if you ignore arrows. But a car at Q can't get out. Only *strong* connectivity guarantees a route between any two points.

**Don't you need Tarjan's or Kosaraju's algorithm for SCCs?**
Those find **all** SCCs of a graph in O(V + E). We only need the **single largest** one, and the forward/backward BFS trick finds it with code we already have (BFS + reversed graph). It uses the same idea as Kosaraju's algorithm, which also searches the graph and its reverse.

**What if the seed is inside a small island?**
Then its component is small (less than half the graph), so we try the next seed. We try up to five.

**Why a reversed graph and not a "reverse BFS" on the normal graph?**
Our adjacency list only stores edges *leaving* a node. Finding the edges *arriving* at a node would mean scanning every edge. The reversed copy turns "who leads into X?" into a normal adjacency list lookup.

**Is the reversed graph kept in memory while the server runs?**
No. The cleanup happens once in `tools/build_map.py`. The server only loads the cleaned map file.
