"""Ground transfers on G_E: one soldier on foot, one or two by motorbike.

A request is validated completely before anything changes. Accepted
transfers reserve capacity in the destination tower and then advance leg
by leg (one edge per leg) on the logical clock.
"""

from corredor.domain.catalog import MOTO_CAPACITY
from corredor.domain.elevated import FOOT, MOTO
from corredor.domain.event_log import OpResult
from corredor.domain.units import IDLE, IN_TOWER, IN_TRANSIT, STOPPED, ready_after_arrival
from corredor.logistics.routing import ground_route

ORDERABLE = (IDLE, IN_TOWER)


class Transfer:
    def __init__(self, transfer_id, soldier_ids, mode, origin, destination,
                 route, reserved):
        self.id = transfer_id
        self.soldier_ids = soldier_ids
        self.mode = mode
        self.origin = origin
        self.destination = destination
        self.route = route          # remaining planned edges, route[0] = current leg
        self.reserved = reserved    # slots reserved in the destination tower
        self.vertex = origin        # last vertex reached
        self.leg_start = None
        self.leg_end = None
        self.stopped = False

    @property
    def current_edge(self):
        return self.route[0] if self.route and not self.stopped else None

    def position(self, elevated, now):
        """Interpolated (x, y) for drawing."""
        here = elevated.position(self.vertex)
        edge = self.current_edge
        if edge is None or self.leg_end is None:
            return (here.x, here.y)
        there = elevated.position(edge.other(self.vertex))
        span = max(self.leg_end - self.leg_start, 1e-9)
        f = min(1.0, max(0.0, (now - self.leg_start) / span))
        return (here.x + (there.x - here.x) * f, here.y + (there.y - here.y) * f)


def validate_group(soldiers, soldier_ids, orderable=ORDERABLE):
    """Common checks for any transport. Returns (origin, error message)."""
    if not soldier_ids:
        return None, "no soldiers selected"
    if len(set(soldier_ids)) != len(soldier_ids):
        return None, "a soldier was selected twice"
    origins = set()
    for sid in soldier_ids:
        soldier = soldiers.get(sid)
        if soldier is None:
            return None, f"unknown soldier '{sid}'"
        if soldier.state not in orderable:
            return None, f"{sid} is {soldier.state} and cannot take orders"
        origins.add(soldier.position)
    if len(origins) != 1:
        return None, "selected soldiers are not at the same position"
    return origins.pop(), None


class GroundTransport:
    def __init__(self, elevated, towers, soldiers, bridges, log):
        self.elevated = elevated
        self.towers = towers
        self.soldiers = soldiers
        self.bridges = bridges
        self.log = log
        self.transfers = []
        self._counter = 0

    def request(self, soldier_ids, destination, mode, now):
        soldier_ids = list(soldier_ids)
        if mode not in (FOOT, MOTO):
            return OpResult.fail(f"unknown transport mode '{mode}'")
        if mode == FOOT and len(soldier_ids) != 1:
            return OpResult.fail("on foot exactly one soldier moves per order")
        if mode == MOTO and not 1 <= len(soldier_ids) <= MOTO_CAPACITY:
            return OpResult.fail("a motorbike carries one or two soldiers")
        origin, error = validate_group(self.soldiers, soldier_ids)
        if error:
            return OpResult.fail(error)
        if not self.elevated.has_vertex(destination):
            return OpResult.fail(f"unknown destination '{destination}'")
        if origin == destination:
            return OpResult.fail("origin and destination are the same")
        total, route = ground_route(self.elevated, origin, destination, mode)
        if route is None:
            return OpResult.fail(f"no {mode} route from {origin} to {destination}")
        tower = self.towers.get(destination)
        if tower is not None and tower.free_slots < len(soldier_ids):
            return OpResult.fail(f"tower {destination} has {tower.free_slots} free "
                                 f"slots (occupants + reservations)")
        return self._accept(soldier_ids, origin, destination, mode, route, total, now)

    def _accept(self, soldier_ids, origin, destination, mode, route, total, now):
        tower = self.towers.get(destination)
        reserved = 0
        if tower is not None:
            tower.reserve(len(soldier_ids))
            reserved = len(soldier_ids)
        origin_tower = self.towers.get(origin)
        for sid in soldier_ids:
            soldier = self.soldiers[sid]
            if soldier.state == IN_TOWER and origin_tower is not None:
                origin_tower.leave(sid)
            soldier.state = IN_TRANSIT
            soldier.position = None
        self._counter += 1
        transfer = Transfer(f"G{self._counter:02d}", soldier_ids, mode, origin,
                            destination, route, reserved)
        self._start_leg(transfer, now)
        self.transfers.append(transfer)
        path = " -> ".join(self._route_vertices(origin, route))
        self.log.add(now, "move", f"{transfer.id}: {', '.join(soldier_ids)} by {mode} "
                     f"{path} (est. {total:.1f}s)")
        return OpResult(True, f"transfer {transfer.id} accepted", transfer)

    @staticmethod
    def _route_vertices(start, route):
        vertices = [start]
        for edge in route:
            vertices.append(edge.other(vertices[-1]))
        return vertices

    def _start_leg(self, transfer, start_time):
        edge = transfer.route[0]
        transfer.leg_start = start_time
        transfer.leg_end = start_time + edge.data.time_for(transfer.mode)

    # ---- clock driven progress -------------------------------------------
    def update(self, now):
        """Advance every transfer up to `now` and handle bridge rebuilds."""
        if self.bridges.update(now):
            self.retry_stopped(now)
        for transfer in list(self.transfers):
            while not transfer.stopped and transfer.leg_end <= now + 1e-9:
                if self._finish_leg(transfer):
                    break

    def _finish_leg(self, transfer):
        """Close the current leg. Returns True when the transfer ended."""
        edge = transfer.route.pop(0)
        at = transfer.leg_end
        transfer.vertex = edge.other(transfer.vertex)
        if transfer.mode == MOTO:
            self.bridges.register_crossing(edge.id, at)
        if transfer.vertex == transfer.destination:
            self._land(transfer, at)
            return True
        if any(not e.enabled for e in transfer.route):
            # A bridge ahead fell: replan from this vertex before entering.
            self._replan(transfer, at, "route blocked by a destroyed bridge")
            if transfer.stopped:
                return True
        self._start_leg(transfer, at)
        return False

    def _replan(self, transfer, now, why):
        total, route = ground_route(self.elevated, transfer.vertex,
                                    transfer.destination, transfer.mode)
        if route is None:
            transfer.stopped = True
            transfer.leg_end = None
            for sid in transfer.soldier_ids:
                self.soldiers[sid].state = STOPPED
                self.soldiers[sid].position = transfer.vertex
            self.log.add(now, "move", f"{transfer.id} stopped at {transfer.vertex}: "
                         f"{why}, no alternative route")
            return
        transfer.route = route
        path = " -> ".join(self._route_vertices(transfer.vertex, route))
        self.log.add(now, "move", f"{transfer.id} rerouted ({why}): {path} "
                     f"(est. {total:.1f}s)")

    def retry_stopped(self, now):
        """Connectivity changed: stopped transfers look for a route again."""
        for transfer in self.transfers:
            if not transfer.stopped:
                continue
            transfer.stopped = False
            self._replan(transfer, now, "connectivity restored")
            if not transfer.stopped:
                for sid in transfer.soldier_ids:
                    self.soldiers[sid].state = IN_TRANSIT
                    self.soldiers[sid].position = None
                self._start_leg(transfer, now)

    def _land(self, transfer, at):
        tower = self.towers.get(transfer.destination)
        for sid in transfer.soldier_ids:
            soldier = self.soldiers[sid]
            soldier.position = transfer.destination
            if tower is not None:
                tower.arrive(sid, reserved=True)
                soldier.state = IN_TOWER
                soldier.next_attack_at = ready_after_arrival(at)
            else:
                soldier.state = IDLE
        self.transfers.remove(transfer)
        where = "garrisoned in tower" if tower else "arrived at"
        self.log.add(at, "move", f"{transfer.id}: {', '.join(transfer.soldier_ids)} "
                     f"{where} {transfer.destination}")
