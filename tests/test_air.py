import unittest

from corredor.domain.budget import Budget
from corredor.domain.elevated import BASE, CANDIDATE, HELIPORT, Position
from corredor.domain.event_log import EventLog
from corredor.domain.helicopter import Helicopter
from corredor.domain.networks import ElevatedNetwork
from corredor.domain.tower import Tower
from corredor.domain.units import IDLE, IN_TOWER, IN_TRANSIT
from corredor.logistics.air import AirTransport
from corredor.logistics.armory import Armory


def world(budget=2000, uses=2):
    # Base at (10,10); towers on a line to the right, heliport above.
    net = ElevatedNetwork()
    net.add_position(Position("B", 10, 10, BASE))
    net.add_position(Position("T1", 30, 10, CANDIDATE, 1, 5))
    net.add_position(Position("T2", 50, 10, CANDIDATE, 1, 5))
    net.add_position(Position("T3", 40, 10, CANDIDATE, 1, 5))
    net.add_position(Position("H", 10, 30, HELIPORT))
    towers = {t: Tower(t, 1) for t in ("T1", "T2", "T3")}
    log = EventLog()
    soldiers = {}
    money = Budget(budget)
    armory = Armory(money, "B", soldiers, log)
    helis = {"X": Helicopter("X", 10, 200, uses, "B")}
    air = AirTransport(net, towers, soldiers, money, helis, log)
    return air, armory, towers, soldiers, money


def buy(armory, n):
    return [armory.recruit("infantry", 0).payload.id for _ in range(n)]


class AirTransportTest(unittest.TestCase):
    def test_simple_delivery_and_return(self):
        air, armory, towers, soldiers, money = world()
        ids = buy(armory, 2)
        self.assertTrue(air.request("X", ids, "T1", 0))
        self.assertEqual((money.reserved, air.helicopters["X"].uses), (200, 1))
        air.update(1.9)                 # pickup at base (t=0), T1 at t=2
        self.assertEqual(soldiers[ids[0]].state, IN_TRANSIT)
        air.update(2)
        self.assertEqual(sorted(towers["T1"].occupants), sorted(ids))
        air.update(4)                   # back at base
        self.assertFalse(air.helicopters["X"].busy)
        self.assertEqual((money.reserved, money.spent), (0, 2 * 100 + 200))

    def test_surplus_goes_to_nearest_tower(self):
        air, armory, towers, soldiers, _ = world()
        towers["T1"].reserve(2)         # only one free slot in T1
        ids = buy(armory, 4)
        air.request("X", ids, "T1", 0)
        air.update(100)
        self.assertEqual(len(towers["T1"].occupants), 1)
        # From T1 (x=30): T3 at 10 units is nearer than T2 at 20 units.
        self.assertEqual(len(towers["T3"].occupants), 3)
        self.assertEqual(towers["T2"].occupants, [])
        self.assertTrue(all(soldiers[s].state == IN_TOWER for s in ids))

    def test_uses_room_freed_during_the_flight(self):
        air, armory, towers, soldiers, _ = world()
        towers["T2"].reserve(3)              # T2 full when the flight departs
        for other in ("T1", "T3"):
            towers[other].reserve(3)
        ids = buy(armory, 2)
        air.request("X", ids, "T2", 0)
        air.update(1)
        towers["T2"].cancel_reservation(2)   # two slots free up mid flight
        air.update(100)
        self.assertEqual(sorted(towers["T2"].occupants), sorted(ids))
        self.assertTrue(all(soldiers[s].state == IN_TOWER for s in ids))

    def test_unplaced_soldiers_return_to_base(self):
        air, armory, towers, soldiers, _ = world()
        for tower in towers.values():
            tower.reserve(3)
        ids = buy(armory, 2)
        air.request("X", ids, "T1", 0)
        air.update(100)
        self.assertTrue(all(soldiers[s].state == IDLE for s in ids))
        self.assertTrue(all(soldiers[s].position == "B" for s in ids))

    def test_non_tower_destination_drops_everyone(self):
        air, armory, _, soldiers, _ = world()
        ids = buy(armory, 3)
        air.request("X", ids, "H", 0)
        air.update(100)
        self.assertTrue(all(soldiers[s].position == "H" for s in ids))

    def test_rejections(self):
        air, armory, _, soldiers, money = world(budget=500, uses=1)
        ids = buy(armory, 5)            # spends all 500
        self.assertFalse(air.request("X", ids, "T1", 0))        # 5 > 4
        self.assertFalse(air.request("X", ids[:1], "T1", 0))    # no money
        money.earn(400)
        self.assertFalse(air.request("Y", ids[:1], "T1", 0))
        self.assertFalse(air.request("X", ids[:1], "B", 0))
        self.assertTrue(air.request("X", ids[:1], "T1", 0))
        self.assertFalse(air.request("X", ids[1:2], "T1", 0))   # busy
        air.update(100)
        self.assertFalse(air.request("X", ids[1:2], "T1", 100))  # no uses
        self.assertEqual(money.available, 200)

    def test_simultaneous_flights_never_overfill(self):
        air, armory, towers, _, _ = world()
        air.helicopters["Y"] = Helicopter("Y", 10, 200, 2, "B")
        a, b = buy(armory, 3), buy(armory, 3)
        air.request("X", a, "T2", 0)
        air.request("Y", b, "T2", 0)
        air.update(100)
        self.assertEqual(len(towers["T2"].occupants), 3)
        total = sum(len(t.occupants) for t in towers.values())
        self.assertEqual(total, 6)
        self.assertTrue(all(len(t.occupants) <= 3 for t in towers.values()))


class FleetTest(unittest.TestCase):
    def test_fleet_from_scenario(self):
        from corredor.logistics.air import build_fleet
        from corredor.scenario.loader import load_scenario
        from tests.test_loader import ADVANCED
        scenario = load_scenario(ADVANCED)
        fleet = build_fleet(scenario.helicopters, scenario.elevated.base_id)
        self.assertEqual(sorted(fleet), ["HX-1", "HX-2"])
        self.assertTrue(all(h.location == "BASE" and h.is_available
                            for h in fleet.values()))


if __name__ == "__main__":
    unittest.main()
