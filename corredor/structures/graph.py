"""Undirected graph stored as adjacency lists.

Vertices and edges keep their identity for the whole simulation: an edge is
never deleted, it is only enabled or disabled. Searches ask for enabled edges.
"""


class Edge:
    """Undirected edge between two vertices with an arbitrary payload."""

    __slots__ = ("id", "u", "v", "data", "enabled")

    def __init__(self, edge_id, u, v, data=None):
        self.id = edge_id
        self.u = u
        self.v = v
        self.data = data
        self.enabled = True

    def other(self, vertex_id):
        """Return the endpoint opposite to vertex_id."""
        if vertex_id == self.u:
            return self.v
        if vertex_id == self.v:
            return self.u
        raise KeyError(f"vertex {vertex_id!r} is not an endpoint of {self.id!r}")

    def __repr__(self):
        state = "on" if self.enabled else "off"
        return f"Edge({self.id!r}, {self.u!r}-{self.v!r}, {state})"


class Graph:
    """Adjacency-list graph: vertex id -> list of incident edge ids.

    Space is O(V + E). Adding a vertex or an edge is O(1); iterating the
    neighbours of v is O(deg(v)).
    """

    def __init__(self):
        self._vertices = {}
        self._edges = {}
        self._adjacency = {}

    # ---- vertices -------------------------------------------------------
    def add_vertex(self, vertex_id, data=None):
        if vertex_id in self._vertices:
            raise ValueError(f"duplicate vertex id {vertex_id!r}")
        self._vertices[vertex_id] = data
        self._adjacency[vertex_id] = []

    def has_vertex(self, vertex_id):
        return vertex_id in self._vertices

    def vertex(self, vertex_id):
        return self._vertices[vertex_id]

    def vertex_ids(self):
        return list(self._vertices.keys())

    def vertex_count(self):
        return len(self._vertices)

    # ---- edges ----------------------------------------------------------
    def add_edge(self, edge_id, u, v, data=None):
        if edge_id in self._edges:
            raise ValueError(f"duplicate edge id {edge_id!r}")
        if u not in self._vertices or v not in self._vertices:
            raise KeyError(f"edge {edge_id!r} references a missing vertex")
        if u == v:
            raise ValueError(f"self loop not allowed on {edge_id!r}")
        edge = Edge(edge_id, u, v, data)
        self._edges[edge_id] = edge
        self._adjacency[u].append(edge_id)
        self._adjacency[v].append(edge_id)
        return edge

    def has_edge(self, edge_id):
        return edge_id in self._edges

    def edge(self, edge_id):
        return self._edges[edge_id]

    def edges(self, only_enabled=False):
        return [e for e in self._edges.values() if e.enabled or not only_enabled]

    def edge_count(self):
        return len(self._edges)

    def set_enabled(self, edge_id, enabled):
        self._edges[edge_id].enabled = enabled

    # ---- navigation -----------------------------------------------------
    def incident(self, vertex_id, only_enabled=True):
        """Edges touching vertex_id, optionally only the enabled ones."""
        result = []
        for edge_id in self._adjacency[vertex_id]:
            edge = self._edges[edge_id]
            if edge.enabled or not only_enabled:
                result.append(edge)
        return result

    def neighbors(self, vertex_id, only_enabled=True):
        """List of (neighbour id, edge) pairs reachable in one step."""
        return [(e.other(vertex_id), e) for e in self.incident(vertex_id, only_enabled)]

    def edges_between(self, u, v, only_enabled=True):
        return [e for e in self.incident(u, only_enabled) if e.other(u) == v]
