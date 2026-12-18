# Queue built on a linked list

**Code:** `src/structures/linked_queue.py`, classes `_QueueNode`, `LinkedQueue`

## What it is

A **queue** is FIFO: *first in, first out*, like a line at a shop. You add at the back (`enqueue`) and remove from the front (`dequeue`).

We build it on a **singly linked list**. Every element sits in a small node object that points to the next one. The queue keeps two pointers, `head` (front) and `tail` (back):

```
 head                       tail
  │                          │
  ▼                          ▼
 [a] ──▶ [b] ──▶ [c] ──▶ [d] ──▶ None
```

## Why our GPS needs it

Two places use it, and both do a **breadth-first** walk:

1. **BFS route finding**: `src/algorithms/bfs.py`
2. **Finding the largest strongly connected component**: `StrongComponentFinder.reachable_from` in `tools/components.py` (run once, when the map is built)

## How it works

**enqueue(e)**: make a node for `e`, link it after the current tail, move `tail` to it.

```
before: head → [a] → [b] ← tail
after:  head → [a] → [b] → [e] ← tail
```

**dequeue()**: take the value of the head node, move `head` to the next node.

```
before: head → [a] → [b] → [e] ← tail
after:  head → [b] → [e] ← tail          (returns a)
```

Each one changes **one or two pointers**, whatever the queue's length: **O(1)**.

Special case: when the last node is removed, `head` becomes `None` and we also set `tail = None`. Otherwise the next `enqueue` would link a node after a removed one. `test_can_be_reused_after_becoming_empty` checks this.

## Why not a Python list?

`list.append(x)` is fine for the back, but taking from the front with `list.pop(0)` **shifts every remaining element one place left**. That costs O(k) when k elements are waiting.
A BFS over Tashkent dequeues about 113,000 times. With `pop(0)` each dequeue pays for the whole waiting line, which is O(n²) in the worst case. With our linked queue, every dequeue is one pointer change.

## Our code

```python
class _QueueNode:          # value + next (with __slots__ to save memory)
class LinkedQueue:
    enqueue(value)          # O(1)
    dequeue() -> value      # O(1), raises IndexError when empty
    is_empty()              # O(1): the queue is empty when head is None
```

`_QueueNode` starts with an underscore: it is an internal helper, and code outside this file never touches it.

## Complexity

| Operation | Time |
|---|---|
| `enqueue` | O(1) |
| `dequeue` | O(1) |
| `is_empty` | O(1) |
| Memory | O(n) (one small node per element) |

## Questions you may be asked

**Why keep a `tail` pointer?**
Without it, `enqueue` would have to walk from the head to the end every time: O(n).

**Why a singly and not a doubly linked list?**
A queue only removes at the front and adds at the back. Neither needs a pointer to the previous node.

**What's the difference between a queue and a stack, and why does BFS need a queue?**
A stack is LIFO (last in, first out). With a stack, the walk dives deep down one road first: that's Depth-First Search. With a queue, nodes come out in the order they were discovered, so the walk spreads in rings around the start: Breadth-First Search.

**Isn't `collections.deque` the same?**
Yes, `deque` also gives O(1) at both ends (it is a linked list of blocks, written in C). We wrote our own to show how it works.
