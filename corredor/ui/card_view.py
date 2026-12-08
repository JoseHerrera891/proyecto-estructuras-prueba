"""Floating info card drawn next to whatever was clicked on the map."""

import pygame

from corredor.ui import theme
from corredor.ui.info_cards import connection_card, convoy_card, corridor_card
from corredor.ui.widgets import text, wrap

WIDTH, CHARS = 340, 46
BUILDERS = {"convoy": lambda sim, _: convoy_card(sim),
            "connection": connection_card, "corridor": corridor_card}


class CardView:
    def __init__(self, map_rect):
        self.map_rect = pygame.Rect(map_rect)
        self.item = None      # (kind, id) from MapView.item_at
        self.anchor = (0, 0)

    @property
    def is_open(self):
        return self.item is not None

    def open(self, item, anchor):
        self.item, self.anchor = item, anchor

    def close(self):
        self.item = None

    def draw(self, surface, sim):
        if self.item is None:
            return
        kind, item_id = self.item
        title, lines = BUILDERS[kind](sim, item_id)
        wrapped = [chunk for line in lines for chunk in wrap(line, CHARS)]
        step = theme.font(12).get_linesize()
        rect = pygame.Rect(self.anchor[0] + 16, self.anchor[1] + 16, WIDTH,
                           40 + step * len(wrapped))
        if rect.right > self.map_rect.right - 6:
            rect.right = self.anchor[0] - 16
        rect.clamp_ip(self.map_rect.inflate(-12, -12))
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((24, 28, 36, 242))
        surface.blit(shade, rect.topleft)
        color = theme.CONVOY if kind == "convoy" else theme.ACCENT
        pygame.draw.rect(surface, color, rect, 1, border_radius=4)
        text(surface, title, (rect.x + 10, rect.y + 8), color, 14, True)
        text(surface, "Esc / click to close", (rect.right - 130, rect.y + 10),
             theme.TEXT_DIM, 10)
        y = rect.y + 32
        for line in wrapped:
            text(surface, line, (rect.x + 10, y), theme.TEXT, 12)
            y += step
