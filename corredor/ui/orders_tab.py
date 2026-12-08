"""Orders tab: buy soldiers, pick them, pick a destination and a transport."""

import pygame

from corredor.domain.catalog import SOLDIER_TYPES
from corredor.domain.elevated import FOOT, MOTO
from corredor.sim.engine import PLANNING
from corredor.ui import theme
from corredor.ui.transport_hints import ground_hint, heli_hint
from corredor.ui.widgets import Button, text

ROW = 20


class OrdersTab:
    def __init__(self, app, rect):
        self.app = app
        self.rect = pygame.Rect(rect)
        self.selected = []        # soldier ids in click order
        self.destination = None   # G_E position id
        self.scroll = 0
        x, y, w = self.rect.x + 10, self.rect.y + 8, self.rect.width - 20
        self.buttons = []
        bw = (w - 20) // 3
        for i, key in enumerate(("infantry", "sniper", "gunner")):
            kind = SOLDIER_TYPES[key]
            self.buttons.append(Button((x + i * (bw + 10), y, bw, 28),
                                       f"{kind.name} ${kind.cost}",
                                       lambda k=key: self.app.report(self.sim.recruit(k)),
                                       color=theme.SOLDIER_COLORS[key]))
        self.buttons.append(Button((x, y + 36, w, 28), "START BATTLE (space)",
                                   lambda: self.app.report(self.sim.start()),
                                   enabled=lambda: self.sim.phase == PLANNING,
                                   color=theme.OK))
        self.list_top = y + 100
        self.list_bottom = self.rect.bottom - 150
        ty = self.list_bottom + 34
        half = (w - 10) // 2
        for i, mode in enumerate((FOOT, MOTO)):
            hint = (lambda m=mode: ground_hint(self.sim, self.selected, self.destination, m))
            self.buttons.append(Button((x + i * (half + 10), ty, half, 28), mode,
                                       lambda m=mode: self.order(m),
                                       enabled=lambda h=hint: h()[0],
                                       label_fn=lambda h=hint: h()[1]))
        for i, heli_id in enumerate(sorted(self.sim.helicopters)):
            bx = x + (i % 2) * (half + 10)
            by = ty + 36 + (i // 2) * 34
            hint = (lambda h=heli_id: heli_hint(self.sim, h, self.selected, self.destination))
            self.buttons.append(Button((bx, by, half, 28), f"Fly {heli_id}",
                                       lambda h=heli_id: self.fly(h),
                                       enabled=lambda f=hint: f()[0],
                                       label_fn=lambda f=hint: f()[1],
                                       color=theme.HELICOPTER))

    @property
    def sim(self):
        return self.app.sim

    def order(self, mode):
        result = self.sim.move(self.selected, self.destination, mode)
        self.app.report(result)
        if result:
            self.selected = []

    def fly(self, heli_id):
        result = self.sim.fly(heli_id, self.selected, self.destination)
        self.app.report(result)
        if result:
            self.selected = []

    def set_destination(self, position_id):
        self.destination = position_id

    # ---- input ------------------------------------------------------------
    def click(self, pos):
        for button in self.buttons:
            if button.click(pos):
                return
        if self.list_top <= pos[1] < self.list_bottom and self.rect.collidepoint(pos):
            index = (pos[1] - self.list_top) // ROW + self.scroll
            ids = sorted(self.sim.soldiers)
            if 0 <= index < len(ids):
                sid = ids[index]
                if sid in self.selected:
                    self.selected.remove(sid)
                else:
                    self.selected.append(sid)

    def wheel(self, dy):
        visible = (self.list_bottom - self.list_top) // ROW
        limit = max(0, len(self.sim.soldiers) - visible)
        self.scroll = max(0, min(limit, self.scroll - dy))

    # ---- drawing ------------------------------------------------------------
    def draw(self, surface, mouse):
        sim, x = self.sim, self.rect.x + 10
        for button in self.buttons:
            button.draw(surface, mouse)
        dest = self.destination or "click a position on the map"
        text(surface, f"Destination: {dest}", (x, self.list_top - 28), theme.ACCENT, 13, True)
        text(surface, "Soldiers (click to select):", (x, self.list_top - 12),
             theme.TEXT_DIM, 11)
        ids = sorted(sim.soldiers)
        visible = (self.list_bottom - self.list_top) // ROW
        for row, sid in enumerate(ids[self.scroll:self.scroll + visible]):
            soldier = sim.soldiers[sid]
            y = self.list_top + row * ROW
            chosen = sid in self.selected
            if chosen:
                pygame.draw.rect(surface, theme.lerp_color(theme.PANEL, theme.ACCENT, 0.35),
                                 (x - 4, y, self.rect.width - 12, ROW - 2))
            mark = "[x]" if chosen else "[ ]"
            where = soldier.position or "moving"
            line = f"{mark} {sid} {soldier.type.name:<13} {soldier.state:<10} @{where}"
            text(surface, line, (x, y + 2), theme.SOLDIER_COLORS[soldier.type.key], 12)
        if not ids:
            text(surface, "No soldiers yet: buy some above.", (x, self.list_top + 4),
                 theme.TEXT_DIM, 12)
        footer = self.list_bottom + 6
        info = (f"Selected: {', '.join(self.selected) or '-'}   foot: 1, moto: 1-2, "
                f"heli: 1-4")
        text(surface, info, (x, footer), theme.TEXT_DIM, 11)
        for i, heli_id in enumerate(sorted(sim.helicopters)):
            heli = sim.helicopters[heli_id]
            state = "flying" if heli.busy else f"{heli.uses_left} uses left"
            text(surface, f"{heli_id}: ${heli.cost}, {state}",
                 (x + (i % 2) * 220, footer + 14), theme.HELICOPTER, 11)
