import unittest

from corredor.domain.budget import Budget
from corredor.domain.elevated import BASE, CANDIDATE, Connection, Position
from corredor.domain.event_log import EventLog
from corredor.domain.networks import ElevatedNetwork
from corredor.domain.units import IDLE, REBUILDING
from corredor.logistics.armory import Armory
from corredor.logistics.bridges import BridgeMaintenance
from corredor.logistics.ground import GroundTransport


def world(crew=2):
    net = ElevatedNetwork()
    net.add_position(Position("B", 1, 1, BASE))
    net.add_position(Position("T", 9, 1, CANDIDATE, 1, 5))
    net.add_connection("B", "T", Connection("bt", 6, 3, is_bridge=True,
                                            max_resistance=1, rebuild_time=10,
                                            rebuild_crew=crew))
    log, soldiers = EventLog(), {}
    bridges = BridgeMaintenance(net, log, soldiers, "B")
    armory = Armory(Budget(1000), "B", soldiers, log)
    ground = GroundTransport(net, {}, soldiers, bridges, log)
    return net, bridges, armory, ground, soldiers


class BridgeCrewTest(unittest.TestCase):
    def test_crew_taken_from_idle_soldiers_at_base(self):
        net, bridges, armory, ground, soldiers = world(crew=2)
        rider = armory.recruit("infantry", 0).payload.id
        a, b = (armory.recruit("infantry", 0).payload.id for _ in range(2))
        ground.request([rider], "T", "moto", 0)
        ground.update(3)                       # bridge collapses at t=3
        self.assertEqual(bridges.crews["bt"], sorted([a, b]))
        self.assertTrue(all(soldiers[s].state == REBUILDING for s in (a, b)))
        self.assertFalse(ground.request([a], "T", "foot", 3))  # crew is busy
        ground.update(13)
        self.assertTrue(net.edge("bt").enabled)
        self.assertTrue(all(soldiers[s].state == IDLE for s in (a, b)))

    def test_rebuild_waits_for_enough_soldiers(self):
        net, bridges, armory, ground, soldiers = world(crew=2)
        rider = armory.recruit("infantry", 0).payload.id
        ground.request([rider], "T", "moto", 0)
        ground.update(3)
        self.assertEqual(bridges.waiting, ["bt"])
        armory.recruit("infantry", 5)
        ground.update(5)
        self.assertEqual(bridges.waiting, ["bt"])   # one is not enough
        armory.recruit("infantry", 8)
        ground.update(8)
        self.assertEqual(net.connection("bt").rebuild_done_at, 18)
        ground.update(18)
        self.assertTrue(net.edge("bt").enabled)

    def test_zero_crew_starts_at_once(self):
        net, bridges, armory, ground, _ = world(crew=0)
        rider = armory.recruit("infantry", 0).payload.id
        ground.request([rider], "T", "moto", 0)
        ground.update(3)
        self.assertEqual(net.connection("bt").rebuild_done_at, 13)


if __name__ == "__main__":
    unittest.main()
