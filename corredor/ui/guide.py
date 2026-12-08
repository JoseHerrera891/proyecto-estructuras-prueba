"""Step-by-step hint telling the player what to do next.

Pure logic (no pygame) so it can be unit tested. The interface shows the
returned text in a bar above the map; it updates by itself as the state
changes.
"""

from corredor.domain.units import IDLE, IN_TOWER, IN_TRANSIT, REBUILDING, STOPPED
from corredor.sim.engine import FINISHED, PLANNING

OK, INFO, WARN = "ok", "info", "warn"


class Hint:
    __slots__ = ("step", "text", "level")

    def __init__(self, step, text, level=INFO):
        self.step = step    # 1..5 during preparation, None otherwise
        self.text = text
        self.level = level


def _warnings(sim):
    """Problems worth pointing out during the battle."""
    notes = []
    for conn_id in sim.bridges.waiting:
        crew = sim.elevated.connection(conn_id).rebuild_crew
        notes.append(f"Bridge {conn_id} is down: leave {crew} idle soldier(s) at the base "
                     f"to rebuild it")
    stopped = [s.id for s in sim.soldiers.values() if s.state == STOPPED]
    if stopped:
        notes.append(f"{', '.join(stopped)} stopped: no route until a bridge is rebuilt")
    return notes


def next_hint(sim, selected, destination):
    if sim.phase == FINISHED:
        return Hint(None, f"{sim.outcome[0]}. Press L to load another scenario.", OK)

    cheapest = min(t.cost for t in sim.soldier_types.values())
    soldiers = list(sim.soldiers.values())
    orderable = [s for s in soldiers if s.state in (IDLE, IN_TOWER)]
    garrisoned = [s for s in soldiers if s.state == IN_TOWER]
    on_the_way = [s for s in soldiers if s.state == IN_TRANSIT]

    if selected and destination:
        return Hint(4, f"Step 4: send {', '.join(selected)} to {destination}: "
                       f"pick foot, moto or a helicopter in the popup (or at the right).")
    if selected:
        return Hint(3, "Step 3: click the destination on the map "
                       "(yellow triangles = towers); its popup shows how to get there.")

    if sim.phase == PLANNING:
        if not soldiers:
            return Hint(1, "Step 1: click the blue base square to buy a soldier "
                           "(or use the buttons at the right).")
        idle = [s for s in orderable if s.state == IDLE]
        if idle:
            return Hint(2, "Step 2: click a soldier in the base popup (or the list) to select it "
                           f"({len(idle)} waiting at the base).")
        if garrisoned or on_the_way:
            return Hint(5, "Step 5: press START BATTLE (or Space) when you are ready. "
                           "You can keep buying soldiers during the battle.", OK)
        return Hint(1, "Step 1: click the blue base square to buy a soldier.")

    notes = _warnings(sim)
    if notes:
        return Hint(None, notes[0], WARN)
    if not garrisoned and not on_the_way:
        if sim.budget.available >= cheapest:
            return Hint(None, "No soldier is defending: buy one and send it to a tower!",
                        WARN)
        return Hint(None, "No soldiers defending and no money left: the convoy advances.",
                    WARN)
    busy = sum(1 for s in soldiers if s.state == REBUILDING)
    extra = f", {busy} rebuilding a bridge" if busy else ""
    return Hint(None, f"Battle running: {len(garrisoned)} soldier(s) in towers{extra}. "
                      f"Space pauses, +/- changes speed. See Routes and Log tabs.")
