"""Battle coordinator driven by a logical clock in seconds.

The clock advances in fixed ticks (params.tick), independent of the frame
rate. Each tick, in this order:
  1. convoy movement along its corridor,
  2. ground transfers, bridge rebuilds and helicopter flights,
  3. combat at the convoy position,
  4. end checks: all destroyed -> live machine at exit -> time limit,
  5. if the convoy stands on an intersection, it picks the next corridor.
"""

from corredor.algorithms.planning import build_defense_plan
from corredor.domain.budget import Budget
from corredor.domain.convoy import Convoy, build_machines
from corredor.domain.event_log import EventLog, OpResult
from corredor.logistics.air import AirTransport, build_fleet
from corredor.logistics.armory import Armory
from corredor.logistics.bridges import BridgeMaintenance
from corredor.logistics.ground import GroundTransport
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
        self.armory = Armory(self.budget, self.elevated.base_id, self.soldiers, self.log)
        self.bridges = BridgeMaintenance(self.elevated, self.log)
        self.ground = GroundTransport(self.elevated, self.towers, self.soldiers,
                                      self.bridges, self.log)
        self.helicopters = build_fleet(scenario.helicopters, self.elevated.base_id)
        self.air = AirTransport(self.elevated, self.towers, self.soldiers,
                                self.budget, self.helicopters, self.log)
        self.combat = CombatSystem(self.elevated, self.towers, self.soldiers,
                                   self.budget, self.params.beta, self.params.tick,
                                   self.log)
        self.convoy = Convoy(build_machines(scenario.convoy), self.maze.entrance)
        self.time = 0.0
        self.ticks = 0
        self._pending = 0.0
        self.phase = PLANNING
        self.outcome = None
        self.recent_shots = []
        self.weights = {}
        for line in self.plan.summary_lines():
            self.log.add(0.0, "plan", line)

    # ---- user orders ---------------------------------------------------------
    def _closed(self):
        return OpResult.fail("the battle is over") if self.phase == FINISHED else None

    def recruit(self, type_key):
        return self._closed() or self.armory.recruit(type_key, self.time)

    def move(self, soldier_ids, destination, mode):
        return self._closed() or self.ground.request(soldier_ids, destination,
                                                     mode, self.time)

    def fly(self, heli_id, soldier_ids, destination):
        return self._closed() or self.air.request(heli_id, soldier_ids,
                                                  destination, self.time)

    def start(self):
        """Begin the battle; towers stay fixed from now on."""
        if self.phase != PLANNING:
            return OpResult.fail("the battle already started")
        self.phase = RUNNING
        self.log.add(self.time, "battle", f"convoy of {len(self.convoy.machines)} "
                     f"machines enters at {self.maze.entrance}; towers locked")
        self._decide()
        return OpResult(True, "battle started")
