import unittest

from corredor.domain.elevated import (BASE, CANDIDATE, FOOT, MOTO, TRANSIT,
                                      Connection, Position)
from corredor.domain.maze import Corridor, MazeNode
from corredor.domain.networks import ElevatedNetwork, MazeNetwork


def small_elevated():
    net = ElevatedNetwork()
    net.add_position(Position("B", 0, 0, BASE))
    net.add_position(Position("T", 3, 4, TRANSIT))
    net.add_position(Position("C", 6, 8, CANDIDATE, height=2, watch_radius=5))
    net.add_connection("B", "T", Connection("e1", foot_time=10, moto_time=4))
    net.add_connection("T", "C", Connection("e2", foot_time=8, moto_time=3,
                                            is_bridge=True, max_resistance=2,
                                            rebuild_time=20, rebuild_crew=1))
    net.add_connection("B", "C", Connection("e3", foot_time=30))
    return net


class ElevatedNetworkTest(unittest.TestCase):
    def test_single_base(self):
        net = small_elevated()
        self.assertEqual(net.base_id, "B")
        with self.assertRaises(ValueError):
            net.add_position(Position("B2", 1, 1, BASE))

    def test_mode_filter(self):
        net = small_elevated()
        moto = sorted(n for n, _ in net.usable_neighbors("B", MOTO))
        foot = sorted(n for n, _ in net.usable_neighbors("B", FOOT))
        self.assertEqual(moto, ["T"])
        self.assertEqual(foot, ["C", "T"])

    def test_bridge_wear_destroy_restore(self):
        net = small_elevated()
        bridge = net.connection("e2")
        self.assertFalse(bridge.wear())
        self.assertTrue(bridge.wear())
        net.destroy_bridge("e2")
        self.assertNotIn("C", [n for n, _ in net.usable_neighbors("T", FOOT)])
        self.assertEqual(bridge.max_resistance, 2)
        net.restore_bridge("e2")
        self.assertEqual(bridge.resistance, 2)
        self.assertIn("C", [n for n, _ in net.usable_neighbors("T", FOOT)])

    def test_wear_bridge_disables_edge(self):
        net = small_elevated()
        self.assertFalse(net.wear_bridge("e2"))
        self.assertTrue(net.wear_bridge("e2"))
        self.assertFalse(net.edge("e2").enabled)

    def test_path_never_wears(self):
        net = small_elevated()
        self.assertFalse(net.connection("e1").wear())

    def test_distance(self):
        self.assertAlmostEqual(small_elevated().distance("B", "T"), 5.0)


class MazeNetworkTest(unittest.TestCase):
    def test_travel_time_and_midpoint(self):
        maze = MazeNetwork()
        maze.add_node(MazeNode("in", 0, 0))
        maze.add_node(MazeNode("out", 10, 0))
        edge = maze.add_corridor("in", "out", Corridor("c1", 10, 2))
        self.assertAlmostEqual(maze.corridor("c1").travel_time, 5.0)
        self.assertEqual(maze.midpoint(edge), (5.0, 0.0))
        self.assertEqual(maze.point_on(edge, "out", 0.25), (7.5, 0.0))


if __name__ == "__main__":
    unittest.main()
