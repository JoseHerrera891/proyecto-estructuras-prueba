"""Minimal immediate-mode widgets: buttons and text helpers."""

import pygame

from corredor.ui import theme


class Button:
    def __init__(self, rect, label, action, enabled=None, color=None, label_fn=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.label_fn = label_fn  # optional: label computed every frame
        self.action = action
        self.enabled = enabled or (lambda: True)
        self.color = color or theme.ACCENT

    def draw(self, surface, mouse):
        active = self.enabled()
        hover = active and self.rect.collidepoint(mouse)
        fill = theme.lerp_color(theme.PANEL, self.color, 0.55 if hover else 0.3)
        if not active:
            fill = theme.PANEL
        pygame.draw.rect(surface, fill, self.rect, border_radius=4)
        pygame.draw.rect(surface, self.color if active else theme.PANEL_BORDER,
                         self.rect, 1, border_radius=4)
        label = self.label_fn() if self.label_fn else self.label
        text = theme.font(13, True).render(label, True,
                                           theme.TEXT if active else theme.TEXT_DIM)
        surface.blit(text, text.get_rect(center=self.rect.center))

    def click(self, pos):
        if self.rect.collidepoint(pos) and self.enabled():
            self.action()
            return True
        return False


def text(surface, value, pos, color=theme.TEXT, size=13, bold=False):
    rendered = theme.font(size, bold).render(str(value), True, color)
    surface.blit(rendered, pos)
    return rendered.get_height()


def wrap(value, width_chars):
    """Split a long line into chunks for a fixed-width font."""
    words, lines, line = str(value).split(" "), [], ""
    for word in words:
        if len(line) + len(word) + 1 > width_chars and line:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}" if line else word
    if line:
        lines.append(line)
    return lines


def text_block(surface, lines, x, y, max_y, width_chars, color=theme.TEXT, size=12):
    """Draw wrapped lines until max_y. Returns the next free y."""
    step = theme.font(size).get_linesize()
    for raw in lines:
        if isinstance(raw, tuple):
            raw, line_color = raw
        else:
            line_color = color
        for line in wrap(raw, width_chars):
            if y + step > max_y:
                return y
            text(surface, line, (x, y), line_color, size)
            y += step
    return y
