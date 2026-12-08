"""Combat resolution between garrisoned soldiers and the convoy.

- Only soldiers inside a tower attack; soldiers in transit never do.
- A soldier that just arrived attacks from the next combat update on.
- Infantry and snipers hit the live machine with the lowest current hit
  points (ties by id). Gunners hit every live machine in range.
- A destroyed machine receives no more hits and pays its reward once.
"""

import math

from corredor.domain.units import ready_after_arrival

EPS = 1e-9


class Shot:
    """One attack, kept for drawing and for the log."""

    __slots__ = ("time", "soldier_id", "tower_id", "targets", "damage", "kills")

    def __init__(self, time, soldier_id, tower_id, targets, damage, kills):
        self.time = time
        self.soldier_id = soldier_id
        self.tower_id = tower_id
        self.targets = targets
        self.damage = damage
        self.kills = kills


def pick_targets(soldier_type, machines):
    alive = [m for m in machines if m.alive]
    if not alive or soldier_type.splash:
        return alive
    return [min(alive, key=lambda m: (m.hp, m.id))]


class CombatSystem:
    def __init__(self, elevated, towers, soldiers, budget, beta, tick, log):
        self.elevated = elevated
        self.towers = towers
        self.soldiers = soldiers
        self.budget = budget
        self.beta = beta
        self.tick = tick
        self.log = log
        self.total_damage = 0
        self.kills = []

    def resolve(self, now, convoy, convoy_xy):
        """All attacks that happen at time `now`. Returns the shots."""
        shots = []
        for tid in sorted(self.towers):
            tower = self.towers[tid]
            pos = self.elevated.position(tid)
            distance = math.hypot(pos.x - convoy_xy[0], pos.y - convoy_xy[1])
            for sid in tower.occupants:
                soldier = self.soldiers[sid]
                if not soldier.can_attack:
                    continue
                if soldier.next_attack_at is None:
                    soldier.next_attack_at = ready_after_arrival(now)
                    continue
                if now + EPS < soldier.next_attack_at:
                    continue
                reach = soldier.type.effective_range(self.beta, tower.height)
                if distance > reach + EPS:
                    continue  # stays ready until something enters its range
                targets = pick_targets(soldier.type, convoy.machines)
                if not targets:
                    return shots
                shots.append(self._fire(now, soldier, tid, targets))
                soldier.next_attack_at = now + soldier.type.period
        return shots

    def _fire(self, now, soldier, tower_id, targets):
        kills = []
        for machine in targets:
            if machine.take_damage(soldier.type.damage):
                kills.append(machine)
        self.total_damage += soldier.type.damage * len(targets)
        for machine in kills:
            if not machine.rewarded:
                machine.rewarded = True
                self.budget.earn(machine.type.reward)
                self.kills.append((now, machine.id))
                self.log.add(now, "kill", f"{machine.id} ({machine.type.name}) "
                             f"destroyed by {soldier.id} from {tower_id}: "
                             f"+{machine.type.reward} budget")
        return Shot(now, soldier.id, tower_id, [m.id for m in targets],
                    soldier.type.damage, [m.id for m in kills])
