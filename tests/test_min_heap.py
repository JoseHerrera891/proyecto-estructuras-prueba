import random
import unittest

from corredor.structures.min_heap import MinHeap


class MinHeapTest(unittest.TestCase):
    def test_pops_in_order(self):
        h = MinHeap()
        values = list(range(50))
        random.Random(7).shuffle(values)
        for v in values:
            h.push(v, f"item{v}")
        out = [h.pop()[0] for _ in range(len(values))]
        self.assertEqual(out, sorted(values))
        self.assertFalse(h)

    def test_ties_keep_insertion_order(self):
        h = MinHeap()
        h.push(1, "first")
        h.push(1, "second")
        h.push(0, "zero")
        self.assertEqual(h.pop()[1], "zero")
        self.assertEqual(h.pop()[1], "first")
        self.assertEqual(h.pop()[1], "second")

    def test_tuple_priorities(self):
        h = MinHeap()
        h.push((2.0, "b"), "x")
        h.push((2.0, "a"), "y")
        h.push((1.5, "z"), "w")
        self.assertEqual([h.pop()[1] for _ in range(3)], ["w", "y", "x"])

    def test_items_are_never_compared(self):
        h = MinHeap()
        h.push(1, {"a": 1})
        h.push(1, {"b": 2})
        self.assertEqual(len(h), 2)
        h.pop()
        h.pop()

    def test_heapify_constructor(self):
        h = MinHeap([(5, "e"), (1, "a"), (3, "c"), (2, "b")])
        self.assertEqual(h.peek(), (1, "a"))
        self.assertEqual([h.pop()[1] for _ in range(4)], ["a", "b", "c", "e"])

    def test_empty_errors(self):
        h = MinHeap()
        with self.assertRaises(IndexError):
            h.pop()
        with self.assertRaises(IndexError):
            h.peek()


if __name__ == "__main__":
    unittest.main()
