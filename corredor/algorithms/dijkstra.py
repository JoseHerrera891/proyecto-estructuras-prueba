"""Dijkstra shortest paths with a pluggable edge weight.

weight(edge) returns a non-negative cost, or None to skip the edge (for
example a transport mode the connection does not allow). Disabled edges
are never used. Lazy deletion on the binary heap gives O((V + E) log V).
"""

from corredor.structures.min_heap import MinHeap

INF = float("inf")


class ShortestPaths:
    def __init__(self, source, distance, prev_edge):
        self.source = source
        self.distance = distance      # vertex -> cost from source
        self.prev_edge = prev_edge    # vertex -> Edge used to reach it

    def reachable(self, target):
        return target in self.distance

    def cost(self, target):
        return self.distance.get(target, INF)

    def edges_to(self, target):
        """Edges from the source to target in walking order, or None."""
        if target not in self.distance:
            return None
        edges, current = [], target
        while current != self.source:
            edge = self.prev_edge[current]
            edges.append(edge)
            current = edge.other(current)
        return edges[::-1]

    def vertices_to(self, target):
        edges = self.edges_to(target)
        if edges is None:
            return None
        path = [self.source]
        for edge in edges:
            path.append(edge.other(path[-1]))
        return path


def dijkstra(graph, source, weight, target=None, blocked=()):
    """Single-source shortest paths.

    target: stop early once it is settled.
    blocked: vertices that may not be entered (used for detour searches).
    Ties between equal-cost entries are broken by vertex id.
    """
    distance = {source: 0.0}
    prev_edge = {}
    settled = set()
    heap = MinHeap()
    heap.push((0.0, str(source)), source)
    while heap:
        (dist, _), current = heap.pop()
        if current in settled:
            continue
        settled.add(current)
        if current == target:
            break
        for neighbour, edge in graph.neighbors(current, only_enabled=True):
            if neighbour in settled or neighbour in blocked:
                continue
            w = weight(edge)
            if w is None:
                continue
            if w < 0:
                raise ValueError(f"negative weight on {edge.id!r}")
            candidate = dist + w
            if candidate < distance.get(neighbour, INF):
                distance[neighbour] = candidate
                prev_edge[neighbour] = edge
                heap.push((candidate, str(neighbour)), neighbour)
    if target is not None:
        distance = {v: d for v, d in distance.items() if v in settled}
    return ShortestPaths(source, distance, prev_edge)


def shortest_path(graph, source, target, weight, blocked=()):
    """(cost, edge list) or (INF, None) when target is unreachable."""
    paths = dijkstra(graph, source, weight, target, blocked)
    if not paths.reachable(target):
        return INF, None
    return paths.cost(target), paths.edges_to(target)
