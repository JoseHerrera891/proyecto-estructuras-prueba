"""The hard scenario must be losable with weak plans and winnable with a good one."""

import os
import unittest

from corredor.scenario.loader import load_scenario
from corredor.sim.engine import DEFEAT, FINISHED, VICTORY_ELIMINATION, Simulation
from tests.test_loader import ROOT

HARD = os.path.join(ROOT, "scenarios", "dificil.json")


def play(orders):
    """orders: (soldier kinds, tower, transport). Runs the battle to the end."""
    sim = Simulation(load_scenario(HARD))
    for kinds, tower, transport in orders:
        ids = [sim.recruit(kind).message.split()[0] for kind in kinds]
        if transport == "heli":
            result = sim.fly(sorted(sim.helicopters)[0], ids, tower)
        else:
            result = sim.move(ids, tower, transport)
        assert result, result.message
    sim.start()
    while sim.phase != FINISHED:
        sim.advance(1.0)
    return sim


class HardScenarioTest(unittest.TestCase):
    def test_loads_with_chokepoint_towers(self):
        sim = Simulation(load_scenario(HARD))
        self.assertIn("XL", sim.towers)       # tower next to the exit chokepoint
        self.assertIn("WK", sim.towers)       # tower next to the entrance chokepoint

    def test_no_defense_loses(self):
        sim = play([])
        self.assertEqual(sim.outcome[0], DEFEAT)

    def test_spread_snipers_lose(self):
        sim = play([(["sniper", "sniper"], "MB", "moto"), (["sniper"], "XL", "moto")])
        self.assertEqual(sim.outcome[0], DEFEAT)

    def test_three_snipers_at_exit_fall_short(self):
        sim = play([(["sniper", "sniper"], "XL", "moto"), (["sniper"], "XL", "moto")])
        self.assertEqual(sim.outcome[0], DEFEAT)
        self.assertGreater(len(sim.combat.kills), 0)

    def test_gunner_and_sniper_at_exit_win(self):
        sim = play([(["gunner", "sniper"], "XL", "moto")])
        self.assertEqual(sim.outcome[0], VICTORY_ELIMINATION)

    def test_fragile_bridge_collapses_after_one_moto(self):
        sim = play([(["gunner", "sniper"], "XL", "moto")])
        self.assertTrue(sim.elevated.connection("e6").destroyed)


if __name__ == "__main__":
    unittest.main()
