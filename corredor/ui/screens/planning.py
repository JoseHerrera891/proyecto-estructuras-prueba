"""Planning screen: replays Kruskal and the tower rounds one step at a time."""

import pygame

from corredor.algorithms.planning_steps import planning_steps
from corredor.ui import theme
from corredor.ui.layout import GUIDE_HEIGHT, HEIGHT, MAP_RECT, MAP_WIDTH, PANEL_RECT
from corredor.ui.map_view import MapView
from corredor.ui.screens.base import Screen
from corredor.ui.widgets import Button, text, text_block

STEP_SECONDS = 1.2
PHASE_NAMES = {"intro": "1/2 MINIMUM SPANNING TREE", "mst": "1/2 MINIMUM SPANNING TREE",
               "mst_done": "1/2 MINIMUM SPANNING TREE", "towers": "2/2 TOWER SELECTION",
               "done": "2/2 TOWER SELECTION"}


class PlanningScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.map = MapView(app.sim, MAP_RECT)
        self.map.show_radius = True
        self.steps = planning_steps(app.sim)
        self.index = 0
        self.playing = False
        self.timer = 0.0
        self.panel = pygame.Rect(PANEL_RECT)
        self._build_buttons()
        self._show()

    def _build_buttons(self):
        x, w = self.panel.x + 10, (self.panel.width - 50) // 4
        y = self.panel.bottom - 98
        last = len(self.steps) - 1
        self.buttons = [  # Back, Play, Next, Skip, Prepare the defense
            Button((x, y, w, 34), "< Back", self.back, lambda: self.index > 0),
            Button((x + (w + 10), y, w, 34), "", self.toggle_play,
                   label_fn=lambda: "Pause" if self.playing else "Play"),
            Button((x + 2 * (w + 10), y, w, 34), "Next >", self.next,
                   lambda: self.index < last),
            Button((x + 3 * (w + 10), y, w, 34), "Skip >>", self.skip,
                   lambda: self.index < last),
            Button((x, self.panel.bottom - 52, self.panel.width - 20, 40),
                   "Prepare the defense  (ENTER)", self.app.show_battle, color=theme.OK),
        ]

    def _show(self):
        self.map.reveal = self.steps[self.index]

    def next(self):
        if self.index < len(self.steps) - 1:
            self.index += 1
            self._show()
        else:
            self.playing = False

    def back(self):
        if self.index > 0:
            self.index -= 1
            self._show()

    def skip(self):
        self.index = len(self.steps) - 1
        self.playing = False
        self._show()

    def toggle_play(self):
        self.playing = not self.playing
        self.timer = 0.0

    def update(self, dt):
        if not self.playing:
            return
        self.timer += dt
        if self.timer >= STEP_SECONDS:
            self.timer = 0.0
            self.next()

    def click(self, pos):
        if self.map.toggle_legend(pos):
            return
        for button in self.buttons:
            if button.click(pos):
                return

    def key(self, key):
        actions = {pygame.K_RIGHT: self.next, pygame.K_LEFT: self.back,
                   pygame.K_SPACE: self.toggle_play, pygame.K_END: self.skip,
                   pygame.K_RETURN: self.app.show_battle}
        if key in actions:
            actions[key]()

    def draw(self, surface):
        surface.fill(theme.BG)
        self.map.draw(surface)
        step = self.steps[self.index]
        bar = pygame.Rect(0, 0, MAP_WIDTH, GUIDE_HEIGHT)
        pygame.draw.rect(surface, theme.PANEL, bar)
        text(surface, f"PLANNING {PHASE_NAMES[step.phase]}  -  step {self.index + 1} of "
             f"{len(self.steps)}", (10, 13), theme.TEXT, 15, True)
        self._draw_panel(surface, step)
        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            button.draw(surface, mouse)
        text(surface, "[<-/->] step  [SPACE] play  [END] skip  [ENTER] continue  "
             "[L] load another", (10, HEIGHT - 22), theme.TEXT_DIM, 12)

    def _draw_panel(self, surface, step):
        panel = self.panel
        pygame.draw.rect(surface, theme.PANEL, panel)
        x, bottom = panel.x + 14, panel.bottom - 110
        y = panel.y + 14
        y += text(surface, step.title, (x, y), theme.ACCENT, 17, True) + 8
        color = theme.TEXT
        if step.focus_ok is not None:
            color = theme.OK if step.focus_ok else theme.DANGER
        y = text_block(surface, [step.message], x, y, bottom, 50, color, 14) + 14
        pygame.draw.line(surface, theme.PANEL_BORDER, (x, y), (panel.right - 14, y))
        y += 8
        y += text(surface, "Previous steps", (x, y), theme.TEXT_DIM, 12, True) + 4
        history = [s.message for s in reversed(self.steps[:self.index])]
        text_block(surface, history, x, y, bottom, 62, theme.TEXT_DIM, 12)
