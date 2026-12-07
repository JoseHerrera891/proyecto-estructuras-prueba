"""Entities of the elevated graph G_E: positions and connections."""

import math

BASE = "base"
CANDIDATE = "candidate"
TRANSIT = "transit"
HELIPORT = "heliport"
POSITION_KINDS = (BASE, CANDIDATE, TRANSIT, HELIPORT)

FOOT = "foot"
MOTO = "moto"


class Position:
    """Vertex payload of G_E."""

    __slots__ = ("id", "x", "y", "kind", "height", "watch_radius")

    def __init__(self, pos_id, x, y, kind, height=0.0, watch_radius=0.0):
        self.id = pos_id
        self.x = x
        self.y = y
        self.kind = kind
        self.height = height
        self.watch_radius = watch_radius

    @property
    def is_candidate(self):
        return self.kind == CANDIDATE

    def distance_to(self, x, y):
        return math.hypot(self.x - x, self.y - y)


class Connection:
    """Edge payload of G_E: a path or a bridge.

    A missing travel time means that transport mode is not allowed.
    A bridge loses one resistance point each time a motorbike finishes
    crossing it; at zero it is destroyed until it is rebuilt.
    """

    __slots__ = ("id", "foot_time", "moto_time", "is_bridge", "max_resistance",
                 "resistance", "rebuild_time", "rebuild_crew", "destroyed",
                 "rebuild_done_at")

    def __init__(self, conn_id, foot_time=None, moto_time=None, is_bridge=False,
                 max_resistance=0, rebuild_time=0.0, rebuild_crew=0):
        self.id = conn_id
        self.foot_time = foot_time
        self.moto_time = moto_time
        self.is_bridge = is_bridge
        self.max_resistance = max_resistance
        self.resistance = max_resistance
        self.rebuild_time = rebuild_time
        self.rebuild_crew = rebuild_crew
        self.destroyed = False
        self.rebuild_done_at = None

    def allows(self, mode):
        return self.time_for(mode) is not None

    def time_for(self, mode):
        return self.foot_time if mode == FOOT else self.moto_time

    def wear(self):
        """Register a finished motorbike crossing. True if it just collapsed."""
        if not self.is_bridge or self.destroyed:
            return False
        self.resistance -= 1
        if self.resistance <= 0:
            self.resistance = 0
            self.destroyed = True
            return True
        return False

    def rebuild(self):
        self.resistance = self.max_resistance
        self.destroyed = False
        self.rebuild_done_at = None
