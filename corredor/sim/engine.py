"""Battle coordinator driven by a logical clock in seconds.

The clock advances in fixed ticks (params.tick), independent of the frame
rate. Each tick, in this order:
  1. convoy movement along its corridor,
  2. ground transfers, bridge rebuilds and helicopter flights,
  3. combat at the convoy position,
  4. end checks: all destroyed -> live machine at exit -> time limit,
  5. if the convoy stands on an intersection, it picks the next corridor.
"""

from corredor.algorithms.convoy_navigation import decide_route
from corredor.algorithms.danger import danger_table, defenders_from_towers
from corredor.algorithms.planning import build_defense_plan
from corredor.domain.budget import Budget
from corredor.domain.convoy import Convoy, build_machines
from corredor.domain.event_log import EventLog, OpResult
from corredor.logistics.air import AirTransport, build_fleet
from corredor.logistics.armory import Armory
from corredor.logistics.bridges import BridgeMaintenance
from corredor.logistics.ground import GroundTransport
from corredor.logistics.routing import ground_route
from corredor.sim.combat import CombatSystem

PLANNING, RUNNING, FINISHED = "planning", "running", "finished"
VICTORY_ELIMINATION = "Victory by elimination"
VICTORY_RESISTANCE = "Victory by resistance"
DEFEAT = "Defeat"


class Simulation:
    def __init__(self, scenario):
        self.scenario = scenario
        self.params = scenario.params
        self.elevated = scenario.elevated
        self.maze = scenario.maze
        self.log = EventLog()
        self.plan = build_defense_plan(scenario)
        self.towers = self.plan.towers
        self.soldiers = {}
        self.budget = Budget(self.params.budget)
        self.soldier_types = scenario.soldier_types
        self.armory = Armory(self.budget, self.elevated.base_id, self.soldiers, self.log,
                             self.soldier_types)
        self.bridges = BridgeMaintenance(self.elevated, self.log, self.soldiers,
                                         self.elevated.base_id)
        self.ground = GroundTransport(self.elevated, self.towers, self.soldiers,
                                      self.bridges, self.log)
        self.helicopters = build_fleet(scenario.helicopters, self.elevated.base_id)
        self.air = AirTransport(self.elevated, self.towers, self.soldiers,
                                self.budget, self.helicopters, self.log)
        self.combat = CombatSystem(self.elevated, self.towers, self.soldiers,
                                   self.budget, self.params.beta, self.params.tick,
                                   self.log)
        self.convoy = Convoy(build_machines(scenario.convoy, scenario.enemy_types),
                             self.maze.entrance)
        self.time = 0.0
        self.ticks = 0
        self._pending = 0.0
        self.phase = PLANNING
        self.outcome = None
        self.recent_shots = []
        self.weights = {}
        self.weights_time = None
        for line in self.plan.summary_lines():
            self.log.add(0.0, "plan", line)

    # ---- user orders ---------------------------------------------------------
    def _closed(self):
        return self.phase == FINISHED

    def recruit(self, type_key):
        if self._closed():
            return OpResult.fail("the battle is over")
        return self.armory.recruit(type_key, self.time)

    def move(self, soldier_ids, destination, mode):
        if self._closed():
            return OpResult.fail("the battle is over")
        return self.ground.request(soldier_ids, destination, mode, self.time)

    def fly(self, heli_id, soldier_ids, destination):
        if self._closed():
            return OpResult.fail("the battle is over")
        return self.air.request(heli_id, soldier_ids, destination, self.time)

    def start(self):
        """Begin the battle; towers stay fixed from now on."""
        if self.phase != PLANNING:
            return OpResult.fail("the battle already started")
        self.phase = RUNNING
        self.log.add(self.time, "battle", f"convoy of {len(self.convoy.machines)} "
                     f"machines enters at {self.maze.entrance}; towers locked")
        self._decide()
        return OpResult(True, "battle started")

    # ---- clock -----------------------------------------------------------
    def advance(self, seconds):
        """Feed real or fast-forward time; runs as many whole ticks as fit."""
        if self.phase != RUNNING:
            return
        self._pending += seconds
        tick = self.params.tick
        while self._pending + 1e-9 >= tick and self.phase == RUNNING:
            self._pending -= tick
            self.step()

    def step(self):
        """Run exactly one tick of the logical clock."""
        if self.phase != RUNNING:
            return
        self.ticks += 1
        self.time = round(self.ticks * self.params.tick, 6)
        now = self.time
        self.convoy.advance(self.params.tick)
        self.ground.update(now)
        self.air.update(now)
        position = self.convoy.position(self.maze)
        shots = self.combat.resolve(now, self.convoy, position)
        self.recent_shots = [s for s in self.recent_shots if now - s.time < 0.5] + shots
        if self._check_end(now):
            return
        if not self.convoy.moving:
            self._decide()

    def _check_end(self, now):
        # Ties at the same instant: attacks already ran, then exit, then time.
        if self.convoy.destroyed:
            return self._finish(VICTORY_ELIMINATION, "every machine was destroyed")
        if not self.convoy.moving and self.convoy.node == self.maze.exit:
            alive = len(self.convoy.alive())
            return self._finish(DEFEAT, f"{alive} machine(s) reached the exit")
        if now + 1e-9 >= self.params.time_limit:
            return self._finish(VICTORY_RESISTANCE,
                                f"{self.params.time_limit:.0f}s without enemy arrival")
        return False

    def _finish(self, outcome, reason):
        self.phase = FINISHED
        self.outcome = (outcome, reason)
        self.log.add(self.time, "end", f"{outcome}: {reason}")
        return True

    # ---- convoy decisions -------------------------------------------------
    def _decide(self):
        defenders = defenders_from_towers(self.elevated, self.towers, self.soldiers,
                                          self.params.beta)
        self.weights = danger_table(self.maze, defenders, self.params.alpha)
        self.weights_time = self.time
        node = self.convoy.node
        decision = decide_route(self.maze, node, self.convoy.previous,
                                {k: v.weight for k, v in self.weights.items()})
        if decision is None:
            return
        self.convoy.start(decision)
        self.log.add(self.time, "convoy", f"at {node} ({len(defenders)} active "
                     f"defenders): {decision.reason}")

    # ---- queries for the interface ----------------------------------------
    def indicators(self):
        alive = self.convoy.alive()
        states = {}
        for soldier in self.soldiers.values():
            states[soldier.state] = states.get(soldier.state, 0) + 1
        return {
            "time": self.time,
            "time_limit": self.params.time_limit,
            "phase": self.phase,
            "budget_available": self.budget.available,
            "budget_reserved": self.budget.reserved,
            "earned": self.budget.earned,
            "machines_alive": len(alive),
            "machines_total": len(self.convoy.machines),
            "convoy_hp": sum(m.hp for m in alive),
            "kills": len(self.combat.kills),
            "damage_dealt": self.combat.total_damage,
            "soldiers": len(self.soldiers),
            "soldier_states": states,
            "coverage": self.plan.selection.coverage_ratio,
            "destroyed_bridges": [c.id for c in
                                  (e.data for e in self.elevated.edges())
                                  if c.destroyed],
        }

    def planned_route(self):
        """Vertices of the convoy's current plan, from where it stands."""
        decision = self.convoy.decision
        if decision is None:
            return []
        start = self.convoy.origin if self.convoy.moving else self.convoy.node
        if not self.convoy.moving:
            return [start]
        vertices = [start]
        for edge in decision.route:
            vertices.append(edge.other(vertices[-1]))
        return vertices

    def preview_ground_route(self, origin, destination, mode):
        """Route query without changing any state."""
        return ground_route(self.elevated, origin, destination, mode)

    def soldier_position(self, soldier):
        """(x, y) of a soldier for drawing, wherever it is."""
        for transfer in self.ground.transfers:
            if soldier.id in transfer.soldier_ids:
                return transfer.position(self.elevated, self.time)
        for flight in self.air.flights:
            if soldier.id in flight.aboard:
                return flight.position(self.elevated, self.time)
        pos = self.elevated.position(soldier.position)
        return (pos.x, pos.y)
