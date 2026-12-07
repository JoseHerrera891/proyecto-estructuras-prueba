import unittest

from corredor.algorithms.planning import build_defense_plan
from corredor.scenario.loader import load_scenario
from tests.test_loader import BASIC


class PlanningTest(unittest.TestCase):
    def test_plan_creates_towers(self):
        scenario = load_scenario(BASIC)
        plan = build_defense_plan(scenario)
        self.assertEqual(list(plan.towers), plan.selection.tower_ids)
        for pid, tower in plan.towers.items():
            self.assertEqual(tower.height, scenario.elevated.position(pid).height)
            self.assertEqual(tower.free_slots, 3)

    def test_summary_mentions_every_tower(self):
        plan = build_defense_plan(load_scenario(BASIC))
        text = "\n".join(plan.summary_lines())
        for pid in plan.towers:
            self.assertIn(pid, text)
        self.assertIn("Coverage", text)


if __name__ == "__main__":
    unittest.main()
