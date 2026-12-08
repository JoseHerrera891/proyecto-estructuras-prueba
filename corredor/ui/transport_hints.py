"""Short button labels that say what an order would do, or why it cannot.

Pure logic (no pygame). Each function returns (enabled, label). The real
validation still happens in the logistics layer; these hints only preview
it so the player knows before clicking.
"""

from corredor.domain.catalog import MOTO_CAPACITY
from corredor.domain.elevated import FOOT
from corredor.domain.units import IDLE, IN_TOWER

NAMES = {"foot": "Foot", "moto": "Moto"}


def _common(sim, selected, destination, prefix):
    """Checks shared by every transport. Returns (origin, error label)."""
    if not selected:
        return None, f"{prefix}: select soldiers"
    soldiers = [sim.soldiers[s] for s in selected]
    if any(s.state not in (IDLE, IN_TOWER) for s in soldiers):
        return None, f"{prefix}: soldier busy"
    origins = {s.position for s in soldiers}
    if len(origins) != 1:
        return None, f"{prefix}: not together"
    if destination is None:
        return None, f"{prefix}: pick destination"
    origin = origins.pop()
    if origin == destination:
        return None, f"{prefix}: already there"
    return origin, None


def ground_hint(sim, selected, destination, mode):
    name = NAMES[mode]
    if selected:
        limit = 1 if mode == FOOT else MOTO_CAPACITY
        if len(selected) > limit:
            return False, f"{name}: max {limit} soldier{'s' if limit > 1 else ''}"
    origin, error = _common(sim, selected, destination, name)
    if error:
        return False, error
    total, route = sim.preview_ground_route(origin, destination, mode)
    if route is None:
        return False, f"{name}: no route"
    tower = sim.towers.get(destination)
    if tower is not None and tower.free_slots < len(selected):
        return False, f"{name}: {destination} full"
    return True, f"{name} {total:.0f}s"


def heli_hint(sim, heli_id, selected, destination):
    heli = sim.helicopters[heli_id]
    if heli.busy:
        return False, f"{heli_id}: flying"
    if heli.uses_left <= 0:
        return False, f"{heli_id}: no uses left"
    if len(selected) > heli.capacity:
        return False, f"{heli_id}: max {heli.capacity}"
    origin, error = _common(sim, selected, destination, heli_id)
    if error:
        return False, error
    if not sim.budget.can_afford(heli.cost):
        return False, f"{heli_id}: need ${heli.cost}"
    here = heli.location or heli.home
    distance = (sim.elevated.distance(here, origin)
                + sim.elevated.distance(origin, destination))
    return True, f"Fly {heli_id} ${heli.cost} ~{heli.flight_time(distance):.0f}s"
