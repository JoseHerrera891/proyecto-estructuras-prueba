"""Text of the info cards shown when the player clicks something on the map.

Pure logic (no pygame): each function returns (title, lines) built from
the live simulation, so a card always shows the current values.
"""

import math


def distance_to_segment(p, a, b):
    """Distance from point p to the segment a-b (all (x, y) tuples)."""
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _time(value):
    return "not allowed" if value is None else f"{value:g}s"


def connection_card(sim, edge_id):
    """A G_E path or bridge: travel times, MST membership, bridge state."""
    edge = sim.elevated.edge(edge_id)
    conn = edge.data
    kind = "Bridge" if conn.is_bridge else "Path"
    lines = [f"Joins {edge.u} and {edge.v}.",
             f"On foot: {_time(conn.foot_time)}   by moto: {_time(conn.moto_time)}"]
    in_tree = any(e.id == edge_id for e in sim.plan.tree.edges)
    lines.append("Part of the minimum spanning tree." if in_tree
                 else "Not in the minimum spanning tree (soldiers can still use it).")
    if conn.is_bridge:
        lines.append(f"Resistance {conn.resistance}/{conn.max_resistance}: each moto "
                     "crossing wears 1 point; foot and helicopters do not.")
        if conn.destroyed and conn.rebuild_done_at is not None:
            lines.append(f"DESTROYED: being rebuilt, ready at t={conn.rebuild_done_at:.0f}s.")
        elif conn.destroyed:
            lines.append(f"DESTROYED: needs {conn.rebuild_crew} idle soldier(s) at the base "
                         f"for {conn.rebuild_time:g}s to rebuild it.")
    return f"{kind} {edge_id}", lines


def corridor_card(sim, edge_id):
    """A maze corridor: length, speed, who watches it and its danger."""
    edge = sim.maze.edge(edge_id)
    corridor = edge.data
    lines = [f"Joins {edge.u} and {edge.v}.",
             f"Length {corridor.length:g}, convoy speed {corridor.speed:g}: "
             f"t(e) = {corridor.travel_time:.1f}s."]
    watchers = sorted(t for t in sim.towers if edge_id in sim.plan.selection.watched.get(t, ()))
    lines.append(f"Watched by tower {', '.join(watchers)}." if watchers
                 else "No tower watches it.")
    info = sim.weights.get(edge_id)
    if info is not None:
        lines.append(f"Danger P(e) = {info.potential:.1f}, weight w(e) = t(e) + alpha*P(e) "
                     f"= {info.weight:.1f}.")
        lines.append("The convoy prefers corridors with low w(e).")
    return f"Corridor {edge_id}", lines


def convoy_card(sim):
    """The enemy convoy: machines alive, their health and where it goes."""
    convoy = sim.convoy
    alive = convoy.alive()
    lines = [f"{len(alive)} of {len(convoy.machines)} machines alive, "
             f"{sum(m.hp for m in alive)} HP in total."]
    for machine in convoy.machines:
        state = f"{machine.hp}/{machine.type.max_hp} HP" if machine.alive else "destroyed"
        lines.append(f"{machine.id} {machine.type.name}: {state} "
                     f"(reward ${machine.type.reward})")
    if convoy.moving:
        lines.append(f"Walking {convoy.edge.id} towards {convoy.edge.other(convoy.origin)}.")
    else:
        lines.append(f"Standing at {convoy.node}.")
    route = sim.planned_route()
    if len(route) > 1:
        lines.append(f"Plan: {' -> '.join(route)} (recomputed at every node).")
    return "Enemy convoy", lines
