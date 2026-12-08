"""Colors and fonts shared by every screen."""

import pygame

BG = (18, 22, 28)
PANEL = (28, 33, 42)
PANEL_BORDER = (55, 63, 78)
TEXT = (225, 230, 236)
TEXT_DIM = (140, 150, 165)
ACCENT = (90, 170, 250)
OK = (95, 200, 120)
WARN = (240, 190, 80)
DANGER = (235, 85, 80)

MAZE_EDGE = (85, 80, 70)
MAZE_COVERED = (150, 120, 60)
MAZE_NODE = (120, 112, 100)
ROUTE = (240, 120, 60)

PATH = (70, 110, 150)
MOTO_ONLY = (110, 90, 160)
BRIDGE = (100, 170, 220)
BRIDGE_DOWN = (200, 60, 60)
MST = (110, 230, 160)

BASE = (90, 170, 250)
CANDIDATE = (150, 150, 160)
TOWER = (240, 200, 90)
TRANSIT = (90, 100, 120)
HELIPORT = (180, 130, 230)
RADIUS = (240, 200, 90, 40)
RANGE = (235, 85, 80, 35)

CONVOY = (235, 85, 80)
SOLDIER = (120, 220, 255)
HELICOPTER = (200, 160, 255)
SHOT = (255, 240, 150)

SOLDIER_COLORS = {
    "infantry": (120, 220, 255),
    "sniper": (130, 255, 160),
    "gunner": (255, 150, 90),
}

_fonts = {}


def reset_fonts():
    """Forget cached fonts; they die when pygame is quit and re-initialised."""
    _fonts.clear()


def font(size=14, bold=False):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = pygame.font.SysFont("consolas,dejavusansmono,monospace",
                                         size, bold=bold)
    return _fonts[key]


def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
