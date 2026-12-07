"""Greedy tower placement over the candidates of the MST.

S(p) = C(p) / (1 + D_T(B, p) / D0)

C(p): total length of still-uncovered maze corridors watched by p
      (distance from p to the corridor midpoint <= watch radius).
D_T(B, p): walking time from the base to p along T_E.

Each round picks the highest positive score, marks its corridors covered
and recomputes. Stops after K towers or when nobody adds coverage.
Ties: smaller D_T, then lexicographic id.

Cost: watch sets are precomputed in O(P * C); each of the K rounds scans
them again, so the total is O(K * P * C) for P candidates and C corridors.
"""

import math

EPS = 1e-9


class SelectionStep:
    def __init__(self, round_no, position_id, score, new_length, new_corridors,
                 tree_distance, ranking):
        self.round = round_no
        self.position_id = position_id
        self.score = score
        self.new_length = new_length
        self.new_corridors = new_corridors
        self.tree_distance = tree_distance
        self.ranking = ranking  # [(id, score)] of every candidate this round


class TowerPlan:
    def __init__(self, steps, watched, covered, total_length):
        self.steps = steps
        self.watched = watched          # candidate id -> set of corridor ids
        self.covered = covered          # corridor ids watched by chosen towers
        self.total_length = total_length

    @property
    def tower_ids(self):
        return [step.position_id for step in self.steps]

    @property
    def covered_length(self):
        return sum(step.new_length for step in self.steps)

    @property
    def coverage_ratio(self):
        return self.covered_length / self.total_length if self.total_length else 0.0


def watched_corridors(position, maze):
    """Corridor ids whose midpoint lies within the watch radius."""
    result = set()
    for edge in maze.edges():
        mx, my = maze.midpoint(edge)
        if math.hypot(position.x - mx, position.y - my) <= position.watch_radius + EPS:
            result.add(edge.id)
    return result


def select_towers(elevated, maze, tree, k_max, d0):
    candidates = [p for p in elevated.candidates() if tree.contains(p.id)]
    watched = {p.id: watched_corridors(p, maze) for p in candidates}
    lengths = {e.id: e.data.length for e in maze.edges()}
    covered, steps = set(), []
    remaining = {p.id for p in candidates}

    while len(steps) < k_max and remaining:
        ranking = []
        for pid in remaining:
            fresh = watched[pid] - covered
            gain = sum(lengths[c] for c in fresh)
            score = gain / (1.0 + tree.distance[pid] / d0)
            ranking.append((pid, score, gain, fresh))
        ranking.sort(key=lambda r: (-round(r[1], 9), tree.distance[r[0]], r[0]))
        best_id, best_score, gain, fresh = ranking[0]
        if best_score <= EPS:
            break
        steps.append(SelectionStep(len(steps) + 1, best_id, best_score, gain,
                                   sorted(fresh), tree.distance[best_id],
                                   [(r[0], r[1]) for r in ranking]))
        covered |= fresh
        remaining.discard(best_id)

    return TowerPlan(steps, watched, covered, sum(lengths.values()))
