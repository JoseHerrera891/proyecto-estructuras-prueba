"""Result screen: outcome, reason, statistics and every machine's fate."""

import pygame

from corredor.sim.summary import battle_summary
from corredor.ui import theme
from corredor.ui.layout import WIDTH
from corredor.ui.screens.base import Screen
from corredor.ui.widgets import Button, text, text_block


class ResultScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.data = battle_summary(app.sim)
        y = 700
        self.buttons = [
            Button((60, y, 260, 40), "View battlefield", app.show_battle),
            Button((340, y, 260, 40), "Play again", app.replay,
                   enabled=lambda: app.sim.scenario.source is not None, color=theme.OK),
            Button((620, y, 260, 40), "Load another scenario (L)", app.load),
        ]

    def click(self, pos):
        for button in self.buttons:
            if button.click(pos):
                return

    def draw(self, surface):
        data = self.data
        surface.fill(theme.BG)
        color = theme.OK if data["victory"] else theme.DANGER
        title = theme.font(40, True).render(data["outcome"], True, color)
        surface.blit(title, (60, 40))
        text(surface, data["reason"], (62, 95), theme.TEXT, 18)
        pygame.draw.line(surface, theme.PANEL_BORDER, (60, 130), (WIDTH - 60, 130))

        text(surface, "Statistics", (60, 150), theme.ACCENT, 16, True)
        y = 180
        for label, value in data["stats"]:
            text(surface, label, (60, y), theme.TEXT_DIM, 15)
            text(surface, value, (300, y), theme.TEXT, 15, True)
            y += 28

        text(surface, "Convoy machines", (560, 150), theme.ACCENT, 16, True)
        y = 180
        for row in data["machines"][:16]:
            alive = row.destroyed_at is None
            status = "reached / alive" if alive else f"destroyed at {row.destroyed_at:.1f}s"
            text(surface, f"{row.id}  {row.kind:<13}", (560, y), theme.TEXT, 14)
            bar = pygame.Rect(820, y + 4, 120, 10)
            pygame.draw.rect(surface, theme.PANEL_BORDER, bar)
            pygame.draw.rect(surface, theme.OK,
                             (bar.x, bar.y, int(bar.width * row.hp / row.max_hp), bar.height))
            text(surface, status, (955, y), theme.CONVOY if alive else theme.TEXT_DIM, 14)
            y += 26

        path = " -> ".join(data["convoy_path"])
        text(surface, "Convoy path", (60, 450), theme.ACCENT, 16, True)
        text_block(surface, [path], 60, 478, 560, 60, theme.TEXT, 14)
        text(surface, "Tip: open 'View battlefield' and the Log tab to see why each decision "
                      "was taken.", (60, 650), theme.TEXT_DIM, 14)
        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            button.draw(surface, mouse)
