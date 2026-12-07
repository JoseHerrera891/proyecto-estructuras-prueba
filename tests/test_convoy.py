import unittest

from corredor.algorithms.convoy_navigation import decide_route
from corredor.domain.convoy import Convoy, build_machines
from corredor.domain.maze import Corridor, MazeNode
from corredor.domain.networks import MazeNetwork


def straight_maze():
    maze = MazeNetwork()
    maze.add_node(MazeNode("E", 0, 0))
    maze.add_node(MazeNode("M", 10, 0))
    maze.add_node(MazeNode("S", 20, 0))
    maze.add_corridor("E", "M", Corridor("em", 10, 2))  # 5 s
    maze.add_corridor("M", "S", Corridor("ms", 10, 1))  # 10 s
    maze.entrance, maze.exit = "E", "S"
    return maze


class ConvoyTest(unittest.TestCase):
    def test_machine_ids_and_order(self):
        machines = build_machines({"robot": 1, "tank": 1, "truck": 2})
        self.assertEqual([m.id for m in machines], ["M01", "M02", "M03", "M04"])
        self.assertEqual([m.type.key for m in machines],
                         ["tank", "truck", "truck", "robot"])

    def test_moves_along_corridor(self):
        maze = straight_maze()
        convoy = Convoy(build_machines({"robot": 2}), "E")
        weights = {e.id: e.data.travel_time for e in maze.edges()}
        convoy.start(decide_route(maze, "E", None, weights))
        self.assertIsNone(convoy.advance(2.5))
        self.assertEqual(convoy.position(maze), (5.0, 0.0))
        self.assertEqual(convoy.advance(2.5), "M")
        self.assertEqual((convoy.node, convoy.previous), ("M", "E"))
        self.assertFalse(convoy.moving)

    def test_leftover_time_is_not_lost(self):
        maze = straight_maze()
        convoy = Convoy(build_machines({"robot": 1}), "E")
        weights = {e.id: e.data.travel_time for e in maze.edges()}
        convoy.start(decide_route(maze, "E", None, weights))
        self.assertEqual(convoy.advance(5.75), "M")   # arrived 0.75 s ago
        convoy.start(decide_route(maze, "M", "E", weights))
        self.assertIsNone(convoy.advance(9.0))
        self.assertEqual(convoy.advance(0.25), "S")   # 5 + 10 = 15 s total

    def test_destroyed_when_all_dead(self):
        convoy = Convoy(build_machines({"robot": 2}), "E")
        for m in convoy.machines:
            m.take_damage(100)
        self.assertTrue(convoy.destroyed)


if __name__ == "__main__":
    unittest.main()
