"""In-memory scenario produced by the loader."""

from corredor.domain.catalog import ENEMY_TYPES, SOLDIER_TYPES, TIME_LIMIT


class Params:
    """Execution parameters of a scenario.

    budget      initial money
    k_max       maximum number of towers K (> 0)
    d0          reference time D0 of the tower score (> 0)
    alpha       danger-to-time coefficient of w(e) (>= 0)
    beta        height factor of the effective range (>= 0)
    time_limit  seconds of resistance needed to win
    tick        combat/movement update step of the logical clock
    """

    DEFAULTS = {
        "budget": 1000,
        "k_max": 3,
        "d0": 30.0,
        "alpha": 1.0,
        "beta": 0.0,
        "time_limit": TIME_LIMIT,
        "tick": 0.1,
    }

    def __init__(self, **values):
        for key, default in self.DEFAULTS.items():
            setattr(self, key, values.get(key, default))

    def as_dict(self):
        return {key: getattr(self, key) for key in self.DEFAULTS}


class HelicopterSpec:
    __slots__ = ("id", "speed", "cost", "max_uses")

    def __init__(self, heli_id, speed, cost, max_uses):
        self.id = heli_id
        self.speed = speed
        self.cost = cost
        self.max_uses = max_uses


class Scenario:
    """Both graphs plus convoy composition and parameters."""

    def __init__(self, name, elevated, maze, params, convoy, helicopters,
                 source=None, soldier_types=None, enemy_types=None):
        self.name = name
        self.elevated = elevated
        self.maze = maze
        self.params = params
        self.convoy = convoy  # enemy type key -> count
        self.helicopters = helicopters
        self.source = source
        # Unit stats; default to the statement tables when the JSON omits them.
        self.soldier_types = soldier_types or dict(SOLDIER_TYPES)
        self.enemy_types = enemy_types or dict(ENEMY_TYPES)
