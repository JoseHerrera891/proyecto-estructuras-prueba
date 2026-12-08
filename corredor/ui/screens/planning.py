"""Planning screen: the MST and the proposed towers before the battle."""

import pygame

from corredor.ui import theme
from corredor.ui.info_tabs import draw_plan
from corredor.ui.layout import GUIDE_HEIGHT, HEIGHT, MAP_RECT, MAP_WIDTH, PANEL_RECT
from corredor.ui.map_view import MapView
from corredor.ui.screens.base import Screen
from corredor.ui.widgets import Button


class PlanningScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.map = MapView(app.sim, MAP_RECT)
        self.map.show_mst = True
        self.map.show_radius = True
        panel = pygame.Rect(PANEL_RECT)
        self.panel = panel
        self.continue_button = Button((panel.x + 10, panel.bottom - 50, panel.width - 20, 38),
                                      "Prepare the defense  (ENTER)", app.show_battle,
                                      color=theme.OK)

    def click(self, pos):
        if self.map.toggle_legend(pos):
            return
        self.continue_button.click(pos)

    def key(self, key):
        if key == pygame.K_RETURN:
            self.app.show_battle()

    def draw(self, surface):
        surface.fill(theme.BG)
        self.map.draw(surface)
        bar = pygame.Rect(0, 0, MAP_WIDTH, GUIDE_HEIGHT)
        pygame.draw.rect(surface, theme.PANEL, bar)
        surface.blit(theme.font(15, True).render(
            "PLANNING - minimum spanning tree (green) and proposed towers (yellow)",
            True, theme.TEXT), (10, 13))
        pygame.draw.rect(surface, theme.PANEL, self.panel)
        body = pygame.Rect(self.panel.x, self.panel.y, self.panel.width,
                           self.panel.height - 60)
        draw_plan(surface, body, self.sim)
        self.continue_button.draw(surface, pygame.mouse.get_pos())
        surface.blit(theme.font(12).render("[ENTER] continue  [L] load another",
                                           True, theme.TEXT_DIM), (10, HEIGHT - 22))
