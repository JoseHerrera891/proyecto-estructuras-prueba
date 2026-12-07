"""Ground route search on G_E for a transport mode."""

from corredor.algorithms.dijkstra import shortest_path


def mode_weight(mode):
    """Edge time for the mode; None when the connection forbids it."""
    def weight(edge):
        return edge.data.time_for(mode)
    return weight


def ground_route(elevated, origin, destination, mode):
    """(total time, edge list) over enabled edges, or (inf, None)."""
    return shortest_path(elevated, origin, destination, mode_weight(mode))
