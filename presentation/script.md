# Presentation script

Three parts, one after another:

1. **Slides** (about 5 minutes): `presentation/Tashkent_Navigator.pptx`, 4 slides. The same text is in each slide's speaker notes.
2. **Live demo in the browser** (about 2 minutes).
3. **Code review in VS Code** (about 10 minutes): only the data structures and algorithms.

## Before you start

- Start the app: `docker compose up --build` and open http://localhost:8080. Without Docker, run `.venv/bin/uvicorn main:app`, then open http://127.0.0.1:8000.
- Check the internet works: the map background is loaded from openstreetmap.org.
- Keep the browser tab open behind the slides, so you can switch to it right after the last slide.
- In VS Code, open these files in this order, as tabs:
  1. `src/structures/graph.py`
  2. `src/structures/linked_queue.py`
  3. `src/algorithms/base.py`
  4. `src/algorithms/bfs.py`
  5. `src/algorithms/dijkstra.py`
  6. `src/services/navigator.py`
  7. `src/services/place_search.py`
  8. `tests/test_algorithms.py`
- Optional: have a terminal ready with `.venv/bin/python -m pytest -q` to run the tests live.

---

## Part 1: slides

### Slide 1: Tashkent Navigator (30 s)

> Hello. Our project is Tashkent Navigator: a small GPS, like a simplified Google Maps, that runs on the real road map of Tashkent. You choose a start point A and a destination B, and it finds a route between them. All the logic is Python, and every data structure is written by hand. The web page only draws the answers. The picture shows a Dijkstra route from Chorsu Bazaar to Tashkent Tower; the coloured dots are the nodes the algorithm explored.

### Slide 2: The project (1 min 15 s)

> Here is what it does, with the trip we will use all the time: from Chorsu Bazaar to Tashkent Tower. First, you find the place: I type "chor" and pick Chorsu Bazaar from about six and a half thousand streets and landmarks. Or you click the map, and the click moves to the nearest road point. Then you get the route, with BFS or with Dijkstra, and you can watch every node the algorithm explored and compare both algorithms on the same trip.
>
> On the right is how it is built. The browser only draws. Everything else is a Python API, and behind it is our own code: two data structures and the algorithms, all written by hand.
>
> The map is real. We downloaded Tashkent from OpenStreetMap and turned it into a graph: almost 113 thousand road points and about 203 thousand one-way road pieces, saved in one 1.4 MB file.

### Slide 3: Two data structures (1 min)

> The project uses two data structures, and we wrote both ourselves instead of using a library.
>
> The **graph** stores the roads as an adjacency list. On the left is a tiny road map: four road points and the road pieces between them, with their lengths in metres. On the right is how we store it: a dictionary from each road point to the list of road pieces that leave it. A and B are joined by a two-way street, so it is two edges: A has B in its list, and B has A. The algorithms only ever ask "which edges leave this node?", and that is O(1). A matrix would need 113 thousand times 113 thousand cells, almost all empty.
>
> The **linked queue** is first in, first out. Each node holds a value and a pointer to the next node. We keep two pointers, head and tail: we add after the tail and take from the head, so both are O(1). A Python list would shift every element on `pop(0)`. BFS uses it.

### Slide 4: Algorithms (2 min)

> Now the algorithms. The two main ones find the route.
>
> **BFS** uses our linked queue. It explores in rings: first every node one road piece away, then two, then three. So it finds the route with the fewest road pieces. It never looks at how long a piece is. Time O(V + E).
>
> **Dijkstra** keeps the nodes it has reached in a plain dictionary. Each step it checks all of them and takes the closest, adding up the real lengths in metres, so it finds the shortest route. In the worst case that is O(V squared), but on a road map only a few hundred nodes are waiting at once, so it is fast enough: a quarter of a second across the whole city.
>
> Here is the same cross-city trip with both. BFS uses fewer road pieces, 250, but the route is 15.08 km. Dijkstra uses 259 pieces and finds 14.65 km. Each algorithm wins at what it measures, but a driver cares about kilometres, so Dijkstra is the default.
>
> Two helper algorithms connect the user to the graph. To snap a click to the road, we compute the **haversine distance to every node** and keep the smallest: O(V), about 33 milliseconds per click. And the **search box checks every place name** for the typed start: O(n), about a third of a millisecond per search.
>
> We test all of this: 31 tests, and BFS and Dijkstra are compared with the Bellman-Ford algorithm on 50 random trips.
>
> That's the overview. Now I'll show it live.

---

## Part 2: live demo (about 2 minutes)

Close the slides and switch to the browser. Do each step, then say the line.

| Do | Say |
|---|---|
| Type `chor` in the first search box | "The suggestions come from the Python API: it checks all 6,460 names for ones starting with 'chor', shortest first. That takes about 0.3 ms." |
| Clear it, press **Try an example trip** | "The dots are the nodes Dijkstra explored, from violet (first) to cyan (last). They spread like a circle, because Dijkstra doesn't know where B is." |
| Point at the result card | "7.19 km. It explored about 30 thousand nodes in about a tenth of a second." |
| Press **Compare all** | "Same trip with both algorithms. BFS is marked *longer route*." |
| Click the **BFS** row | "BFS: 8.38 km instead of 7.19, but 201 road pieces instead of 221. Fewest pieces is not the shortest way." |
| Click somewhere on the map | "A click is snapped to the nearest road point; the dashed line joins the pin to the road." |

> That is the project working. Now I'll open the code in VS Code and walk through the data structures and algorithms.

---

## Part 3: code review in VS Code

Follow the order of a route request: the graph, then BFS with its queue, then Dijkstra, then the nearest point and the search box, and finally how we test it. For every stop: show the lines, say the idea, then give the complexity.

### 1. Graph: `src/structures/graph.py`

**Show:** `Edge` (line 18), `Graph.__init__` (line 36), `add_edge` (line 62), `edges_from` (line 77).

> The road network is a **directed, weighted graph**. A `Node` is a road point with latitude and longitude. An `Edge` is a one-way road piece with its length in metres: a two-way street is two edges.
>
> We store it as an **adjacency list**: `_adjacency` is a dictionary from a node id to the list of edges that leave that node. `edges_from` just returns that list, which is O(1), and it's the only question the algorithms ask.
>
> An adjacency matrix would need 113,000 × 113,000, about 12.8 billion cells, and almost all of them would be empty: each node has only 1.8 neighbours on average. So the list uses O(V + E) memory instead of O(V²).

**Also point at:** `add_edge` refuses an edge whose nodes don't exist (`KeyError`).

### 2. Linked queue: `src/structures/linked_queue.py`

**Show:** `enqueue` (line 23), `dequeue` (line 32).

> A queue is first in, first out. We build it on a singly linked list with a `head` and a `tail` pointer. `enqueue` links a new node after the tail; `dequeue` takes the head. Both change one or two pointers, so both are **O(1)**.
>
> A Python list would need `pop(0)`, which shifts every element left: O(n) per dequeue. BFS over Tashkent dequeues about 113,000 times.

**Point at:** when the last node is removed, `tail` is also reset to `None` (line 41), otherwise the next `enqueue` would link to a removed node.

### 3. The shared skeleton: `src/algorithms/base.py`

**Show:** `find_route` (line 41), `_search` (line 57), `_rebuild_path` (line 66).

> Both algorithms share this base class. `find_route` always does the same three steps: run `_search`, rebuild the path, and time it. Each algorithm only writes its own `_search`. That is the Template Method pattern.
>
> `_search` returns `came_from`: for every reached node, the edge we arrived by. `_rebuild_path` starts at the goal, follows `came_from` back to the start, and reverses the list. That's O(length of the route).

### 4. BFS: `src/algorithms/bfs.py`

**Show:** `_search` (lines 11–33).

> BFS takes a node from the queue, and puts every neighbour it hasn't seen yet into the queue, remembering in `came_from` how it got there. Because the queue is first in, first out, it explores in rings: everything 1 edge away, then 2 edges, and so on. So the first time it reaches the goal, it has used the **fewest edges**.
>
> We mark a node as `seen` when we *enqueue* it (line 29), not when we take it out, so no node enters the queue twice.
>
> Time **O(V + E)**, memory O(V). BFS ignores edge lengths, so its route can be longer in kilometres. That's what the demo showed.

### 5. Dijkstra: `src/algorithms/dijkstra.py`

**Show:** `_search` (lines 13–44), especially `waiting` (line 21), taking the closest node (lines 24–25) and relaxation (line 39). Then `_closest` (line 47).

> Dijkstra always explores the node with the smallest known distance from the start. `waiting` is a plain dictionary of the nodes we have reached but not finished yet, with their best distance so far.
>
> `_closest` checks every waiting node and keeps the one with the smallest distance. We take it out of `waiting`, and its distance is now **final** (settled): every other waiting node is at least as far, and road lengths are never negative, so no other way can be shorter.
>
> For each edge we try **relaxation** (line 39): if going through this node gives a shorter distance to the neighbour, we update `distance_so_far` and `came_from` and put the neighbour in `waiting` with the new distance. If it was already waiting, we just overwrite its distance.
>
> Each step checks all waiting nodes, so the worst case is **O(V² + E)**. On a road map only a few hundred nodes wait at once (at most 318 on the demo trip, out of 113,000), so it takes about a quarter of a second even across the city. We stop as soon as the goal is taken out (line 31).

### 6. Nearest road point: `src/services/navigator.py`

**Show:** `nearest_node` (line 47). Mention `haversine_m` in `src/utils/geo_utils.py` line 9.

> Before routing, the start and end are moved onto the graph. We check the distance from the click to every node and keep the smallest: a linear scan, **O(V)**, about 33 ms for 113,000 nodes. The distance is the haversine formula, the straight-line distance on a sphere.
>
> If even the nearest node is more than 1.5 km away, the point is outside the map, and `_snap` (line 95) raises an error.

### 7. The search box: `src/services/place_search.py`

**Show:** `PlaceSearch.__init__` (line 25) and `search` (line 29).

> At start-up every name is lowercased **once** and kept next to its place. A search lowercases the typed text, then checks every name with `startswith`: a linear search, **O(n)** for n places. The matches are sorted so shorter names come first, "Chorsu" before "Chorsu Bazaar", and we return the first few.
>
> For 6,460 names this takes about 0.3 ms. A trie would be faster, but nobody can feel 0.3 ms, so we kept the simple version.

### 8. How we know it is correct: `tests/test_algorithms.py`

**Show:** `bellman_ford` (line 77) and `test_dijkstra_and_bfs_agree_with_bellman_ford_on_random_cities` (line 99). Optionally run `.venv/bin/python -m pytest -q` (31 tests).

> Bellman-Ford is slow but very simple: it relaxes every edge again and again. We use it as the reference answer. On 5 random cities with 10 trips each, Dijkstra must find exactly the same shortest distance, and BFS the same smallest number of road pieces.

---

## Part 4: likely questions

| Question | Short answer | More in |
|---|---|---|
| Why an adjacency list, not a matrix? | The graph is sparse (1.8 edges per node); a matrix would be 12.8 billion mostly empty cells. | `docs/data_structures/01_graph.md` |
| Why does Dijkstra need non-negative weights? | A negative edge could make a settled node closer later, which breaks "settled is final". Road lengths are never negative. | `docs/algorithms/02_dijkstra.md` |
| Why stop when the goal is taken out, not discovered? | When discovered, a shorter way may still appear. Only when it is taken out of `waiting` is it final. | `docs/algorithms/02_dijkstra.md` |
| Why not a heap (priority queue) for Dijkstra? | A heap takes the closest node in O(log n) instead of checking them all: O((V + E) log V). We measured it as about 2.3× faster (45 ms instead of 103 ms), but only a few hundred nodes wait at once on a road map, so the plain dict is fast enough and simpler. | `docs/algorithms/02_dijkstra.md` |
| Why not Python's `deque`? | It does the same job in C; we wrote our own queue to show how it works. | `docs/data_structures/02_linked_queue.md` |
| Why does BFS find the fewest edges? | The queue gives nodes out ring by ring, so the goal first comes out at its smallest number of edges. | `docs/algorithms/01_bfs.md` |
| Why mark "seen" when enqueuing? | Otherwise one node could be queued many times. | `docs/algorithms/01_bfs.md` |
| Why no trie for the search box? | A trie finds a prefix in O(prefix length), but checking all 6,460 names takes only 0.3 ms. With millions of names, a trie would be worth it. | `docs/algorithms/05_place_search.md` |
| Why does "temur" not find Amir Timur Square? | We match the start of a name only. | `docs/algorithms/05_place_search.md` |
| Isn't checking every node on a click slow? | About 33 ms, once per click. A k-d tree would be faster, but it isn't needed here. | `docs/algorithms/04_geometry.md` |
| What if there is no route between two points? | BFS or Dijkstra run out of nodes to explore without reaching B and return `found = False`; the page says "No route found". It almost never happens: when the map file is built, `tools/components.py` keeps only the part where every point can reach every other (98.8% of points). | `docs/algorithms/03_largest_component.md` |
| Could the search be faster? | Yes: A* adds a straight-line guess toward the goal. It goes beyond the course, so we use Dijkstra. | `docs/algorithms/02_dijkstra.md` |
| How would you add another algorithm? | A new class with its own `_search()` and one entry in `Navigator.route_finders`. | `docs/oop_design.md` |
