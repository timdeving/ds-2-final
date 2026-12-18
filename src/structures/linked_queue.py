from typing import Any, Optional

__all__ = ("LinkedQueue",)


class _QueueNode:
    # __slots__ = ("value", "next")

    def __init__(self, value: Any) -> None:
        self.value = value
        self.next: Optional["_QueueNode"] = None


class LinkedQueue:

    def __init__(self) -> None:
        self._head: Optional[_QueueNode] = None
        self._tail: Optional[_QueueNode] = None

    def is_empty(self) -> bool:
        return self._head is None

    def enqueue(self, value: Any) -> None:
        node = _QueueNode(value)

        if self._tail is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node

    def dequeue(self) -> Any:

        if self._head is None:
            raise IndexError("dequeue from an empty queue")

        node = self._head
        self._head = node.next

        if self._head is None:
            self._tail = None

        return node.value
