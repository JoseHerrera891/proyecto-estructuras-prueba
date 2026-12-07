import json
import unittest

from corredor.domain.units import IN_TOWER
from corredor.scenario.loader import parse_scenario
from corredor.sim.engine import (DEFEAT, FINISHED, VICTORY_ELIMINATION,
                                 VICTORY_RESISTANCE, Simulation)
from tests.test_loader import BASIC


def simulation(**params):
    with open(BASIC, encoding="utf-8") as fh:
        data = json.load(fh)
    # time_limit is a fixed rule; tests shorten it only to run faster.
    limit = params.pop("time_limit", None)
    data["params"].update(params)
    sim = Simulation(parse_scenario(data))
    if limit is not None:
        sim.params.time_limit = limit
    return sim


def garrison(sim, tower_id, kind):
    """Place a bought soldier straight into a tower (test shortcut)."""
    soldier = sim.recruit(kind).payload
    sim.towers[tower_id].arrive(soldier.id, reserved=False)
    soldier.state, soldier.position = IN_TOWER, tower_id
    return soldier


class EngineTest(unittest.TestCase):
    def test_undefended_convoy_wins(self):
        sim = simulation()
        sim.start()
        sim.advance(1000)
        self.assertEqual(sim.phase, FINISHED)
        self.assertEqual(sim.outcome[0], DEFEAT)
        self.assertEqual(sim.convoy.visited[-1], "S")

    def test_time_limit_victory(self):
        sim = simulation(time_limit=30)
        sim.start()
        sim.advance(1000)
        self.assertEqual(sim.outcome[0], VICTORY_RESISTANCE)
        self.assertAlmostEqual(sim.time, 30.0)

    def test_elimination_victory_and_rewards(self):
        sim = simulation(budget=5000)
        for _ in range(2):
            garrison(sim, "P1", "gunner")
        sim.start()
        sim.advance(1000)
        self.assertEqual(sim.outcome[0], VICTORY_ELIMINATION)
        self.assertEqual(sim.budget.earned, 150 + 2 * 100 + 3 * 50)
        self.assertEqual(sim.indicators()["kills"], 6)

    def test_defenders_raise_corridor_weight(self):
        plain = simulation(time_limit=5)
        plain.start()
        first_plain = plain.convoy.decision.edge.id
        guarded = simulation(budget=5000, alpha=5, time_limit=5)
        garrison(guarded, "P1", "sniper")  # P1 watches E-A and E-B
        guarded.towers["P1"].height = 0
        guarded.start()
        self.assertEqual(first_plain, "c1")
        self.assertGreater(guarded.weights["c1"].weight, guarded.weights["c1"].travel_time)

    def test_orders_rejected_after_end(self):
        sim = simulation(time_limit=1)
        sim.start()
        sim.advance(5)
        self.assertFalse(sim.recruit("infantry"))
        self.assertFalse(sim.start())

    def test_clock_independent_of_frame_size(self):
        a, b = simulation(time_limit=50), simulation(time_limit=50)
        a.start()
        b.start()
        for _ in range(500):
            a.advance(0.1)
        b.advance(50)
        self.assertEqual(a.time, b.time)
        self.assertEqual(a.convoy.visited, b.convoy.visited)

    def test_indicators_and_route(self):
        sim = simulation()
        sim.start()
        sim.advance(1)
        info = sim.indicators()
        self.assertEqual(info["machines_alive"], 6)
        self.assertEqual(sim.planned_route()[0], "E")
        self.assertEqual(sim.planned_route()[-1], "S")
        total, route = sim.preview_ground_route("BA", "P1", "foot")
        self.assertEqual(total, 27)


if __name__ == "__main__":
    unittest.main()
