import unittest

from corredor.domain.budget import Budget
from corredor.domain.elevated import BASE, CANDIDATE, TRANSIT, Connection, Position
from corredor.domain.event_log import EventLog
from corredor.domain.networks import ElevatedNetwork
from corredor.domain.tower import Tower
from corredor.domain.units import IDLE, IN_TOWER, IN_TRANSIT, STOPPED
from corredor.logistics.armory import Armory
from corredor.logistics.bridges import BridgeMaintenance
from corredor.logistics.ground import GroundTransport


def world(bridge_resistance=1, alt_route=True):
    #  B --path(4/2)-- M --bridge(6/3)-- T
    #  B ------------ path foot 20 only --------- T   (optional)
    net = ElevatedNetwork()
    net.add_position(Position("B", 1, 1, BASE))
    net.add_position(Position("M", 5, 1, TRANSIT))
    net.add_position(Position("T", 9, 1, CANDIDATE, 2, 5))
    net.add_connection("B", "M", Connection("bm", foot_time=4, moto_time=2))
    net.add_connection("M", "T", Connection("mt", 6, 3, is_bridge=True,
                                            max_resistance=bridge_resistance,
                                            rebuild_time=10))
    if alt_route:
        net.add_connection("B", "T", Connection("bt", foot_time=20))
    log = EventLog()
    soldiers = {}
    towers = {"T": Tower("T", 2)}
    armory = Armory(Budget(1000), "B", soldiers, log)
    ground = GroundTransport(net, towers, soldiers, BridgeMaintenance(net, log), log)
    return net, armory, ground, towers, soldiers


class GroundTransportTest(unittest.TestCase):
    def test_purchase_spawns_at_base(self):
        _, armory, _, _, soldiers = world()
        res = armory.recruit("sniper", 0)
        self.assertTrue(res)
        self.assertEqual((res.payload.position, res.payload.state), ("B", IDLE))
        self.assertEqual(armory.budget.available, 700)
        self.assertFalse(armory.recruit("dragon", 0))

    def test_purchase_never_negative(self):
        _, armory, _, _, _ = world()
        armory.recruit("gunner", 0)
        armory.recruit("gunner", 0)
        self.assertFalse(armory.recruit("infantry", 0))
        self.assertEqual(armory.budget.available, 0)

    def test_foot_transfer_reaches_tower(self):
        _, armory, ground, towers, soldiers = world()
        sid = armory.recruit("infantry", 0).payload.id
        self.assertTrue(ground.request([sid], "T", "foot", 0))
        self.assertEqual(towers["T"].reserved, 1)
        ground.update(5)
        self.assertEqual(soldiers[sid].state, IN_TRANSIT)
        ground.update(10)
        self.assertEqual(soldiers[sid].state, IN_TOWER)
        self.assertEqual((towers["T"].occupants, towers["T"].reserved), ([sid], 0))

    def test_rejections_leave_state_untouched(self):
        _, armory, ground, towers, soldiers = world()
        ids = [armory.recruit("infantry", 0).payload.id for _ in range(4)]
        self.assertFalse(ground.request(ids[:2], "T", "foot", 0))
        self.assertFalse(ground.request(ids[:3], "T", "moto", 0))
        self.assertFalse(ground.request([ids[0]], "NOPE", "foot", 0))
        self.assertFalse(ground.request([ids[0]], "B", "foot", 0))
        self.assertTrue(all(s.state == IDLE for s in soldiers.values()))
        self.assertEqual(towers["T"].reserved, 0)

    def test_capacity_counts_reservations(self):
        _, armory, ground, towers, _ = world()
        ids = [armory.recruit("infantry", 0).payload.id for _ in range(4)]
        self.assertTrue(ground.request(ids[:2], "T", "moto", 0))
        self.assertTrue(ground.request([ids[2]], "T", "foot", 0))
        res = ground.request([ids[3]], "T", "foot", 0)
        self.assertFalse(res)
        self.assertIn("free", res.message)

    def test_moto_wears_and_breaks_bridge_then_reroutes(self):
        net, armory, ground, _, soldiers = world(bridge_resistance=1)
        a, b = (armory.recruit("infantry", 0).payload.id for _ in range(2))
        ground.request([a], "T", "moto", 0)   # crosses bridge at t=5
        ground.request([b], "M", "foot", 0)   # waits at M
        ground.update(5)
        self.assertFalse(net.edge("mt").enabled)
        self.assertEqual(soldiers[a].state, IN_TOWER)  # started crossing earlier
        ground.update(5)
        res = ground.request([b], "T", "foot", 5)
        self.assertTrue(res)  # detours M -> B -> T
        self.assertEqual([e.id for e in res.payload.route], ["bm", "bt"])

    def test_stopped_until_bridge_rebuilt(self):
        net, armory, ground, _, soldiers = world(bridge_resistance=1, alt_route=False)
        a, b = (armory.recruit("infantry", 0).payload.id for _ in range(2))
        ground.request([a], "T", "moto", 0)
        ground.update(1)
        ground.request([b], "T", "foot", 1)   # will reach M at t=5
        ground.update(5)                      # bridge falls at t=5
        self.assertEqual(soldiers[b].state, STOPPED)
        self.assertEqual(soldiers[b].position, "M")
        ground.update(15)                     # rebuilt at t=15
        self.assertTrue(net.edge("mt").enabled)
        self.assertEqual(soldiers[b].state, IN_TRANSIT)
        ground.update(21)
        self.assertEqual(soldiers[b].state, IN_TOWER)


if __name__ == "__main__":
    unittest.main()
