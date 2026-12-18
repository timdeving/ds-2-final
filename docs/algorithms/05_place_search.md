# Place search: autocomplete with a linear search

**Code:** `src/services/place_search.py`, classes `Place`, `PlaceSearch`

## What it is

The search boxes suggest places **while you type** ("chor" → Chorsu, Chorsu Bazaar, ...). Behind them is the simplest search there is: **check every name** and keep the ones that start with the typed text.

## Why our GPS needs it

Users think in place names, not coordinates. Search turns "Chorsu Bazaar" into a point on the map, and the route finder then snaps that point to the nearest road ([04_geometry.md](04_geometry.md)).

## How it works

**At start-up, once:** every place name is lowercased and kept next to its place, in a list of pairs:

```python
self._entries = [("chorsu bazaar", <Place Chorsu Bazaar>), ("navruz street", <Place ...>), ...]
```

**On every search** (`PlaceSearch.search(query, limit)`):

1. Lowercase the typed text and remove spaces at both ends: `"  Chor "` → `"chor"`. Empty text gives no results.
2. Walk the whole list and keep every place whose name `startswith("chor")`.
3. Sort the matches by name length, so shorter names come first: "Chorsu" before "Chorsu Bazaar".
4. Return the first `limit` of them.

Because both sides are lowercase, "CHOR", "Chor" and "chor" all find "Chorsu Bazaar". Only the **start** of a name matches: "temur" does not find "Amir Temur Square".

## Complexity

n = number of places (6,460 in Tashkent), m = number of matches, L = length of the typed text.

| Step | Time |
|---|---|
| Lowercase every name at start-up | O(total length of all names), once |
| Check every name | O(n · L) |
| Sort the matches | O(m log m), and m is small for any real prefix |
| Memory | O(n): one lowercase copy of each name |

Measured on Tashkent: **about 0.3 ms per search** ("chor", "amir", "tashkent" and even "a").

## Questions you may be asked

**Why not a trie (prefix tree)?**
A trie walks only `len(prefix)` steps down to the matching names, so it doesn't depend on n. We tried one: it answered "chor" in 0.02 ms instead of 0.31 ms. But a person can't feel a difference of 0.3 ms, and the browser already waits 140 ms after the last key press. For 6,460 names the extra structure isn't worth it. With millions of names, the trie would become the right choice.

**Why not a dictionary `name -> place`?**
A dictionary finds an **exact** name in O(1). It cannot answer "every name starting with 'cho'" without checking every key, which is what we already do.

**Why lowercase the names once at start-up and not on every search?**
Otherwise every search would lowercase all 6,460 names again. Doing it once moves that work to start-up.

**Why sort by length?**
Short names are usually what the user means: "Chorsu" itself before "Chorsu Gold Center". Python's sort is stable, so names of the same length keep their order from the map file.

**Why does the search show two "Chorsu" results?**
Two different places have the same name: a neighbourhood and a metro station. Each is its own `Place` with its own location.
