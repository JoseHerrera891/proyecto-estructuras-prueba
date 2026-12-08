import unittest

from corredor.ui.guide import WARN, next_hint
from tests.test_engine import garrison, simulation


class GuideTest(unittest.TestCase):
    def test_preparation_steps_in_order(self):
        sim = simulation()
        self.assertEqual(next_hint(sim, [], None).step, 1)
        sid = sim.recruit("infantry").payload.id
        self.assertEqual(next_hint(sim, [], None).step, 2)
        self.assertEqual(next_hint(sim, [sid], None).step, 3)
        self.assertEqual(next_hint(sim, [sid], "P1").step, 4)
        sim.move([sid], "P1", "foot")
        self.assertEqual(next_hint(sim, [], None).step, 5)

    def test_warns_when_nobody_defends(self):
        sim = simulation()
        sim.start()
        hint = next_hint(sim, [], None)
        self.assertEqual(hint.level, WARN)
        self.assertIn("No soldier is defending", hint.text)

    def test_running_and_finished(self):
        sim = simulation(budget=5000, time_limit=2)
        garrison(sim, "P3", "infantry")
        sim.start()
        self.assertIn("Battle running", next_hint(sim, [], None).text)
        sim.advance(10)
        self.assertIn("Press L", next_hint(sim, [], None).text)


if __name__ == "__main__":
    unittest.main()
