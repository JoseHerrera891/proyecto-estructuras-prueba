"""Reactive route decision of the convoy at every maze intersection.

1. Recompute w(e) with the active defenses and run Dijkstra to the exit.
2. Take the first corridor of that route.
3. If it goes straight back to the previous vertex, look for the cheapest
   route whose first move is different (a route that does not pass through
   the current vertex again). Use it if it exists, otherwise go back.
"""

from corredor.algorithms.dijkstra import INF, dijkstra, shortest_path


class RouteDecision:
    def __init__(self, edge, route, cost, best_cost, reason):
        self.edge = edge              # corridor to walk now
        self.route = route            # full planned list of corridors
        self.cost = cost              # weighted cost of the chosen route
        self.best_cost = best_cost    # cost of the unrestricted best route
        self.reason = reason          # human readable explanation


def decide_route(maze, current, previous, weights):
    """Choose the next corridor. weights: edge id -> w(e)."""

    def weight(edge):
        return weights[edge.id]

    best_cost, best = shortest_path(maze, current, maze.exit, weight)
    if best is None:
        return None
    first = best[0]
    if previous is None or first.other(current) != previous:
        return RouteDecision(first, best, best_cost, best_cost,
                             f"best route to exit via {first.id} (w={best_cost:.1f})")

    # Detour search: distances to the exit that never re-enter `current`.
    to_exit = dijkstra(maze, maze.exit, weight, blocked={current})
    options = []
    for neighbour, edge in maze.neighbors(current):
        if neighbour == previous or not to_exit.reachable(neighbour):
            continue
        options.append((weight(edge) + to_exit.cost(neighbour), edge.id, edge, neighbour))
    if not options:
        return RouteDecision(first, best, best_cost, best_cost,
                             f"backtrack via {first.id}: no other way to the exit")
    options.sort(key=lambda o: (o[0], o[1]))
    cost, _, edge, neighbour = options[0]
    tail = to_exit.edges_to(neighbour)[::-1]  # path neighbour -> exit
    return RouteDecision(edge, [edge] + tail, cost, best_cost,
                         f"avoid going back to {previous}: take {edge.id} "
                         f"(w={cost:.1f} vs {best_cost:.1f})")


def route_vertices(start, route):
    """Vertex sequence of a corridor list starting at start."""
    vertices = [start]
    for edge in route:
        vertices.append(edge.other(vertices[-1]))
    return vertices


def static_best_route(maze):
    """Initial cheapest entrance->exit route using only t(e)."""
    cost, edges = shortest_path(maze, maze.entrance, maze.exit,
                                lambda e: e.data.travel_time)
    return (cost, edges) if edges is not None else (INF, None)
