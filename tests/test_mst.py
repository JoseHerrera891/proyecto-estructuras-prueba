import unittest

from corredor.algorithms.mst import kruskal_base_tree
from corredor.domain.elevated import BASE, CANDIDATE, Connection, Position
from corredor.domain.networks import ElevatedNetwork
from corredor.scenario.loader import load_scenario
from tests.test_loader import BASIC


def diamond(equal=False):
    net = ElevatedNetwork()
    net.add_position(Position("B", 1, 1, BASE))
    for pid in ("P", "Q", "R"):
        net.add_position(Position(pid, 2, 2, CANDIDATE, 1, 5))
    net.add_position(Position("Z", 9, 9, CANDIDATE, 1, 5))
    net.add_connection("B", "P", Connection("bp", foot_time=4))
    net.add_connection("B", "Q", Connection("bq", foot_time=4 if equal else 1))
    net.add_connection("P", "R", Connection("pr", foot_time=2))
    net.add_connection("Q", "R", Connection("qr", foot_time=2))
    net.add_connection("P", "Q", Connection("pq", foot_time=5))
    return net


class MstTest(unittest.TestCase):
    def test_minimum_weight(self):
        tree = kruskal_base_tree(diamond())
        self.assertEqual(sorted(e.id for e in tree.edges), ["bq", "pr", "qr"])
        self.assertEqual(tree.total_weight, 5)

    def test_excludes_other_component(self):
        tree = kruskal_base_tree(diamond())
        self.assertEqual(tree.vertices, {"B", "P", "Q", "R"})
        self.assertFalse(tree.contains("Z"))

    def test_distances_follow_tree(self):
        tree = kruskal_base_tree(diamond())
        self.assertEqual(tree.distance["P"], 5)  # B-Q-R-P, not the direct 4
        self.assertEqual(tree.path_to("P"), ["B", "Q", "R", "P"])

    def test_deterministic_tie_break(self):
        # bp and bq weigh the same: 'B','P' sorts before 'B','Q'.
        tree = kruskal_base_tree(diamond(equal=True))
        self.assertIn("bp", [e.id for e in tree.edges])
        self.assertNotIn("bq", [e.id for e in tree.edges])

    def test_trace_replays_kruskal(self):
        tree = kruskal_base_tree(diamond())
        self.assertEqual([(e.id, ok) for e, ok in tree.trace],
                         [("bq", True), ("pr", True), ("qr", True),
                          ("bp", False), ("pq", False)])
        self.assertEqual([e.id for e, ok in tree.trace if ok],
                         [e.id for e in tree.edges])

    def test_moto_only_edges_ignored(self):
        net = diamond()
        net.add_connection("B", "Z", Connection("bz", moto_time=1))
        self.assertFalse(kruskal_base_tree(net).contains("Z"))

    def test_basic_scenario(self):
        scenario = load_scenario(BASIC)
        tree = kruskal_base_tree(scenario.elevated)
        self.assertEqual(len(tree.edges), len(tree.vertices) - 1)
        self.assertNotIn("X1", tree.vertices)
        # The graph keeps every edge: the tree is only a reference.
        self.assertEqual(scenario.elevated.edge_count(), 10)


if __name__ == "__main__":
    unittest.main()
