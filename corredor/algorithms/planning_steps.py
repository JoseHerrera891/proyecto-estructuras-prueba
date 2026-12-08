"""Turns the defense plan into explained steps for the planning screen.

Pure logic: every step carries what to highlight and a sentence that says
what happened and why. Nothing here is recomputed: the steps replay the
recorded Kruskal trace and the greedy selection rounds.
"""

from collections import deque

INTRO, MST, MST_DONE, TOWERS, DONE = "intro", "mst", "mst_done", "towers", "done"


class PlanStep:
    def __init__(self, phase, title, message, tree_edges=frozenset(), focus_edge=None,
                 focus_ok=None, towers=(), covered=frozenset(), focus_tower=None,
                 scores=None):
        self.phase = phase
        self.title = title
        self.message = message
        self.tree_edges = tree_edges    # MST edge ids accepted so far
        self.focus_edge = focus_edge    # edge examined in this step
        self.focus_ok = focus_ok        # True accepted, False rejected
        self.towers = towers            # towers chosen so far
        self.covered = covered          # corridors watched so far
        self.focus_tower = focus_tower
        self.scores = scores or {}      # candidate id -> S(p) this round


def _path(accepted, a, b):
    """Vertices from a to b using only the accepted edges (BFS)."""
    adjacency = {}
    for edge in accepted:
        adjacency.setdefault(edge.u, []).append(edge.v)
        adjacency.setdefault(edge.v, []).append(edge.u)
    previous, queue = {a: None}, deque([a])
    while queue:
        current = queue.popleft()
        if current == b:
            break
        for nxt in adjacency.get(current, []):
            if nxt not in previous:
                previous[nxt] = current
                queue.append(nxt)
    path, node = [], b
    while node is not None:
        path.append(node)
        node = previous.get(node)
    return path[::-1]


def mst_steps(elevated, tree):
    order = ", ".join(f"{e.id} {e.data.foot_time:g}s" for e, _ in tree.trace)
    steps = [PlanStep(INTRO, "Minimum spanning tree (Kruskal)",
                      "Goal: join every position reachable from the base with the least "
                      "total walking time and no cycles. Kruskal sorts the walkable edges "
                      f"by foot time (ties: endpoint ids, then edge id): {order}.")]
    accepted = []
    for edge, ok in tree.trace:
        w = edge.data.foot_time
        name = f"{edge.id} {edge.u}-{edge.v} ({w:g}s)"
        if ok:
            accepted.append(edge)
            msg = (f"{name} ACCEPTED: {edge.u} and {edge.v} were not connected yet, "
                   "so this is the cheapest way left to join them.")
        else:
            via = " -> ".join(_path(accepted, edge.u, edge.v))
            msg = (f"{name} REJECTED: {edge.u} and {edge.v} are already joined by "
                   f"{via}; adding it would close a cycle.")
        steps.append(PlanStep(MST, "Kruskal: next cheapest edge", msg,
                              frozenset(e.id for e in accepted), edge.id, ok))
    outside = sorted(v for v in elevated.vertex_ids() if not tree.contains(v))
    note = (f" Not reachable from the base, so they can never be towers: "
            f"{', '.join(outside)}." if outside else "")
    steps.append(PlanStep(MST_DONE, "Minimum spanning tree ready",
                          f"{len(tree.edges)} edges join {len(tree.vertices)} positions "
                          f"with {tree.total_weight:g}s in total. The other edges stay in "
                          f"the graph: the tree is only a reference to measure D_T, the "
                          f"time from the base following the tree.{note}",
                          frozenset(e.id for e in accepted)))
    return steps


def tower_steps(plan, k_max, d0):
    tree, selection = plan.tree, plan.selection
    tree_ids = frozenset(e.id for e in tree.edges)
    steps = [PlanStep(TOWERS, "Tower selection (greedy)",
                      "Each round scores every candidate inside the tree with "
                      f"S(p) = C(p) / (1 + D_T(B,p) / D0), D0 = {d0:g}s. C(p) is the length "
                      "of corridors it watches that are not covered yet (corridor midpoint "
                      "within its watch radius). The best positive score wins; ties go to "
                      "the smaller D_T, then the smaller id.", tree_ids)]
    towers, covered = [], set()
    for step in selection.steps:
        towers.append(step.position_id)
        covered |= set(step.new_corridors)
        runner = step.ranking[1] if len(step.ranking) > 1 else None
        beat = (f" Next best: {runner[0]} with {runner[1]:.2f}." if runner else "")
        msg = (f"Round {step.round}: {step.position_id} wins with S = "
               f"{step.new_length:g} / (1 + {step.tree_distance:g} / {d0:g}) = "
               f"{step.score:.2f}. It watches {', '.join(step.new_corridors)}.{beat}")
        steps.append(PlanStep(TOWERS, f"Tower round {step.round}", msg, tree_ids,
                              towers=tuple(towers), covered=frozenset(covered),
                              focus_tower=step.position_id, scores=dict(step.ranking)))
    if len(selection.steps) >= k_max:
        why = f"K = {k_max} towers reached."
    else:
        why = "no remaining candidate watches an uncovered corridor."
    steps.append(PlanStep(DONE, "Plan ready",
                          f"Selection stops: {why} Towers: {', '.join(towers) or 'none'}. "
                          f"Coverage {selection.covered_length:g} / "
                          f"{selection.total_length:g} ({selection.coverage_ratio * 100:.0f}%)."
                          " Towers cannot move once the battle starts.",
                          tree_ids, towers=tuple(towers), covered=frozenset(covered)))
    return steps


def planning_steps(sim):
    """All steps: Kruskal first, then the tower rounds."""
    plan = sim.plan
    return (mst_steps(sim.elevated, plan.tree)
            + tower_steps(plan, sim.params.k_max, sim.params.d0))
