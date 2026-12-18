# Breadth-First Search (BFS)

**Code:** `src/algorithms/bfs.py`, class `BFSRouteFinder`. Uses `LinkedQueue`.

## What it is

BFS explores a graph **in rings around the start**. First it visits every node 1 edge away, then every node 2 edges away, then 3, and so on. A **queue** produces exactly this order: nodes come out in the order they were discovered.

```
ring 0:  S
ring 1:  every neighbour of S
ring 2:  every neighbour of those (not seen before)
...
```

So the first time BFS reaches the goal, it has used the **fewest edges** possible.

## Why our GPS has it

A real GPS would not use BFS for routes, **and that's the reason we include it**. BFS ignores how long each road piece is: a 5 m piece and a 500 m piece both count as "one edge". Comparing BFS with Dijkstra on the same trip shows why a GPS needs a **weighted** algorithm:

| Trip | Algorithm | Route length | Road pieces | Nodes explored | Time |
|---|---|---|---|---|---|
| Chilonzor → Yunusabad | BFS | 15.08 km | **250** | 63,441 | 33 ms |
| | Dijkstra | **14.65 km** | 259 | 73,195 | 252 ms |
| Chorsu → Amir Temur Square | BFS | 6.02 km | **149** | 22,096 | 10 ms |
| | Dijkstra | **5.70 km** | 242 | 21,241 | 61 ms |

Each algorithm wins at what it measures: BFS uses the fewest road pieces, Dijkstra drives the fewest kilometres. Only the kilometres matter to a driver.

The same breadth-first walk is also used, without a goal, to find every reachable node ([03_largest_component.md](03_largest_component.md)).

## How it works

```
seen  = {start}            # nodes already put in the queue
queue = [start]
while the queue is not empty:
    node = dequeue()
    if node is the goal: stop
    for every edge leaving node:
        if edge.target not seen:
            mark it seen
            came_from[edge.target] = edge      # remember how we got there
            enqueue(edge.target)
```

### Example: the test city in `tests/conftest.py`

```
          X                 S → X → G      : 2 roads, ~2.4 km
         / \
        /   \
       S-A-B-C-G            S → A → B → C → G : 4 roads, ~0.84 km
```

| Step | Dequeued | Queue after | Notes |
|---|---|---|---|
| 1 | S | A, X | the neighbours of S, in the order their edges were added |
| 2 | A | X, B | |
| 3 | X | B, G | G discovered through X, so `came_from[G] = X → G` |
| 4 | B | G, C | |
| 5 | G | ... | goal reached, stop |

Path rebuilt from `came_from`: **S → X → G**, 2 roads but 2.4 km. Dijkstra picks S → A → B → C → G, which is 0.84 km. `test_bfs_takes_the_fewest_roads` checks exactly this.

## Our code

`BFSRouteFinder` inherits from `BaseRouteFinder` and only writes `_search()`. Timing, rebuilding the path from `came_from` and packing the `RouteResult` are shared with Dijkstra in `BaseRouteFinder.find_route()`. That's the **Template Method** pattern ([../oop_design.md](../oop_design.md)).

`visited` records nodes in the order they are dequeued. The frontend animates it as the growing rings of dots.

## Complexity

- Time **O(V + E)**: every node is queued at most once (thanks to `seen`), and every edge is looked at once.
- Memory **O(V)** for `seen`, `came_from` and the queue.

## Questions you may be asked

**Why does BFS find the fewest edges?**
Nodes leave the queue in order of distance in edges: all of ring k come out before any node of ring k+1. So the first time the goal comes out, no route with fewer edges exists.

**Why is BFS wrong for a GPS?**
Edges have different lengths. Two long roads can be longer than four short ones, as in the example above.

**Why mark a node "seen" when it is queued and not when it is dequeued?**
Otherwise the same node could enter the queue many times (once from each neighbour), wasting time and memory.

**BFS vs DFS?**
DFS uses a stack (or recursion) and dives deep along one road before trying others. It finds *a* route, but not the one with the fewest edges. BFS uses a queue.

**Why is BFS faster than Dijkstra in our table?**
Taking the next node from the queue is O(1). Dijkstra must check every waiting node to find the closest one. BFS is faster, but its answer is worse.
