import unittest

from corredor.algorithms.danger import (Defender, corridor_danger, damage_rate_at,
                                        danger_table, defenders_from_towers)
from corredor.domain.catalog import SOLDIER_TYPES
from corredor.domain.elevated import BASE, CANDIDATE, Position
from corredor.domain.maze import Corridor, MazeNode
from corredor.domain.networks import ElevatedNetwork, MazeNetwork
from corredor.domain.tower import Tower
from corredor.domain.units import IN_TOWER, Soldier


def one_corridor():
    maze = MazeNetwork()
    maze.add_node(MazeNode("a", 0, 0))
    maze.add_node(MazeNode("b", 20, 0))
    maze.add_corridor("a", "b", Corridor("c", 20, 2))  # t = 10 s
    return maze


class DangerTest(unittest.TestCase):
    def test_rate_sums_soldiers_in_range(self):
        defenders = [Defender(0, 0, 5, 10), Defender(3, 0, 5, 20), Defender(50, 0, 5, 99)]
        self.assertEqual(damage_rate_at((1, 0), defenders), 30)
        self.assertEqual(damage_rate_at((7, 0), defenders), 20)

    def test_corridor_weight(self):
        maze = one_corridor()
        # Covers start (0,0) and middle (10,0) but not the end (20,0).
        defenders = [Defender(5, 0, 6, 12)]
        info = corridor_danger(maze, maze.edge("c"), defenders, alpha=0.5)
        self.assertEqual(info.rates, (12, 12, 0))
        self.assertAlmostEqual(info.potential, 8 * 10)
        self.assertAlmostEqual(info.weight, 10 + 0.5 * 80)

    def test_no_defenders_means_travel_time(self):
        maze = one_corridor()
        table = danger_table(maze, [], alpha=3)
        self.assertAlmostEqual(table["c"].weight, 10)

    def test_defenders_only_from_garrisoned_soldiers(self):
        net = ElevatedNetwork()
        net.add_position(Position("B", 1, 1, BASE))
        net.add_position(Position("T", 10, 10, CANDIDATE, height=2, watch_radius=5))
        tower = Tower("T", 2)
        gunner = Soldier("s1", SOLDIER_TYPES["gunner"], "T")
        gunner.state = IN_TOWER
        walker = Soldier("s2", SOLDIER_TYPES["sniper"], None)
        tower.arrive("s1", reserved=False)
        snap = defenders_from_towers(net, {"T": tower}, {"s1": gunner, "s2": walker},
                                     beta=0.5)
        self.assertEqual(len(snap), 1)
        self.assertAlmostEqual(snap[0].range, 15 * 2)
        self.assertAlmostEqual(snap[0].rate, 20)


if __name__ == "__main__":
    unittest.main()
