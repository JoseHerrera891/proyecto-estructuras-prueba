"""Disjoint-set forest used by Kruskal's minimum spanning tree."""


class UnionFind:
    """Union by rank with path compression.

    find/union run in amortised O(alpha(n)), practically constant.
    """

    def __init__(self, elements=()):
        self._parent = {}
        self._rank = {}
        for element in elements:
            self.add(element)

    def add(self, element):
        if element not in self._parent:
            self._parent[element] = element
            self._rank[element] = 0

    def __contains__(self, element):
        return element in self._parent

    def find(self, element):
        root = element
        while self._parent[root] != root:
            root = self._parent[root]
        # Path compression: point every visited node straight to the root.
        while self._parent[element] != root:
            self._parent[element], element = root, self._parent[element]
        return root

    def union(self, a, b):
        """Merge the sets of a and b. Returns False if they were joined."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self._rank[ra] < self._rank[rb]:
            ra, rb = rb, ra
        self._parent[rb] = ra
        if self._rank[ra] == self._rank[rb]:
            self._rank[ra] += 1
        return True

    def connected(self, a, b):
        return self.find(a) == self.find(b)
