import unittest

from corredor.algorithms.mst import kruskal_base_tree
from corredor.algorithms.tower_selection import select_towers
from corredor.domain.elevated import BASE, CANDIDATE, Connection, Position
from corredor.domain.maze import Corridor, MazeNode
from corredor.domain.networks import ElevatedNetwork, MazeNetwork
from corredor.scenario.loader import load_scenario
from tests.test_loader import ADVANCED, BASIC


def line_maze():
    # Three corridors along y=0 with midpoints at x = 5, 15, 25.
    maze = MazeNetwork()
    for i, x in enumerate((0, 10, 20, 30)):
        maze.add_node(MazeNode(f"n{i}", x, 0))
    for i in range(3):
        maze.add_corridor(f"n{i}", f"n{i+1}", Corridor(f"c{i}", 10, 1))
    return maze


def elevated(positions, links):
    net = ElevatedNetwork()
    net.add_position(Position("B", 15, 50, BASE))
    for pid, x, radius in positions:
        net.add_position(Position(pid, x, 1, CANDIDATE, 1, radius))
    for i, (a, b, t) in enumerate(links):
        net.add_connection(a, b, Connection(f"e{i}", foot_time=t))
    return net


class TowerSelectionTest(unittest.TestCase):
    def run_plan(self, net, k=3, d0=10):
        return select_towers(net, line_maze(), kruskal_base_tree(net), k, d0)

    def test_prefers_coverage_scaled_by_distance(self):
        net = elevated([("WIDE", 15, 11), ("NEAR", 5, 2)],
                       [("B", "WIDE", 10), ("B", "NEAR", 1)])
        plan = self.run_plan(net, k=1)
        # WIDE: 30 / (1 + 10/10) = 15 ; NEAR: 10 / (1 + 0.1) ~ 9.09
        self.assertEqual(plan.tower_ids, ["WIDE"])
        self.assertAlmostEqual(plan.steps[0].score, 15.0)

    def test_stops_when_no_new_coverage(self):
        net = elevated([("A", 5, 2), ("A2", 5, 2)], [("B", "A", 1), ("B", "A2", 2)])
        plan = self.run_plan(net, k=5)
        self.assertEqual(plan.tower_ids, ["A"])
        self.assertAlmostEqual(plan.coverage_ratio, 1 / 3)

    def test_tie_break_by_distance_then_id(self):
        net = elevated([("Y", 5, 2), ("X", 5, 2)], [("B", "X", 3), ("B", "Y", 3)])
        self.assertEqual(self.run_plan(net, k=1).tower_ids, ["X"])

    def test_unreachable_candidate_never_selected(self):
        net = elevated([("IN", 5, 2), ("OUT", 15, 30)], [("B", "IN", 1)])
        self.assertEqual(self.run_plan(net).tower_ids, ["IN"])

    def test_respects_k(self):
        net = elevated([("A", 5, 2), ("C", 15, 2), ("D", 25, 2)],
                       [("B", "A", 1), ("B", "C", 1), ("B", "D", 1)])
        self.assertEqual(len(self.run_plan(net, k=2).steps), 2)

    def test_bundled_scenarios(self):
        for path in (BASIC, ADVANCED):
            s = load_scenario(path)
            tree = kruskal_base_tree(s.elevated)
            plan = select_towers(s.elevated, s.maze, tree, s.params.k_max, s.params.d0)
            self.assertTrue(0 < len(plan.tower_ids) <= s.params.k_max)
            self.assertTrue(all(tree.contains(t) for t in plan.tower_ids))
            self.assertLessEqual(plan.coverage_ratio, 1.0)


if __name__ == "__main__":
    unittest.main()
