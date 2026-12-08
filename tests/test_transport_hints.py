import unittest

from corredor.ui.transport_hints import ground_hint, heli_hint
from tests.test_engine import garrison, simulation


class TransportHintTest(unittest.TestCase):
    def setUp(self):
        self.sim = simulation(budget=5000)
        self.a = self.sim.recruit("infantry").payload.id
        self.b = self.sim.recruit("infantry").payload.id

    def test_needs_selection_and_destination(self):
        self.assertEqual(ground_hint(self.sim, [], "P1", "foot"),
                         (False, "Foot: select soldiers"))
        self.assertEqual(ground_hint(self.sim, [self.a], None, "foot"),
                         (False, "Foot: pick destination"))

    def test_estimated_time_matches_route(self):
        ok, label = ground_hint(self.sim, [self.a], "P1", "foot")
        self.assertTrue(ok)
        self.assertEqual(label, "Foot 27s")  # BA-T1 12 + T1-P1 15

    def test_capacity_limits(self):
        self.assertEqual(ground_hint(self.sim, [self.a, self.b], "P1", "foot"),
                         (False, "Foot: max 1 soldier"))
        self.assertTrue(ground_hint(self.sim, [self.a, self.b], "P1", "moto")[0])
        for _ in range(3):
            garrison(self.sim, "P1", "infantry")
        self.assertEqual(ground_hint(self.sim, [self.a], "P1", "foot"),
                         (False, "Foot: P1 full"))

    def test_no_moto_route(self):
        self.assertEqual(ground_hint(self.sim, [self.a], "X1", "moto"),
                         (False, "Moto: no route"))

    def test_helicopter_hint(self):
        ok, label = heli_hint(self.sim, "HX-1", [self.a, self.b], "P3")
        self.assertTrue(ok)
        self.assertTrue(label.startswith("Fly HX-1 $150"))
        self.sim.fly("HX-1", [self.a], "P3")
        self.assertEqual(heli_hint(self.sim, "HX-1", [self.b], "P3"),
                         (False, "HX-1: flying"))


if __name__ == "__main__":
    unittest.main()
