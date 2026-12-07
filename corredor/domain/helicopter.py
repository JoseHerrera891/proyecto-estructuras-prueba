"""Helicopter transport resource."""

from corredor.domain.catalog import HELICOPTER_CAPACITY


class Helicopter:
    """Carries up to four soldiers at constant speed.

    One operation (pickup, deliveries of surplus, optional return to base)
    consumes a single use.
    """

    def __init__(self, heli_id, speed, cost, max_uses, home,
                 capacity=HELICOPTER_CAPACITY):
        if speed <= 0:
            raise ValueError("helicopter speed must be positive")
        self.id = heli_id
        self.speed = speed
        self.cost = cost
        self.max_uses = max_uses
        self.uses = 0
        self.capacity = capacity
        self.home = home
        self.busy = False
        self.location = home  # vertex id while parked

    @property
    def uses_left(self):
        return self.max_uses - self.uses

    @property
    def is_available(self):
        return not self.busy and self.uses_left > 0

    def flight_time(self, distance):
        return distance / self.speed
