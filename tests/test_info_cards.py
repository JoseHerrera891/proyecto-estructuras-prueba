import unittest

from corredor.scenario.loader import load_scenario
from corredor.sim.engine import Simulation
from corredor.ui.info_cards import (connection_card, convoy_card, corridor_card,
                                    distance_to_segment)
from tests.test_loader import ADVANCED


class InfoCardsTest(unittest.TestCase):
    def setUp(self):
        self.sim = Simulation(load_scenario(ADVANCED))

    def test_distance_to_segment(self):
        self.assertAlmostEqual(distance_to_segment((5, 3), (0, 0), (10, 0)), 3)
        self.assertAlmostEqual(distance_to_segment((-3, 4), (0, 0), (10, 0)), 5)
        self.assertAlmostEqual(distance_to_segment((1, 1), (0, 0), (0, 0)), 2 ** 0.5)

    def test_bridge_card_reports_resistance(self):
        bridge = next(e for e in self.sim.elevated.edges() if e.data.is_bridge)
        title, lines = connection_card(self.sim, bridge.id)
        self.assertEqual(title, f"Bridge {bridge.id}")
        self.assertTrue(any("Resistance" in line for line in lines))
        self.sim.elevated.destroy_bridge(bridge.id)
        _, lines = connection_card(self.sim, bridge.id)
        self.assertTrue(any("DESTROYED" in line for line in lines))

    def test_corridor_card_names_watchers(self):
        covered = sorted(self.sim.plan.selection.covered)[0]
        _, lines = corridor_card(self.sim, covered)
        self.assertTrue(any(line.startswith("Watched by tower") for line in lines))

    def test_convoy_card_lists_every_machine(self):
        title, lines = convoy_card(self.sim)
        self.assertEqual(title, "Enemy convoy")
        for machine in self.sim.convoy.machines:
            self.assertTrue(any(line.startswith(machine.id) for line in lines))


if __name__ == "__main__":
    unittest.main()
