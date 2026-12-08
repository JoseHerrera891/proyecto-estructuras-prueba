"""Mobile units: soldiers and convoy machines."""

# Soldier states
IDLE = "idle"            # standing on a G_E vertex, not inside a tower
IN_TOWER = "in_tower"    # garrisoned, able to attack
IN_TRANSIT = "in_transit"
STOPPED = "stopped"      # waiting on a vertex because no route exists
REBUILDING = "rebuilding"  # part of a bridge rebuild crew, busy until it ends

# A soldier may attack from the first combat update strictly after it arrived.
ARRIVAL_GAP = 1e-6


def ready_after_arrival(arrival_time):
    """next_attack_at for a soldier that has just entered a tower."""
    return arrival_time + ARRIVAL_GAP


class Soldier:
    """A purchased defender. It occupies exactly one place at a time."""

    __slots__ = ("id", "type", "state", "position", "next_attack_at")

    def __init__(self, soldier_id, soldier_type, position):
        self.id = soldier_id
        self.type = soldier_type
        self.state = IDLE
        self.position = position  # vertex id, None while flying/moving
        self.next_attack_at = None

    @property
    def can_attack(self):
        return self.state == IN_TOWER

    @property
    def is_available(self):
        """Ready to receive a new movement order."""
        return self.state in (IDLE, IN_TOWER, STOPPED)

    def __repr__(self):
        return f"Soldier({self.id}, {self.type.key}, {self.state}@{self.position})"


class Machine:
    """One convoy machine with its own identity and hit points."""

    __slots__ = ("id", "type", "hp", "alive", "rewarded")

    def __init__(self, machine_id, enemy_type):
        self.id = machine_id
        self.type = enemy_type
        self.hp = enemy_type.max_hp
        self.alive = True
        self.rewarded = False

    def take_damage(self, amount):
        """Apply damage. Returns True only on the hit that destroys it."""
        if not self.alive:
            return False
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            return True
        return False

    def __repr__(self):
        return f"Machine({self.id}, {self.type.key}, {self.hp}hp)"
