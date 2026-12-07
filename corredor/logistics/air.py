"""Helicopter operations with surplus distribution.

One operation = fly to pickup, load up to four soldiers, fly to the
destination, unload as many as the tower admits (free slots already
discount other reservations), carry the surplus to the nearest towers by
euclidean distance (ties by id) and finally return to the base, dropping
there whoever could not be placed. The whole tour costs one use.

Design decisions:
- the fixed cost is reserved when the flight is authorised and committed
  when the operation ends;
- soldiers are committed to the flight once it is accepted: they leave
  their tower and stop attacking while they wait for the pickup;
- before flying to a tower, the helicopter reserves the slots it intends
  to fill there, so simultaneous flights cannot overfill it.
"""

from corredor.domain.event_log import OpResult
from corredor.domain.units import IDLE, IN_TOWER, IN_TRANSIT
from corredor.logistics.ground import validate_group

PICKUP, DELIVER, RETURN = "pickup", "deliver", "return"


class Flight:
    def __init__(self, flight_id, heli, soldier_ids, pickup, destination):
        self.id = flight_id
        self.heli = heli
        self.waiting = list(soldier_ids)   # still at the pickup point
        self.aboard = []
        self.pickup = pickup
        self.destination = destination
        self.visited = set()
        self.phase = None
        self.target = None                 # vertex of the current leg
        self.reserved_at_target = 0
        self.from_vertex = heli.location
        self.leg_start = None
        self.leg_end = None
        self.stops = []                    # (vertex, unloaded ids) history

    def position(self, elevated, now):
        a = elevated.position(self.from_vertex)
        b = elevated.position(self.target)
        span = self.leg_end - self.leg_start
        f = 1.0 if span <= 0 else min(1.0, max(0.0, (now - self.leg_start) / span))
        return (a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f)


class AirTransport:
    def __init__(self, elevated, towers, soldiers, budget, helicopters, log):
        self.elevated = elevated
        self.towers = towers
        self.soldiers = soldiers
        self.budget = budget
        self.helicopters = helicopters  # id -> Helicopter
        self.log = log
        self.flights = []
        self._counter = 0

    def request(self, heli_id, soldier_ids, destination, now):
        soldier_ids = list(soldier_ids)
        heli = self.helicopters.get(heli_id)
        if heli is None:
            return OpResult.fail(f"unknown helicopter '{heli_id}'")
        if heli.busy:
            return OpResult.fail(f"{heli_id} is already flying")
        if heli.uses_left <= 0:
            return OpResult.fail(f"{heli_id} has no uses left")
        if not 1 <= len(soldier_ids) <= heli.capacity:
            return OpResult.fail(f"a helicopter carries 1 to {heli.capacity} soldiers")
        pickup, error = validate_group(self.soldiers, soldier_ids)
        if error:
            return OpResult.fail(error)
        if not self.elevated.has_vertex(destination):
            return OpResult.fail(f"unknown destination '{destination}'")
        if pickup == destination:
            return OpResult.fail("pickup and destination are the same")
        if not self.budget.can_afford(heli.cost):
            return OpResult.fail(f"flight costs {heli.cost}, "
                                 f"only {self.budget.available} available")
        return self._accept(heli, soldier_ids, pickup, destination, now)

    def _accept(self, heli, soldier_ids, pickup, destination, now):
        self.budget.reserve(heli.cost)
        heli.uses += 1
        heli.busy = True
        pickup_tower = self.towers.get(pickup)
        for sid in soldier_ids:
            soldier = self.soldiers[sid]
            if soldier.state == IN_TOWER and pickup_tower is not None:
                pickup_tower.leave(sid)
            soldier.state = IN_TRANSIT
        self._counter += 1
        flight = Flight(f"F{self._counter:02d}", heli, soldier_ids, pickup, destination)
        self.flights.append(flight)
        self.log.add(now, "flight", f"{flight.id}: {heli.id} authorised "
                     f"({heli.cost} reserved, use {heli.uses}/{heli.max_uses}) "
                     f"pickup {pickup} -> {destination}")
        self._fly(flight, PICKUP, pickup, now)
        return OpResult(True, f"flight {flight.id} accepted", flight)

    def _fly(self, flight, phase, target, now):
        flight.phase = phase
        flight.from_vertex = flight.heli.location
        flight.target = target
        distance = self.elevated.distance(flight.from_vertex, target)
        flight.leg_start = now
        flight.leg_end = now + flight.heli.flight_time(distance)
        flight.heli.location = None
