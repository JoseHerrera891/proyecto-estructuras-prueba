"""Main window: scenario loading and the frame loop.

Real time only feeds the logical clock (Simulation.advance); the frame
rate never changes the simulation results.
"""

import os

import pygame

from corredor.scenario.loader import load_scenario
from corredor.scenario.validation import ScenarioError
from corredor.sim.engine import FINISHED, RUNNING, Simulation
from corredor.ui import theme
from corredor.ui.file_dialog import ask_scenario_path
from corredor.ui.guide import OK, WARN, next_hint
from corredor.ui.map_view import MapView
from corredor.ui.side_panel import SidePanel

WIDTH, HEIGHT = 1400, 820
GUIDE_HEIGHT = 44
MAP_RECT = (0, GUIDE_HEIGHT, 940, HEIGHT - GUIDE_HEIGHT)
STEPS = ("Buy", "Select", "Destination", "Transport", "Start")
SPEEDS = (0.5, 1, 2, 4, 8)


class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Corridor defense - General P. Tardo")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.sim = None
        self.map = None
        self.panel = None
        self.message = ("", True)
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
            self.message = (f"{self.errors[0]} {exc.errors[0]}", False)
            return
        self.errors = []
        self.on_loaded(Simulation(scenario))

    def on_loaded(self, sim):
        self.sim = sim
        self.map = MapView(sim, MAP_RECT)
        self.panel = SidePanel(self, (MAP_RECT[2], 0, WIDTH - MAP_RECT[2], HEIGHT))
        self.paused = False
        self.message = (f"Loaded '{sim.scenario.name}': review the plan, buy, start", True)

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
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.sim:
            self.on_click(event.pos)
        elif event.type == pygame.MOUSEWHEEL and self.panel:
            self.panel.wheel(event.y)

    def on_click(self, pos):
        if self.map.toggle_legend(pos):
            return
        if self.map.viewport.contains(*pos):
            pid = self.map.position_at(*pos)
            if pid is not None:
                self.panel.orders.set_destination(pid)
                self.map.selected = {pid}
        else:
            self.panel.click(pos)

    def on_key(self, key):
        if key == pygame.K_l:
            self.load()
        if self.sim is None:
            return
        if key == pygame.K_SPACE:
            if self.sim.phase == RUNNING:
                self.paused = not self.paused
            else:
                self.report(self.sim.start())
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
            self.draw_guide()
            self.panel.draw(self.screen, pygame.mouse.get_pos())
            self.draw_status()
            if self.sim.phase == FINISHED:
                self.draw_result()

    def draw_welcome(self):
        big, small = theme.font(26, True), theme.font(16)
        self.screen.blit(big.render("The defeat of General P. Tardo", True, theme.TEXT),
                         (60, 60))
        self.screen.blit(small.render("Press L to choose a scenario JSON file", True,
                                      theme.ACCENT), (60, 110))
        for i, line in enumerate(self.errors[:30]):
            color = theme.DANGER if i == 0 else theme.TEXT_DIM
            self.screen.blit(theme.font(14).render(line, True, color), (60, 160 + i * 20))

    def draw_guide(self):
        """Bar above the map: the five preparation steps and what to do now."""
        orders = self.panel.orders
        hint = next_hint(self.sim, orders.selected, orders.destination)
        bar = pygame.Rect(0, 0, MAP_RECT[2], GUIDE_HEIGHT)
        pygame.draw.rect(self.screen, theme.PANEL, bar)
        x = 8
        for i, name in enumerate(STEPS, start=1):
            done = hint.step is None or i < hint.step
            current = hint.step == i
            color = theme.WARN if current else (theme.OK if done else theme.TEXT_DIM)
            label = theme.font(11, current).render(f"{i} {name}", True, color)
            chip = pygame.Rect(x, 4, label.get_width() + 12, 16)
            pygame.draw.rect(self.screen, color, chip, 1, border_radius=8)
            self.screen.blit(label, (x + 6, 6))
            x = chip.right + 6
        color = {OK: theme.OK, WARN: theme.DANGER}.get(hint.level, theme.TEXT)
        self.screen.blit(theme.font(14, True).render(hint.text, True, color), (10, 23))
        pygame.draw.line(self.screen, theme.PANEL_BORDER, bar.bottomleft, bar.bottomright)

    def draw_result(self):
        outcome, reason = self.sim.outcome
        info = self.sim.indicators()
        box = pygame.Rect(0, 0, 560, 210)
        box.center = (MAP_RECT[2] // 2, MAP_RECT[1] + MAP_RECT[3] // 2)
        shade = pygame.Surface(box.size, pygame.SRCALPHA)
        shade.fill((10, 12, 16, 225))
        self.screen.blit(shade, box.topleft)
        color = theme.DANGER if outcome.startswith("Defeat") else theme.OK
        pygame.draw.rect(self.screen, color, box, 2, border_radius=6)
        lines = [
            (outcome, 26, color),
            (reason, 15, theme.TEXT),
            (f"Time {info['time']:.1f}s   kills {info['kills']}/{info['machines_total']}"
             f"   damage {info['damage_dealt']}", 14, theme.TEXT_DIM),
            (f"Budget left {info['budget_available']}   earned {info['earned']}", 14,
             theme.TEXT_DIM),
            ("Press L to load another scenario", 13, theme.ACCENT),
        ]
        y = box.y + 22
        for value, size, line_color in lines:
            rendered = theme.font(size, size > 20).render(value, True, line_color)
            self.screen.blit(rendered, rendered.get_rect(midtop=(box.centerx, y)))
            y += rendered.get_height() + 12

    def draw_status(self):
        sim = self.sim
        state = "PAUSED" if self.paused else sim.phase.upper()
        text = (f"t={sim.time:6.1f}s / {sim.params.time_limit:.0f}s  x{self.speed}  {state}"
                f"   [L]oad [SPACE] start/pause [+/-] speed  toggles: [M]st [R]adius "
                f"[D]anger ran[G]e [N]ames")
        self.screen.blit(theme.font(13).render(text, True, theme.TEXT), (10, HEIGHT - 22))


def main():
    App().run()
