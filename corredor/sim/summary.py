"""Battle summary for the result screen (pure data, no pygame)."""


class MachineRow:
    __slots__ = ("id", "kind", "hp", "max_hp", "destroyed_at")

    def __init__(self, machine_id, kind, hp, max_hp, destroyed_at):
        self.id = machine_id
        self.kind = kind
        self.hp = hp
        self.max_hp = max_hp
        self.destroyed_at = destroyed_at  # None while alive


def battle_summary(sim):
    info = sim.indicators()
    killed_at = dict((mid, t) for t, mid in sim.combat.kills)
    machines = [MachineRow(m.id, m.type.name, m.hp, m.type.max_hp, killed_at.get(m.id))
                for m in sim.convoy.machines]
    bridge_events = [e.message for e in sim.log.of_kind("bridge")]
    outcome, reason = sim.outcome or ("In progress", "the battle has not ended")
    return {
        "outcome": outcome,
        "reason": reason,
        "victory": outcome.startswith("Victory"),
        "stats": [
            ("Battle time", f"{info['time']:.1f} s of {info['time_limit']:.0f} s"),
            ("Machines destroyed", f"{info['kills']} / {info['machines_total']}"),
            ("Damage dealt", f"{info['damage_dealt']}"),
            ("Soldiers bought", f"{info['soldiers']}"),
            ("Money spent", f"{sim.budget.spent}"),
            ("Rewards earned", f"{info['earned']}"),
            ("Budget left", f"{info['budget_available']}"),
            ("Bridges collapsed", f"{sum('collapsed' in m for m in bridge_events)}"),
            ("Tower coverage", f"{info['coverage'] * 100:.0f}%"),
        ],
        "machines": machines,
        "convoy_path": list(sim.convoy.visited),
    }
