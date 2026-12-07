"""Danger estimation over maze corridors.

D(q)  = sum of d_s * f_s for every garrisoned soldier whose effective range
        reaches point q (a gunner counts once, even if it splashes).
P(e)  = mean of D at start, midpoint and end of e, times t(e).
w(e)  = t(e) + alpha * P(e)   <- weight used by the convoy route search.
"""

import math


class Defender:
    """Snapshot of one active soldier as seen by the danger model."""

    __slots__ = ("x", "y", "range", "rate")

    def __init__(self, x, y, effective_range, rate):
        self.x = x
        self.y = y
        self.range = effective_range
        self.rate = rate


def damage_rate_at(point, defenders):
    """D(q): estimated damage per second at point q."""
    qx, qy = point
    total = 0.0
    for d in defenders:
        if math.hypot(d.x - qx, d.y - qy) <= d.range + 1e-9:
            total += d.rate
    return total


class CorridorDanger:
    __slots__ = ("edge_id", "travel_time", "rates", "potential", "weight")

    def __init__(self, edge_id, travel_time, rates, potential, weight):
        self.edge_id = edge_id
        self.travel_time = travel_time
        self.rates = rates          # D at (start, middle, end)
        self.potential = potential  # P(e)
        self.weight = weight        # w(e)


def corridor_danger(maze, edge, defenders, alpha):
    t = edge.data.travel_time
    points = (maze.point_on(edge, edge.u, 0.0),
              maze.point_on(edge, edge.u, 0.5),
              maze.point_on(edge, edge.u, 1.0))
    rates = tuple(damage_rate_at(p, defenders) for p in points)
    potential = (sum(rates) / 3.0) * t
    return CorridorDanger(edge.id, t, rates, potential, t + alpha * potential)


def danger_table(maze, defenders, alpha):
    """edge id -> CorridorDanger for every corridor. O(E * S)."""
    return {e.id: corridor_danger(maze, e, defenders, alpha) for e in maze.edges()}


def defenders_from_towers(elevated, towers, soldiers, beta):
    """Build Defender snapshots for soldiers currently able to attack."""
    result = []
    for tower in towers.values():
        pos = elevated.position(tower.position_id)
        for sid in tower.occupants:
            soldier = soldiers[sid]
            if soldier.can_attack:
                kind = soldier.type
                result.append(Defender(pos.x, pos.y,
                                       kind.effective_range(beta, tower.height),
                                       kind.damage_rate))
    return result
