"""Binary min-heap used as priority queue (Dijkstra, events, Kruskal)."""


class MinHeap:
    """Array-backed binary heap of (priority, item) pairs.

    Priorities must be mutually comparable (numbers or tuples). A sequence
    counter breaks ties in insertion order, so items never get compared.
    push/pop are O(log n), peek is O(1), heapify of n items is O(n).
    """

    def __init__(self, pairs=None):
        self._data = []
        self._counter = 0
        if pairs:
            for priority, item in pairs:
                self._data.append((priority, self._next(), item))
            for i in range(len(self._data) // 2 - 1, -1, -1):
                self._sift_down(i)

    def _next(self):
        self._counter += 1
        return self._counter

    def __len__(self):
        return len(self._data)

    def __bool__(self):
        return bool(self._data)

    def push(self, priority, item):
        self._data.append((priority, self._next(), item))
        self._sift_up(len(self._data) - 1)

    def peek(self):
        if not self._data:
            raise IndexError("peek from empty heap")
        priority, _, item = self._data[0]
        return priority, item

    def pop(self):
        if not self._data:
            raise IndexError("pop from empty heap")
        last = self._data.pop()
        if not self._data:
            return last[0], last[2]
        top = self._data[0]
        self._data[0] = last
        self._sift_down(0)
        return top[0], top[2]

    def _sift_up(self, i):
        data = self._data
        while i > 0:
            parent = (i - 1) // 2
            if data[i][:2] < data[parent][:2]:
                data[i], data[parent] = data[parent], data[i]
                i = parent
            else:
                break

    def _sift_down(self, i):
        data = self._data
        n = len(data)
        while True:
            left = 2 * i + 1
            smallest = i
            if left < n and data[left][:2] < data[smallest][:2]:
                smallest = left
            right = left + 1
            if right < n and data[right][:2] < data[smallest][:2]:
                smallest = right
            if smallest == i:
                return
            data[i], data[smallest] = data[smallest], data[i]
            i = smallest
