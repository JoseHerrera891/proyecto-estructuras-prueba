"""Breadth-first traversals: reachability and connected components."""

from collections import deque


def reachable(graph, start, only_enabled=True):
    """Set of vertices reachable from start. O(V + E)."""
    if not graph.has_vertex(start):
        raise KeyError(f"unknown vertex {start!r}")
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for neighbour, _ in graph.neighbors(current, only_enabled):
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return seen


def is_connected_pair(graph, a, b, only_enabled=True):
    """True if a path of (enabled) edges joins a and b."""
    return b in reachable(graph, a, only_enabled)


def connected_components(graph, only_enabled=True):
    """List of vertex sets, one per component, in vertex insertion order."""
    assigned = set()
    components = []
    for vertex_id in graph.vertex_ids():
        if vertex_id not in assigned:
            component = reachable(graph, vertex_id, only_enabled)
            assigned |= component
            components.append(component)
    return components
