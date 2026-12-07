import unittest

from corredor.algorithms.traversal import (
    connected_components,
    is_connected_pair,
    reachable,
)
from corredor.structures.graph import Graph


def two_islands():
    g = Graph()
    for vid in ["A", "B", "C", "X", "Y"]:
        g.add_vertex(vid)
    g.add_edge("ab", "A", "B")
    g.add_edge("bc", "B", "C")
    g.add_edge("xy", "X", "Y")
    return g


class TraversalTest(unittest.TestCase):
    def test_reachable(self):
        g = two_islands()
        self.assertEqual(reachable(g, "A"), {"A", "B", "C"})
        self.assertEqual(reachable(g, "Y"), {"X", "Y"})

    def test_disabled_edge_splits_component(self):
        g = two_islands()
        g.set_enabled("bc", False)
        self.assertEqual(reachable(g, "A"), {"A", "B"})
        self.assertFalse(is_connected_pair(g, "A", "C"))
        self.assertTrue(is_connected_pair(g, "A", "C", only_enabled=False))

    def test_components(self):
        g = two_islands()
        comps = connected_components(g)
        self.assertEqual(comps, [{"A", "B", "C"}, {"X", "Y"}])

    def test_unknown_start(self):
        with self.assertRaises(KeyError):
            reachable(two_islands(), "Q")


if __name__ == "__main__":
    unittest.main()
