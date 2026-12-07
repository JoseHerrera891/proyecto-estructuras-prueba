import unittest

from corredor.structures.union_find import UnionFind


class UnionFindTest(unittest.TestCase):
    def test_initially_disjoint(self):
        uf = UnionFind("ABC")
        self.assertFalse(uf.connected("A", "B"))
        self.assertIn("C", uf)
        self.assertNotIn("Z", uf)

    def test_union_and_transitivity(self):
        uf = UnionFind("ABCD")
        self.assertTrue(uf.union("A", "B"))
        self.assertTrue(uf.union("C", "D"))
        self.assertFalse(uf.connected("A", "C"))
        self.assertTrue(uf.union("B", "C"))
        self.assertTrue(uf.connected("A", "D"))

    def test_union_same_set_returns_false(self):
        uf = UnionFind("AB")
        uf.union("A", "B")
        self.assertFalse(uf.union("B", "A"))

    def test_long_chain(self):
        uf = UnionFind(range(1000))
        for i in range(999):
            uf.union(i, i + 1)
        self.assertTrue(uf.connected(0, 999))


if __name__ == "__main__":
    unittest.main()
