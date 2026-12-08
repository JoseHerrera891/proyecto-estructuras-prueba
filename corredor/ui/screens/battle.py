"""Battle screen: map, step guide, side panel and the running clock.

Real time only feeds the logical clock (Simulation.advance); the frame
rate never changes the simulation results.
"""

import pygame

from corredor.sim.engine import FINISHED, RUNNING
from corredor.ui import theme
from corredor.ui.card_view import CardView
from corredor.ui.guide import OK, WARN, next_hint
from corredor.ui.layout import GUIDE_HEIGHT, HEIGHT, MAP_RECT, MAP_WIDTH, PANEL_RECT
from corredor.ui.map_popup import MapPopup
from corredor.ui.map_view import MapView
from corredor.ui.screens.base import Screen
from corredor.ui.side_panel import SidePanel

STEPS = ("Buy", "Select", "Destination", "Transport", "Start")
SPEEDS = (0.5, 1, 2, 4, 8)


class BattleScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.map = MapView(app.sim, MAP_RECT)
        self.panel = SidePanel(app, PANEL_RECT)
        self.popup = MapPopup(app, self.panel.orders, MAP_RECT)
        self.card = CardView(MAP_RECT)
        self.paused = False
        self.speed_index = 1
        self.result_shown = False

    @property
    def speed(self):
        return SPEEDS[self.speed_index]

    # ---- input ------------------------------------------------------------
    def handle(self, event):
        if event.type == pygame.MOUSEWHEEL:
            self.panel.wheel(event.y)
        else:
            super().handle(event)

    def click(self, pos):
        if self.map.toggle_legend(pos) or self.popup.click(pos):
            return
        if self.map.viewport.contains(*pos):
            pid = self.map.position_at(*pos)
            self.card.close()
            if pid is not None:
                self.popup.open(pid, pos)
                self.map.selected = {pid}
                return
            self.popup.close()
            item = self.map.item_at(*pos)
            if item is not None:
                self.card.open(item, pos)
        else:
            self.panel.click(pos)

    def key(self, key):
        sim = self.sim
        if key == pygame.K_ESCAPE:
            self.popup.close()
            self.card.close()
        elif key == pygame.K_RETURN and sim.phase == FINISHED:
            self.app.show_result()
        elif key == pygame.K_SPACE:
            if sim.phase == RUNNING:
                self.paused = not self.paused
            elif sim.phase != FINISHED:
                self.app.report(sim.start())
        elif key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
            self.speed_index = min(self.speed_index + 1, len(SPEEDS) - 1)
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.speed_index = max(self.speed_index - 1, 0)
        else:
            toggles = {pygame.K_m: "show_mst", pygame.K_r: "show_radius",
                       pygame.K_d: "show_danger", pygame.K_g: "show_ranges",
                       pygame.K_n: "show_labels"}
            if key in toggles:
                name = toggles[key]
                setattr(self.map, name, not getattr(self.map, name))

    # ---- frame --------------------------------------------------------------
    def update(self, dt):
        sim = self.sim
        if sim.phase == RUNNING and not self.paused:
            sim.advance(dt * self.speed)
        if sim.phase == FINISHED and not self.result_shown:
            self.result_shown = True
            self.app.show_result()

    def draw(self, surface):
        surface.fill(theme.BG)
        self.map.draw(surface)
        self.draw_guide(surface)
        mouse = pygame.mouse.get_pos()
        self.panel.draw(surface, mouse)
        self.draw_status(surface)
        self.popup.draw(surface, mouse)
        self.card.draw(surface, self.sim)

    def draw_guide(self, surface):
        """Bar above the map: the five preparation steps and what to do now."""
        orders = self.panel.orders
        hint = next_hint(self.sim, orders.selected, orders.destination)
        bar = pygame.Rect(0, 0, MAP_WIDTH, GUIDE_HEIGHT)
        pygame.draw.rect(surface, theme.PANEL, bar)
        x = 8
        for i, name in enumerate(STEPS, start=1):
            done = hint.step is None or i < hint.step
            current = hint.step == i
            color = theme.WARN if current else (theme.OK if done else theme.TEXT_DIM)
            label = theme.font(11, current).render(f"{i} {name}", True, color)
            chip = pygame.Rect(x, 4, label.get_width() + 12, 16)
            pygame.draw.rect(surface, color, chip, 1, border_radius=8)
            surface.blit(label, (x + 6, 6))
            x = chip.right + 6
        color = {OK: theme.OK, WARN: theme.DANGER}.get(hint.level, theme.TEXT)
        surface.blit(theme.font(14, True).render(hint.text, True, color), (10, 23))
        pygame.draw.line(surface, theme.PANEL_BORDER, bar.bottomleft, bar.bottomright)

    def draw_status(self, surface):
        sim = self.sim
        state = "PAUSED" if self.paused else sim.phase.upper()
        extra = "[ENTER] result" if sim.phase == FINISHED else "[SPACE] start/pause"
        text = (f"t={sim.time:6.1f}s / {sim.params.time_limit:.0f}s  x{self.speed}  {state}"
                f"   [L]oad {extra} [+/-] speed  toggles: [M]st [R]adius "
                f"[D]anger ran[G]e [N]ames")
        surface.blit(theme.font(13).render(text, True, theme.TEXT), (10, HEIGHT - 22))
