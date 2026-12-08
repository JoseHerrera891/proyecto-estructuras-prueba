"""First screen: pick a scenario file and see validation errors."""

import pygame

from corredor.ui import theme
from corredor.ui.layout import WIDTH
from corredor.ui.screens.base import Screen
from corredor.ui.widgets import Button


class WelcomeScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.button = Button((60, 130, 320, 40), "Load scenario JSON  (L)", app.load)

    def click(self, pos):
        self.button.click(pos)

    def draw(self, surface):
        surface.fill(theme.BG)
        surface.blit(theme.font(28, True).render("The defeat of General P. Tardo", True,
                                                 theme.TEXT), (60, 50))
        surface.blit(theme.font(15).render(
            "Defend the corridor: plan towers with a minimum spanning tree, move your "
            "soldiers and stop the convoy.", True, theme.TEXT_DIM), (60, 95))
        self.button.draw(surface, pygame.mouse.get_pos())
        errors = self.app.errors
        y = 200
        for i, line in enumerate(errors[:28]):
            color = theme.DANGER if i == 0 else theme.TEXT_DIM
            surface.blit(theme.font(14).render(line[:150], True, color), (60, y))
            y += 20
        if not errors:
            tips = ["1. Load a scenario (scenarios/ has two examples).",
                    "2. Planning: watch how the MST and the towers are chosen, step by step.",
                    "3. Battle: buy soldiers, send them to towers and start the battle.",
                    "4. Result: see how the battle ended and why."]
            for tip in tips:
                surface.blit(theme.font(15).render(tip, True, theme.TEXT), (60, y))
                y += 26
        pygame.draw.line(surface, theme.PANEL_BORDER, (60, 185), (WIDTH - 60, 185))
