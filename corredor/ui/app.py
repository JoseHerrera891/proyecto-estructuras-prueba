"""Main window: a small state machine over the screens.

Welcome -> Planning -> Battle -> Result. The simulation is shared by every
screen; only the battle screen advances its logical clock.
"""

import os

import pygame

from corredor.scenario.loader import load_scenario
from corredor.scenario.validation import ScenarioError
from corredor.sim.engine import Simulation
from corredor.ui import theme
from corredor.ui.file_dialog import ask_scenario_path
from corredor.ui.layout import HEIGHT, WIDTH
from corredor.ui.screens.battle import BattleScreen
from corredor.ui.screens.planning import PlanningScreen
from corredor.ui.screens.result import ResultScreen
from corredor.ui.screens.welcome import WelcomeScreen


class App:
    def __init__(self):
        pygame.init()
        theme.reset_fonts()
        pygame.display.set_caption("Corridor defense - General P. Tardo")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.sim = None
        self.battle = None
        self.message = ("", True)
        self.errors = []
        self.running = True
        self.current = WelcomeScreen(self)

    # ---- scenario -------------------------------------------------------
    def load(self):
        start_dir = os.path.join(os.getcwd(), "scenarios")
        path = ask_scenario_path(start_dir if os.path.isdir(start_dir) else None)
        if path:
            self.load_path(path)

    def load_path(self, path):
        try:
            scenario = load_scenario(path)
        except ScenarioError as exc:
            self.errors = [f"{os.path.basename(path)} is not valid:"] + exc.errors
            self.message = (f"{self.errors[0]} {exc.errors[0]}", False)
            self.current = WelcomeScreen(self)
            return
        self.errors = []
        self.on_loaded(Simulation(scenario))

    def on_loaded(self, sim):
        self.sim = sim
        self.battle = BattleScreen(self)
        self.message = (f"Loaded '{sim.scenario.name}': review the plan, buy, start", True)
        self.current = PlanningScreen(self)

    def replay(self):
        if self.sim and self.sim.scenario.source:
            self.load_path(self.sim.scenario.source)

    # ---- navigation -----------------------------------------------------------
    def show_battle(self):
        self.current = self.battle

    def show_result(self):
        self.current = ResultScreen(self)

    def report(self, result):
        """Show the outcome of an order; rejections are logged with the reason."""
        self.message = (result.message, result.ok)
        if not result.ok:
            self.sim.log.add(self.sim.time, "rejected", result.message)

    # ---- loop -------------------------------------------------------------
    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                self.handle(event)
            self.current.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_l:
            self.load()
        else:
            self.current.handle(event)

    # Convenience entry points (also used by the interface tests).
    def on_click(self, pos):
        self.current.click(pos)

    def on_key(self, key):
        if key == pygame.K_l:
            self.load()
        else:
            self.current.key(key)

    def draw(self):
        self.screen.fill(theme.BG)
        self.current.draw(self.screen)


def main():
    App().run()
