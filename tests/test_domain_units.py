import unittest

from corredor.domain.budget import Budget, InsufficientFunds
from corredor.domain.catalog import ENEMY_TYPES, SOLDIER_TYPES
from corredor.domain.tower import Tower
from corredor.domain.units import IN_TOWER, Machine, Soldier


class CatalogTest(unittest.TestCase):
    def test_effective_range(self):
        sniper = SOLDIER_TYPES["sniper"]
        self.assertAlmostEqual(sniper.effective_range(0.1, 5), 30.0)
        self.assertAlmostEqual(sniper.effective_range(0.0, 5), 20.0)

    def test_damage_rate(self):
        self.assertAlmostEqual(SOLDIER_TYPES["gunner"].damage_rate, 20.0)
        self.assertAlmostEqual(SOLDIER_TYPES["infantry"].period, 1.0)


class MachineTest(unittest.TestCase):
    def test_kill_reported_once(self):
        m = Machine("t1", ENEMY_TYPES["robot"])
        self.assertFalse(m.take_damage(30))
        self.assertTrue(m.take_damage(30))
        self.assertFalse(m.alive)
        self.assertFalse(m.take_damage(30))
        self.assertEqual(m.hp, 0)


class SoldierTest(unittest.TestCase):
    def test_only_garrisoned_attack(self):
        s = Soldier("s1", SOLDIER_TYPES["infantry"], "B")
        self.assertFalse(s.can_attack)
        s.state = IN_TOWER
        self.assertTrue(s.can_attack)


class TowerTest(unittest.TestCase):
    def test_reservations_respect_capacity(self):
        t = Tower("P1", 2.0)
        self.assertTrue(t.reserve(2))
        self.assertFalse(t.reserve(2))
        self.assertTrue(t.reserve(1))
        self.assertEqual(t.free_slots, 0)
        t.arrive("s1")
        self.assertEqual((len(t.occupants), t.reserved), (1, 2))

    def test_direct_arrival_when_full(self):
        t = Tower("P1", 0.0, capacity=1)
        t.arrive("s1", reserved=False)
        with self.assertRaises(ValueError):
            t.arrive("s2", reserved=False)
        t.leave("s1")
        self.assertEqual(t.free_slots, 1)


class BudgetTest(unittest.TestCase):
    def test_never_negative(self):
        b = Budget(250)
        b.spend(100)
        with self.assertRaises(InsufficientFunds):
            b.spend(200)
        self.assertEqual(b.available, 150)

    def test_reserve_commit_release(self):
        b = Budget(500)
        b.reserve(300)
        self.assertEqual((b.available, b.reserved), (200, 300))
        b.commit(100)
        b.release(200)
        self.assertEqual((b.available, b.reserved, b.spent), (400, 0, 100))

    def test_earn(self):
        b = Budget(0)
        b.earn(150)
        self.assertTrue(b.can_afford(150))


if __name__ == "__main__":
    unittest.main()
