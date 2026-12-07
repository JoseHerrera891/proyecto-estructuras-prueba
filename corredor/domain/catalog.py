"""Fixed rule tables from the project statement."""

TOWER_CAPACITY = 3
HELICOPTER_CAPACITY = 4
MOTO_CAPACITY = 2
TIME_LIMIT = 300.0


class SoldierType:
    """Static stats of a soldier specialty."""

    __slots__ = ("key", "name", "cost", "damage", "base_range", "frequency", "splash")

    def __init__(self, key, name, cost, damage, base_range, frequency, splash):
        self.key = key
        self.name = name
        self.cost = cost
        self.damage = damage
        self.base_range = base_range
        self.frequency = frequency  # attacks per second
        self.splash = splash  # True: hits every enemy in range

    @property
    def period(self):
        """Seconds between two attacks."""
        return 1.0 / self.frequency

    @property
    def damage_rate(self):
        """Estimated damage per second used by the danger formula."""
        return self.damage * self.frequency

    def effective_range(self, beta, height):
        """R_ef = R_base * (1 + beta * z)."""
        return self.base_range * (1.0 + beta * height)


class EnemyType:
    """Static stats of a convoy machine."""

    __slots__ = ("key", "name", "max_hp", "reward")

    def __init__(self, key, name, max_hp, reward):
        self.key = key
        self.name = name
        self.max_hp = max_hp
        self.reward = reward


SOLDIER_TYPES = {
    "infantry": SoldierType("infantry", "Infantry", 100, 10, 5, 1.0, False),
    "sniper": SoldierType("sniper", "Sniper", 300, 50, 20, 0.5, False),
    "gunner": SoldierType("gunner", "Gunner", 500, 100, 15, 0.2, True),
}

ENEMY_TYPES = {
    "tank": EnemyType("tank", "Tank", 200, 150),
    "truck": EnemyType("truck", "Truck", 100, 100),
    "robot": EnemyType("robot", "Robot soldier", 50, 50),
}
