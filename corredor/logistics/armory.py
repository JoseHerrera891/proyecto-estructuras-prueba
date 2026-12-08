"""Soldier purchases. New soldiers appear at the base."""

from corredor.domain.catalog import SOLDIER_TYPES
from corredor.domain.event_log import OpResult
from corredor.domain.units import Soldier


class Armory:
    def __init__(self, budget, base_id, soldiers, log, soldier_types=SOLDIER_TYPES):
        self.types = soldier_types  # catalog of the loaded scenario
        self.budget = budget
        self.base_id = base_id
        self.soldiers = soldiers  # shared dict: soldier id -> Soldier
        self.log = log
        self._counter = 0

    def recruit(self, type_key, now):
        kind = self.types.get(type_key)
        if kind is None:
            return OpResult.fail(f"unknown soldier type '{type_key}'")
        if not self.budget.can_afford(kind.cost):
            return OpResult.fail(f"{kind.name} costs {kind.cost}, "
                                 f"only {self.budget.available} available")
        self.budget.spend(kind.cost)
        self._counter += 1
        soldier = Soldier(f"S{self._counter:02d}", kind, self.base_id)
        self.soldiers[soldier.id] = soldier
        self.log.add(now, "purchase",
                     f"{soldier.id} ({kind.name}) bought for {kind.cost}, "
                     f"waiting at base {self.base_id}")
        return OpResult(True, f"{soldier.id} recruited", soldier)
