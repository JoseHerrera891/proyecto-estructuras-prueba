"""Main window: scenario loading and the frame loop.

Real time only feeds the logical clock (Simulation.advance); the frame
rate never changes the simulation results.
"""

import os

import pygame

from corredor.scenario.loader import load_scenario
from corredor.scenario.validation import ScenarioError
from corredor.sim.engine import RUNNING, Simulation
from corredor.ui import theme
from corredor.ui.file_dialog import ask_scenario_path
from corredor.ui.map_view import MapView

WIDTH, HEIGHT = 1400, 820
MAP_RECT = (0, 0, 940, HEIGHT)
SPEEDS = (0.5, 1, 2, 4, 8)


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Corridor defense - General P. Tardo")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.sim = None
        self.map = None
        self.errors = []
        self.paused = False
        self.speed_index = 1
        self.running = True

    @property
    def speed(self):
        return SPEEDS[self.speed_index]

    # ---- scenario -------------------------------------------------------
    def load(self):
        start_dir = os.path.join(os.getcwd(), "scenarios")
        path = ask_scenario_path(start_dir if os.path.isdir(start_dir) else None)
        if not path:
            return
        try:
            scenario = load_scenario(path)
        except ScenarioError as exc:
            self.errors = [f"{os.path.basename(path)} is not valid:"] + exc.errors
            return
        self.errors = []
        self.on_loaded(Simulation(scenario))

    def on_loaded(self, sim):
        self.sim = sim
        self.map = MapView(sim, MAP_RECT)
        self.paused = False

    # ---- loop -------------------------------------------------------------
    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            for event in pygame.event.get():
                self.handle(event)
            if self.sim and self.sim.phase == RUNNING and not self.paused:
                self.sim.advance(dt * self.speed)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self.on_key(event.key)

    def on_key(self, key):
        if key == pygame.K_l:
            self.load()
        if self.sim is None:
            return
        if key == pygame.K_SPACE:
            if self.sim.phase == RUNNING:
                self.paused = not self.paused
            else:
                self.sim.start()
        elif key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
            self.speed_index = min(self.speed_index + 1, len(SPEEDS) - 1)
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.speed_index = max(self.speed_index - 1, 0)
        elif key == pygame.K_m:
            self.map.show_mst = not self.map.show_mst
        elif key == pygame.K_r:
            self.map.show_radius = not self.map.show_radius
        elif key == pygame.K_d:
            self.map.show_danger = not self.map.show_danger
        elif key == pygame.K_g:
            self.map.show_ranges = not self.map.show_ranges
        elif key == pygame.K_n:
            self.map.show_labels = not self.map.show_labels

    def draw(self):
        self.screen.fill(theme.BG)
        if self.sim is None:
            self.draw_welcome()
        else:
            self.map.draw(self.screen)
            self.draw_status()

    def draw_welcome(self):
        big, small = theme.font(26, True), theme.font(16)
        self.screen.blit(big.render("The defeat of General P. Tardo", True, theme.TEXT),
                         (60, 60))
        self.screen.blit(small.render("Press L to choose a scenario JSON file", True,
                                      theme.ACCENT), (60, 110))
        for i, line in enumerate(self.errors[:30]):
            color = theme.DANGER if i == 0 else theme.TEXT_DIM
            self.screen.blit(theme.font(14).render(line, True, color), (60, 160 + i * 20))

    def draw_status(self):
        sim = self.sim
        state = "PAUSED" if self.paused else sim.phase.upper()
        text = (f"t={sim.time:6.1f}s / {sim.params.time_limit:.0f}s  x{self.speed}  {state}"
                f"   [L]oad [SPACE] start/pause [+/-] speed  toggles: [M]st [R]adius "
                f"[D]anger ran[G]e [N]ames")
        self.screen.blit(theme.font(13).render(text, True, theme.TEXT), (10, HEIGHT - 22))


def main():
    App().run()
