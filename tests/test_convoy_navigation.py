import unittest

from corredor.algorithms.convoy_navigation import (decide_route, route_vertices,
                                                   static_best_route)
from corredor.domain.maze import Corridor, MazeNode
from corredor.domain.networks import MazeNetwork
from corredor.scenario.loader import load_scenario
from tests.test_loader import BASIC


def maze_with_loop():
    #  E --- A --- S
    #        |     |
    #        B --- C
    maze = MazeNetwork()
    for nid in "EABCS":
        maze.add_node(MazeNode(nid, 0, 0))
    maze.add_corridor("E", "A", Corridor("ea", 10, 1))
    maze.add_corridor("A", "S", Corridor("as", 10, 1))
    maze.add_corridor("A", "B", Corridor("ab", 10, 1))
    maze.add_corridor("B", "C", Corridor("bc", 10, 1))
    maze.add_corridor("C", "S", Corridor("cs", 10, 1))
    maze.entrance, maze.exit = "E", "S"
    return maze


def times(maze, **overrides):
    w = {e.id: e.data.travel_time for e in maze.edges()}
    w.update(overrides)
    return w


class ConvoyNavigationTest(unittest.TestCase):
    def test_follows_cheapest_route(self):
        maze = maze_with_loop()
        decision = decide_route(maze, "E", None, times(maze))
        self.assertEqual([e.id for e in decision.route], ["ea", "as"])

    def test_danger_changes_route(self):
        maze = maze_with_loop()
        decision = decide_route(maze, "A", "E", times(maze, **{"as": 100}))
        self.assertEqual(route_vertices("A", decision.route), ["A", "B", "C", "S"])

    def test_avoids_going_back_when_possible(self):
        maze = maze_with_loop()
        # From B (came from A) the best route goes back through A,
        # but B-C-S also exists and must be preferred.
        w = times(maze, bc=50)
        decision = decide_route(maze, "B", "A", w)
        self.assertEqual(decision.edge.id, "bc")
        self.assertGreater(decision.cost, decision.best_cost)
        self.assertIn("avoid going back", decision.reason)

    def test_backtracks_in_dead_end(self):
        maze = maze_with_loop()
        maze.add_node(MazeNode("D", 0, 0))
        maze.add_corridor("A", "D", Corridor("ad", 5, 1))
        decision = decide_route(maze, "D", "A", times(maze))
        self.assertEqual(decision.edge.id, "ad")
        self.assertIn("backtrack", decision.reason)

    def test_static_route_on_basic_scenario(self):
        maze = load_scenario(BASIC).maze
        cost, edges = static_best_route(maze)
        vertices = route_vertices(maze.entrance, edges)
        self.assertEqual((vertices[0], vertices[-1]), ("E", "S"))
        self.assertAlmostEqual(cost, sum(e.data.travel_time for e in edges))


if __name__ == "__main__":
    unittest.main()
