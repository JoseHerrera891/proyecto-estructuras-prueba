import unittest

from corredor.algorithms.planning_steps import DONE, MST, planning_steps
from corredor.scenario.loader import load_scenario
from corredor.sim.engine import Simulation
from tests.test_loader import ADVANCED, BASIC


class PlanningStepsTest(unittest.TestCase):
    def setUp(self):
        self.sim = Simulation(load_scenario(BASIC))
        self.steps = planning_steps(self.sim)

    def test_one_step_per_kruskal_edge(self):
        mst = [s for s in self.steps if s.phase == MST]
        self.assertEqual(len(mst), len(self.sim.plan.tree.trace))
        self.assertEqual(mst[-1].tree_edges, {e.id for e in self.sim.plan.tree.edges})

    def test_rejection_explains_the_cycle(self):
        e5 = next(s for s in self.steps if s.focus_edge == "e5")
        self.assertFalse(e5.focus_ok)
        self.assertIn("BA -> T1 -> P4", e5.message)

    def test_tower_rounds_follow_selection(self):
        rounds = [s.focus_tower for s in self.steps if s.focus_tower]
        self.assertEqual(rounds, self.sim.plan.selection.tower_ids)
        first = next(s for s in self.steps if s.focus_tower)
        self.assertIn("S = 95 / (1 + 27 / 20) = 40.43", first.message)

    def test_last_step_summarises(self):
        last = self.steps[-1]
        self.assertEqual(last.phase, DONE)
        self.assertEqual(list(last.towers), self.sim.plan.selection.tower_ids)
        self.assertIn("Coverage", last.message)

    def test_advanced_scenario_mentions_unreachable(self):
        steps = planning_steps(Simulation(load_scenario(ADVANCED)))
        self.assertTrue(any("Z1" in s.message for s in steps))


if __name__ == "__main__":
    unittest.main()
