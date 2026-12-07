"""Tower occupancy with capacity reservations."""

from corredor.domain.catalog import TOWER_CAPACITY


class Tower:
    """Garrison on a selected G_E position.

    Invariant: len(occupants) + reserved <= capacity. A reservation is made
    when a transfer is accepted and turned into occupancy on arrival, so
    simultaneous transfers can never overfill the tower.
    """

    def __init__(self, position_id, height, capacity=TOWER_CAPACITY):
        self.position_id = position_id
        self.height = height
        self.capacity = capacity
        self.occupants = []
        self.reserved = 0

    @property
    def free_slots(self):
        return self.capacity - len(self.occupants) - self.reserved

    def reserve(self, count=1):
        if count <= 0 or count > self.free_slots:
            return False
        self.reserved += count
        return True

    def cancel_reservation(self, count=1):
        if count > self.reserved:
            raise ValueError("cancelling more reservations than held")
        self.reserved -= count

    def arrive(self, soldier_id, reserved=True):
        """Place a soldier. With reserved=True it consumes one reservation."""
        if reserved:
            self.cancel_reservation(1)
        elif self.free_slots <= 0:
            raise ValueError(f"tower {self.position_id} is full")
        self.occupants.append(soldier_id)

    def leave(self, soldier_id):
        self.occupants.remove(soldier_id)
