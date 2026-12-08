import unittest

from corredor.domain.budget import Budget
from corredor.domain.catalog import SOLDIER_TYPES
from corredor.domain.convoy import Convoy, build_machines
from corredor.domain.elevated import BASE, CANDIDATE, Position
from corredor.domain.event_log import EventLog
from corredor.domain.networks import ElevatedNetwork
from corredor.domain.tower import Tower
from corredor.domain.units import IN_TOWER, IN_TRANSIT, Soldier, ready_after_arrival
from corredor.sim.combat import CombatSystem


def setup(kind, convoy_counts, height=0.0, beta=0.0):
    net = ElevatedNetwork()
    net.add_position(Position("B", 1, 1, BASE))
    net.add_position(Position("T", 10, 10, CANDIDATE, height, 5))
    tower = Tower("T", height)
    soldier = Soldier("S01", SOLDIER_TYPES[kind], "T")
    soldier.state = IN_TOWER
    tower.arrive("S01", reserved=False)
    budget = Budget(0)
    combat = CombatSystem(net, {"T": tower}, {"S01": soldier}, budget, beta,
                          0.1, EventLog())
    convoy = Convoy(build_machines(convoy_counts), "E")
    return combat, convoy, soldier, budget


class CombatTest(unittest.TestCase):
    def test_waits_one_update_after_arrival(self):
        combat, convoy, _, _ = setup("infantry", {"robot": 1})
        self.assertEqual(combat.resolve(0.0, convoy, (10, 12)), [])
        self.assertEqual(len(combat.resolve(0.1, convoy, (10, 12))), 1)

    def test_arrival_inside_a_tick_attacks_at_its_end(self):
        combat, convoy, soldier, _ = setup("infantry", {"robot": 1})
        soldier.next_attack_at = ready_after_arrival(0.05)
        self.assertEqual(len(combat.resolve(0.1, convoy, (10, 12))), 1)

    def test_arrival_on_the_update_waits_for_the_next(self):
        combat, convoy, soldier, _ = setup("infantry", {"robot": 1})
        soldier.next_attack_at = ready_after_arrival(0.1)
        self.assertEqual(combat.resolve(0.1, convoy, (10, 12)), [])
        self.assertEqual(len(combat.resolve(0.2, convoy, (10, 12))), 1)

    def test_frequency(self):
        combat, convoy, _, _ = setup("infantry", {"tank": 1})
        hits = 0
        for i in range(31):  # 0.0 .. 3.0 s
            hits += len(combat.resolve(round(i * 0.1, 1), convoy, (10, 12)))
        self.assertEqual(hits, 3)  # at 0.1, 1.1, 2.1

    def test_out_of_range(self):
        combat, convoy, _, _ = setup("infantry", {"robot": 1})
        combat.resolve(0.0, convoy, (10, 30))
        self.assertEqual(combat.resolve(0.1, convoy, (10, 30)), [])

    def test_height_extends_range(self):
        combat, convoy, _, _ = setup("infantry", {"robot": 1}, height=2, beta=0.5)
        combat.resolve(0.0, convoy, (10, 19))   # range 5 * (1 + 1) = 10
        self.assertEqual(len(combat.resolve(0.1, convoy, (10, 19))), 1)

    def test_single_target_lowest_hp_then_id(self):
        combat, convoy, _, _ = setup("sniper", {"truck": 2, "robot": 1})
        convoy.machines[0].hp = 40  # truck M01 now weaker than robot M03 (50)
        combat.resolve(0.0, convoy, (10, 12))
        shot = combat.resolve(0.1, convoy, (10, 12))[0]
        self.assertEqual(shot.targets, ["M01"])

    def test_gunner_splash_and_single_reward(self):
        combat, convoy, _, budget = setup("gunner", {"robot": 3})
        combat.resolve(0.0, convoy, (10, 12))
        shot = combat.resolve(0.1, convoy, (10, 12))[0]
        self.assertEqual(sorted(shot.kills), ["M01", "M02", "M03"])
        self.assertEqual(budget.available, 150)
        self.assertTrue(convoy.destroyed)
        self.assertEqual(combat.resolve(5.1, convoy, (10, 12)), [])
        self.assertEqual(budget.available, 150)

    def test_soldier_in_transit_never_attacks(self):
        combat, convoy, soldier, _ = setup("infantry", {"robot": 1})
        soldier.state = IN_TRANSIT
        combat.resolve(0.0, convoy, (10, 12))
        self.assertEqual(combat.resolve(0.1, convoy, (10, 12)), [])


if __name__ == "__main__":
    unittest.main()
