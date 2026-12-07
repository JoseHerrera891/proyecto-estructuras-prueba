"""Read-only tabs that explain algorithm results and decisions."""

from corredor.algorithms.dijkstra import INF
from corredor.domain.elevated import FOOT, MOTO
from corredor.ui import theme
from corredor.ui.widgets import text, text_block

CHARS = 60


def draw_plan(surface, rect, sim):
    """MST and greedy tower selection, round by round."""
    x, y, bottom = rect.x + 10, rect.y + 8, rect.bottom - 8
    tree, sel = sim.plan.tree, sim.plan.selection
    outside = [v for v in sim.elevated.vertex_ids() if not tree.contains(v)]
    lines = [
        ("Initial cheapest maze route (Dijkstra on t(e) = l/v)", theme.ROUTE),
        f"{' -> '.join(sim.plan.initial_vertices)}  cost {sim.plan.initial_cost:.1f}s",
        "",
        ("Minimum spanning tree (Kruskal, weight = foot time)", theme.MST),
        f"{len(tree.vertices)} positions, {len(tree.edges)} edges, "
        f"total {tree.total_weight:.1f}s. Tie-break: (time, ids, edge id).",
        f"Edges: {', '.join(e.id for e in tree.edges)}",
        f"Outside base component (not selectable): {', '.join(outside) or 'none'}",
        "",
        (f"Tower selection  S(p) = C(p) / (1 + D_T(B,p)/D0),  K={sim.params.k_max}, "
         f"D0={sim.params.d0:g}", theme.TOWER),
    ]
    for step in sel.steps:
        lines.append((f"Round {step.round}: {step.position_id}  S={step.score:.2f}  "
                      f"new={step.new_length:.1f}  D_T={step.tree_distance:.1f}s", theme.TEXT))
        lines.append(f"   watches {', '.join(step.new_corridors)}")
        ranking = ", ".join(f"{pid}:{score:.1f}" for pid, score in step.ranking[:6])
        lines.append((f"   ranking {ranking}", theme.TEXT_DIM))
    lines.append("")
    lines.append((f"Coverage {sel.covered_length:.1f} / {sel.total_length:.1f} "
                  f"({sel.coverage_ratio * 100:.0f}%) - towers fixed after start",
                  theme.OK))
    text_block(surface, lines, x, y, bottom, CHARS)


def draw_routes(surface, rect, sim, orders):
    """Convoy decision, danger weights and ground route previews."""
    x, y, bottom = rect.x + 10, rect.y + 8, rect.bottom - 8
    decision = sim.convoy.decision
    lines = [("Convoy (Dijkstra on w(e) = t(e) + alpha*P(e))", theme.CONVOY)]
    if decision is None:
        lines.append("Waiting for the battle to start.")
    else:
        lines.append(f"Last decision: {decision.reason}")
        lines.append(f"Planned route: {' -> '.join(sim.planned_route())}")
        lines.append(f"Visited: {' -> '.join(sim.convoy.visited[-12:])}")
    lines.append("")
    when = "-" if sim.weights_time is None else f"{sim.weights_time:.1f}s"
    lines.append((f"Corridor weights (alpha={sim.params.alpha:g}) computed at the last "
                  f"intersection ({when}), most dangerous first", theme.WARN))
    ranked = sorted(sim.weights.values(), key=lambda w: -w.potential)
    for info in ranked[:10]:
        rates = "/".join(f"{r:.0f}" for r in info.rates)
        lines.append(f"{info.edge_id:>5}: t={info.travel_time:6.1f} D={rates:<11} "
                     f"P={info.potential:7.1f} w={info.weight:7.1f}")
    lines.append("")
    lines.append(("Ground route preview (selected soldiers -> destination)", theme.ACCENT))
    origins = {sim.soldiers[s].position for s in orders.selected} - {None}
    if len(origins) == 1 and orders.destination:
        origin = origins.pop()
        for mode in (FOOT, MOTO):
            total, route = sim.preview_ground_route(origin, orders.destination, mode)
            if route is None or total == INF:
                lines.append(f"{mode}: no route from {origin}")
            else:
                lines.append(f"{mode}: {total:.1f}s via {', '.join(e.id for e in route)}")
    else:
        lines.append("Select soldiers at one position and a destination.")
    text_block(surface, lines, x, y, bottom, CHARS)


LOG_COLORS = {"kill": theme.OK, "bridge": theme.BRIDGE, "convoy": theme.CONVOY,
              "end": theme.WARN, "flight": theme.HELICOPTER, "plan": theme.MST}


def draw_log(surface, rect, sim):
    """Newest events first, colored by kind."""
    x, y, bottom = rect.x + 10, rect.y + 8, rect.bottom - 8
    step = theme.font(12).get_linesize()
    text(surface, "Event log (what happened and why)", (x, y), theme.TEXT, 13, True)
    y += 20
    capacity = (bottom - y) // step
    lines = [(str(e), LOG_COLORS.get(e.kind, theme.TEXT_DIM))
             for e in reversed(sim.log.last(capacity))]
    text_block(surface, lines, x, y, bottom, CHARS)
