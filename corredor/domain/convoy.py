"""Convoy formation: every live machine shares one position and route."""

from corredor.domain.catalog import ENEMY_TYPES
from corredor.domain.units import Machine

SPAWN_ORDER = ("tank", "truck", "robot")


def build_machines(counts, enemy_types=ENEMY_TYPES):
    """Machines with ids M01, M02... in tank, truck, robot order."""
    machines, n = [], 0
    for key in SPAWN_ORDER:
        for _ in range(counts.get(key, 0)):
            n += 1
            machines.append(Machine(f"M{n:02d}", enemy_types[key]))
    return machines


class Convoy:
    """Compact formation moving on G_M; no overtaking or collisions."""

    def __init__(self, machines, entrance):
        self.machines = machines
        self.node = entrance      # vertex where it stands, None while moving
        self.previous = None      # vertex it came from
        self.edge = None          # corridor being walked
        self.origin = None        # start vertex of that corridor
        self.elapsed = 0.0        # seconds spent on the current corridor
        self.carry = 0.0          # part of the last tick left after arriving
        self.decision = None      # last RouteDecision
        self.visited = [entrance]

    def alive(self):
        return [m for m in self.machines if m.alive]

    @property
    def destroyed(self):
        return not self.alive()

    @property
    def moving(self):
        return self.edge is not None

    def start(self, decision):
        """Leave the current node along decision.edge."""
        self.decision = decision
        self.edge = decision.edge
        self.origin = self.node
        self.node = None
        # The decision is taken at the end of the tick, but the convoy arrived
        # earlier inside it: that leftover time is already spent walking.
        self.elapsed = self.carry
        self.carry = 0.0

    def progress(self):
        if not self.moving:
            return 0.0
        return min(1.0, self.elapsed / self.edge.data.travel_time)

    def advance(self, dt):
        """Move dt seconds. Returns the node reached, or None."""
        if not self.moving:
            return None
        self.elapsed += dt
        travel = self.edge.data.travel_time
        if self.elapsed + 1e-9 < travel:
            return None
        arrived = self.edge.other(self.origin)
        self.previous = self.origin
        self.node = arrived
        self.edge = None
        self.origin = None
        self.carry = max(0.0, self.elapsed - travel)
        self.elapsed = 0.0
        self.visited.append(arrived)
        return arrived

    def position(self, maze):
        if not self.moving:
            n = maze.node(self.node)
            return (n.x, n.y)
        return maze.point_on(self.edge, self.origin, self.progress())
