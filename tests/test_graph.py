import unittest

from corredor.structures.graph import Graph


def build_square():
    g = Graph()
    for vid in "ABCD":
        g.add_vertex(vid, {"name": vid})
    g.add_edge("ab", "A", "B")
    g.add_edge("bc", "B", "C")
    g.add_edge("cd", "C", "D")
    g.add_edge("da", "D", "A")
    return g


class GraphTest(unittest.TestCase):
    def test_counts(self):
        g = build_square()
        self.assertEqual(g.vertex_count(), 4)
        self.assertEqual(g.edge_count(), 4)

    def test_neighbors_are_symmetric(self):
        g = build_square()
        self.assertEqual(sorted(n for n, _ in g.neighbors("A")), ["B", "D"])
        self.assertEqual(sorted(n for n, _ in g.neighbors("B")), ["A", "C"])

    def test_disabled_edge_is_hidden_but_kept(self):
        g = build_square()
        g.set_enabled("ab", False)
        self.assertEqual([n for n, _ in g.neighbors("A")], ["D"])
        self.assertEqual(len(g.neighbors("A", only_enabled=False)), 2)
        self.assertTrue(g.has_edge("ab"))
        self.assertEqual(len(g.edges(only_enabled=True)), 3)

    def test_reenable_edge(self):
        g = build_square()
        g.set_enabled("ab", False)
        g.set_enabled("ab", True)
        self.assertIn("B", [n for n, _ in g.neighbors("A")])

    def test_rejects_duplicates_and_missing(self):
        g = build_square()
        with self.assertRaises(ValueError):
            g.add_vertex("A")
        with self.assertRaises(ValueError):
            g.add_edge("ab", "A", "C")
        with self.assertRaises(KeyError):
            g.add_edge("ax", "A", "X")
        with self.assertRaises(ValueError):
            g.add_edge("aa", "A", "A")

    def test_other_endpoint(self):
        g = build_square()
        e = g.edge("bc")
        self.assertEqual(e.other("B"), "C")
        self.assertEqual(e.other("C"), "B")
        with self.assertRaises(KeyError):
            e.other("A")

    def test_edges_between(self):
        g = build_square()
        self.assertEqual([e.id for e in g.edges_between("C", "D")], ["cd"])
        self.assertEqual(g.edges_between("A", "C"), [])


if __name__ == "__main__":
    unittest.main()
