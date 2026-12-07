"""The two independent graphs of the scenario: G_E and G_M.

Both share the same 2D coordinate system but no edge joins them.
"""

import math

from corredor.domain.elevated import BASE, CANDIDATE, HELIPORT
from corredor.structures.graph import Graph


class ElevatedNetwork(Graph):
    """G_E: positions (vertex data) and paths/bridges (edge data)."""

    def __init__(self):
        super().__init__()
        self.base_id = None

    def add_position(self, position):
        if position.kind == BASE:
            if self.base_id is not None:
                raise ValueError("the elevated graph must have exactly one base")
            self.base_id = position.id
        self.add_vertex(position.id, position)

    def add_connection(self, u, v, connection):
        return self.add_edge(connection.id, u, v, connection)

    def position(self, pos_id):
        return self.vertex(pos_id)

    def connection(self, conn_id):
        return self.edge(conn_id).data

    def positions(self):
        return [self.vertex(v) for v in self.vertex_ids()]

    def candidates(self):
        return [p for p in self.positions() if p.kind == CANDIDATE]

    def heliports(self):
        return [p for p in self.positions() if p.kind in (HELIPORT, BASE)]

    def distance(self, a, b):
        pa, pb = self.position(a), self.position(b)
        return math.hypot(pa.x - pb.x, pa.y - pb.y)

    def usable_neighbors(self, pos_id, mode):
        """(neighbour, edge) pairs that can start a crossing with mode."""
        return [(n, e) for n, e in self.neighbors(pos_id, only_enabled=True)
                if e.data.allows(mode)]

    def wear_bridge(self, conn_id):
        """Register a motorbike crossing; disables the edge if it collapses."""
        collapsed = self.connection(conn_id).wear()
        if collapsed:
            self.set_enabled(conn_id, False)
        return collapsed

    def destroy_bridge(self, conn_id):
        """Bridge stops taking part in searches but keeps its data."""
        self.connection(conn_id).destroyed = True
        self.set_enabled(conn_id, False)

    def restore_bridge(self, conn_id):
        self.connection(conn_id).rebuild()
        self.set_enabled(conn_id, True)


class MazeNetwork(Graph):
    """G_M: maze nodes (vertex data) and corridors (edge data)."""

    def __init__(self):
        super().__init__()
        self.entrance = None
        self.exit = None

    def add_node(self, node):
        self.add_vertex(node.id, node)

    def add_corridor(self, u, v, corridor):
        return self.add_edge(corridor.id, u, v, corridor)

    def node(self, node_id):
        return self.vertex(node_id)

    def corridor(self, corridor_id):
        return self.edge(corridor_id).data

    def point_on(self, edge, start_id, fraction):
        """Coordinates at fraction (0..1) of edge walking from start_id."""
        a = self.node(start_id)
        b = self.node(edge.other(start_id))
        return (a.x + (b.x - a.x) * fraction, a.y + (b.y - a.y) * fraction)

    def midpoint(self, edge):
        return self.point_on(edge, edge.u, 0.5)
