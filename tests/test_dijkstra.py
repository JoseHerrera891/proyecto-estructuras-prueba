import unittest

from corredor.algorithms.dijkstra import INF, dijkstra, shortest_path
from corredor.structures.graph import Graph


def weighted():
    #   A --1-- B --1-- C
    #    \             /
    #     ------5------
    g = Graph()
    for v in "ABCD":
        g.add_vertex(v)
    g.add_edge("ab", "A", "B", 1)
    g.add_edge("bc", "B", "C", 1)
    g.add_edge("ac", "A", "C", 5)
    g.add_edge("cd", "C", "D", 2)
    return g


def by_data(edge):
    return edge.data


class DijkstraTest(unittest.TestCase):
    def test_shortest_cost_and_path(self):
        cost, edges = shortest_path(weighted(), "A", "D", by_data)
        self.assertEqual(cost, 4)
        self.assertEqual([e.id for e in edges], ["ab", "bc", "cd"])

    def test_vertices_to(self):
        paths = dijkstra(weighted(), "A", by_data)
        self.assertEqual(paths.vertices_to("D"), ["A", "B", "C", "D"])
        self.assertEqual(paths.edges_to("A"), [])

    def test_disabled_edge_forces_detour(self):
        g = weighted()
        g.set_enabled("bc", False)
        cost, edges = shortest_path(g, "A", "D", by_data)
        self.assertEqual((cost, [e.id for e in edges]), (7, ["ac", "cd"]))

    def test_weight_none_skips_edge(self):
        def no_ac(edge):
            return None if edge.id == "ac" else edge.data
        g = weighted()
        g.set_enabled("bc", False)
        self.assertEqual(shortest_path(g, "A", "D", no_ac), (INF, None))

    def test_blocked_vertex(self):
        cost, edges = shortest_path(weighted(), "A", "C", by_data, blocked={"B"})
        self.assertEqual((cost, [e.id for e in edges]), (5, ["ac"]))

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            dijkstra(weighted(), "A", lambda e: -1)

    def test_unreachable_target(self):
        g = weighted()
        g.add_vertex("Z")
        self.assertFalse(dijkstra(g, "A", by_data).reachable("Z"))


if __name__ == "__main__":
    unittest.main()
