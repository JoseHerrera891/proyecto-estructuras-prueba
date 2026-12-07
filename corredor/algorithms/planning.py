"""Pre-battle planning: MST plus tower placement as one step."""

from corredor.algorithms.mst import kruskal_base_tree
from corredor.algorithms.tower_selection import select_towers
from corredor.domain.tower import Tower


class DefensePlan:
    """Result shown before the battle; towers are fixed afterwards."""

    def __init__(self, tree, selection, towers):
        self.tree = tree
        self.selection = selection
        self.towers = towers  # position id -> Tower

    def summary_lines(self):
        lines = [f"MST: {len(self.tree.vertices)} positions, "
                 f"{len(self.tree.edges)} edges, weight {self.tree.total_weight:.1f}s"]
        for step in self.selection.steps:
            lines.append(f"#{step.round} {step.position_id}: S={step.score:.2f} "
                         f"+{step.new_length:.1f} len, D_T={step.tree_distance:.1f}s")
        lines.append(f"Coverage {self.selection.covered_length:.1f}/"
                     f"{self.selection.total_length:.1f} "
                     f"({self.selection.coverage_ratio * 100:.0f}%)")
        return lines


def build_defense_plan(scenario):
    elevated = scenario.elevated
    tree = kruskal_base_tree(elevated)
    selection = select_towers(elevated, scenario.maze, tree,
                              scenario.params.k_max, scenario.params.d0)
    towers = {}
    for pid in selection.tower_ids:
        towers[pid] = Tower(pid, elevated.position(pid).height)
    return DefensePlan(tree, selection, towers)
