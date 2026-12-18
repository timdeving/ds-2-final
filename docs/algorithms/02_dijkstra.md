# Dijkstra's algorithm

**Code:** `src/algorithms/dijkstra.py`, class `DijkstraRouteFinder`. Uses a plain dict of waiting nodes.

## What it is

Dijkstra's algorithm finds the **shortest route** from a start node to every other node (we stop early at the goal), when **no edge has a negative length**. In our graph an edge's weight is its length in metres.

Idea: **always explore next the node with the smallest known distance from the start.**

## Why our GPS needs it

It is the classic, guaranteed-correct shortest-route algorithm, and the one the app uses by default. BFS ([01_bfs.md](01_bfs.md)) is there to show what goes wrong when road lengths are ignored.

## How it works

```
distance_so_far[start] = 0
waiting = {start: 0}                           # reached, but not settled yet
while waiting is not empty:
    node = the waiting node with the smallest distance   # check them all
    remove node from waiting                   # settled: its distance is now final
    if node is the goal: stop
    for every edge node -> next:
        new_distance = distance_so_far[node] + edge.length_m
        if new_distance < distance_so_far[next]:   # "relaxation": a shorter way to `next`
            distance_so_far[next] = new_distance
            came_from[next]       = edge
            waiting[next]         = new_distance   # add it, or lower its distance
```

### Why "settled" is final

When a node u is taken out of `waiting`, every other waiting node is at least as far from the start as u. Any other route to u would have to go through one of those nodes and then add edges of length ≥ 0. So it **cannot be shorter**. This is why Dijkstra needs **non-negative** edge weights, and road lengths always are.

The same argument means a settled node never passes the relaxation test again, so it never goes back into `waiting`.

### Example

```
        4
   S ───────▶ A
   │        ▲  │
  1│     2 ╱   │1
   ▼     ╱     ▼
   B ───────▶ G
        5
```

| Take | Settled | What happens | `waiting` afterwards |
|---|---|---|---|
| S (0) | S | A = 4, B = 1 | {A: 4, B: 1} |
| B (1) | B | A: 1+2 = 3 < 4, improved. G = 1+5 = 6 | {A: 3, G: 6} |
| A (3) | A | G: 3+1 = 4 < 6, improved | {G: 4} |
| G (4) | G | **goal, stop** | |

`came_from`: G ← A ← B ← S, so the route is **S → B → A → G**, length 4. The direct-looking S → A → G is 5.

When a shorter way to A was found, we simply overwrote A's distance in the dict (4 became 3). There are no old copies to skip.

## Our code

```python
class DijkstraRouteFinder(BaseRouteFinder):
    def _search(self, start_id, goal_id):     # the loop above
    def _closest(waiting):                    # check every waiting node, keep the smallest
```

- `distance_so_far`, `came_from` and `waiting` are dicts (hash maps): O(1) to look up, add, change or delete.
- `_closest` is a plain loop over `waiting` that keeps the node with the smallest distance.
- `BaseRouteFinder._rebuild_path()` follows `came_from` back from the goal (each edge knows its `source`), then reverses the list.

## Complexity

Each step checks every waiting node, so it costs O(W), where W is the size of `waiting`. In the worst case W grows to V, which gives **O(V² + E)** in total. Memory: **O(V)**.

On a road map W stays small: the waiting nodes are a thin ring around the area explored so far. On the example trip (Chorsu Bazaar → Tashkent Tower) there were never more than **318** waiting nodes at once, out of 112,956.

Measured on Tashkent:

| Trip | Nodes settled | Time | Route |
|---|---|---|---|
| Chorsu → Amir Temur Square | 21,241 | 61 ms | 5.70 km |
| Chorsu Bazaar → Tashkent Tower | 30,387 | 103 ms | 7.19 km |
| Chilonzor → Yunusabad | 73,195 | 252 ms | 14.65 km |

Dijkstra has no idea where the goal is, so it spreads out **like a circle** in every direction. On the map these are the dots in "Show how the algorithm searches" mode.

## How we know it is correct

`test_dijkstra_and_bfs_agree_with_bellman_ford_on_random_cities` builds 5 random cities and runs 10 trips in each. It compares Dijkstra with **Bellman-Ford**, a much slower but very simple algorithm: relax *every* edge V−1 times. The distances must be equal.

## Questions you may be asked

**Why stop when the goal is *taken out of `waiting`*, not when it is first *discovered*?**
When first discovered, its distance may not be final: a shorter way might still appear (in the example, G was first 6, then 4). Only when it is taken out is it final.

**Why doesn't Dijkstra work with negative edges?**
A negative edge found later could make an already settled node closer, which breaks the "settled is final" rule. Roads never have a negative length, so this is fine for a GPS.

**What is relaxation?**
Checking whether going through `node` gives a shorter way to `next`, and updating `next` if it does.

**Why not a priority queue (binary heap)?**
A heap finds the closest node in O(log n) instead of checking them all, which gives O((V + E) log V). We measured it: it was about 2.3× faster (45 ms instead of 103 ms on the example trip). But it is a whole extra data structure, and because the waiting set on a road map stays at a few hundred nodes, the plain scan is fast enough. On a much bigger or denser graph the heap would be the right choice.

**Explored 73,195 nodes, but the route has only a few hundred. Why?**
Dijkstra must prove that no shorter route exists, so it explores every node that is closer to the start than the goal.

**Could it explore fewer nodes?**
Yes. The A* algorithm adds a guess of the remaining distance (the straight line to the goal), so it searches toward the goal instead of in a circle. It goes beyond this course, so the project uses plain Dijkstra.
