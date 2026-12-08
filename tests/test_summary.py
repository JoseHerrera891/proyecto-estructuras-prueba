import unittest

from corredor.sim.summary import battle_summary
from tests.test_engine import garrison, simulation


class SummaryTest(unittest.TestCase):
    def test_victory_summary(self):
        sim = simulation(budget=5000)
        for _ in range(2):
            garrison(sim, "P1", "gunner")
        sim.start()
        sim.advance(1000)
        data = battle_summary(sim)
        self.assertTrue(data["victory"])
        self.assertTrue(all(row.destroyed_at is not None for row in data["machines"]))
        stats = dict(data["stats"])
        self.assertEqual(stats["Machines destroyed"], "6 / 6")
        self.assertEqual(data["convoy_path"][0], "E")

    def test_defeat_summary(self):
        sim = simulation()
        sim.start()
        sim.advance(1000)
        data = battle_summary(sim)
        self.assertFalse(data["victory"])
        self.assertTrue(all(row.destroyed_at is None for row in data["machines"]))
        self.assertEqual(data["convoy_path"][-1], "S")


if __name__ == "__main__":
    unittest.main()
