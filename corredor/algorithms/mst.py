"""Kruskal minimum spanning tree over the base component of G_E.

Weight: walking time. Connections that do not allow walking have no weight
and are ignored. Kruskal over the whole graph yields a spanning forest; the
tree containing the base is T_E, the MST of the base component.

Tie-break for equivalent trees: edges are ordered by
(foot_time, smaller endpoint id, larger endpoint id, edge id), so the same
scenario always produces the same tree.

Cost: O(E log E) for sorting plus O(E alpha(V)) for the union-find.
"""

from corredor.structures.min_heap import MinHeap
from corredor.structures.union_find import UnionFind


class SpanningTree:
    def __init__(self, root, vertices, edges, trace=()):
        self.root = root
        # Every edge Kruskal examined, in order: (edge, accepted). Used to replay
        # and explain the construction step by step.
        self.trace = list(trace)
        self.vertices = vertices          # set of vertex ids in T_E
        self.edges = edges                # list of Edge objects in T_E
        self.adjacency = {v: [] for v in vertices}
        for edge in edges:
            self.adjacency[edge.u].append(edge)
            self.adjacency[edge.v].append(edge)
        self.distance, self.parent = self._distances_from_root()

    @property
    def total_weight(self):
        return sum(e.data.foot_time for e in self.edges)

    def contains(self, vertex_id):
        return vertex_id in self.vertices

    def _distances_from_root(self):
        """D_T(B, p): walking time from the root following tree edges only."""
        distance = {self.root: 0.0}
        parent = {self.root: None}
        stack = [self.root]
        while stack:
            current = stack.pop()
            for edge in self.adjacency[current]:
                nxt = edge.other(current)
                if nxt not in distance:
                    distance[nxt] = distance[current] + edge.data.foot_time
                    parent[nxt] = current
                    stack.append(nxt)
        return distance, parent

    def path_to(self, vertex_id):
        """Vertices from the root to vertex_id along the tree."""
        path = []
        while vertex_id is not None:
            path.append(vertex_id)
            vertex_id = self.parent[vertex_id]
        return path[::-1]


def kruskal_base_tree(elevated):
    """Build T_E for the component of G_E that contains the base."""
    root = elevated.base_id
    heap = MinHeap()
    for edge in elevated.edges(only_enabled=True):
        weight = edge.data.foot_time
        if weight is None:
            continue
        a, b = sorted((edge.u, edge.v))
        heap.push((weight, a, b, edge.id), edge)

    forest = UnionFind(elevated.vertex_ids())
    chosen, trace = [], []
    while heap:
        _, edge = heap.pop()
        accepted = forest.union(edge.u, edge.v)
        trace.append((edge, accepted))
        if accepted:
            chosen.append(edge)

    root_set = forest.find(root)
    vertices = {v for v in elevated.vertex_ids() if forest.find(v) == root_set}
    tree_edges = [e for e in chosen if e.u in vertices]
    trace = [(e, ok) for e, ok in trace if e.u in vertices]
    return SpanningTree(root, vertices, tree_edges, trace)
