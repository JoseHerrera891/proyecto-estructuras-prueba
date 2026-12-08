"""Popup opened by clicking a position: give orders right on the map.

At the base it can buy soldiers. At any position it lists the soldiers
there (click to select them) and offers every transport that can send the
selected soldiers to this position. It shares the selection with the
Orders tab, so both ways of giving orders stay in sync.
"""

import pygame

from corredor.domain.elevated import BASE, FOOT, MOTO
from corredor.ui import theme
from corredor.ui.transport_hints import ground_hint, heli_hint
from corredor.ui.widgets import Button

WIDTH, ROW, MAX_ROWS = 320, 18, 8


class MapPopup:
    def __init__(self, app, orders, map_rect):
        self.app = app
        self.orders = orders          # OrdersTab: selection and order helpers
        self.map_rect = pygame.Rect(map_rect)
        self.position = None          # G_E position id, None when closed
        self.anchor = (0, 0)
        self.rect = pygame.Rect(0, 0, WIDTH, 0)

    @property
    def sim(self):
        return self.app.sim

    @property
    def is_open(self):
        return self.position is not None

    def open(self, position_id, anchor):
        self.position = position_id
        self.anchor = anchor
        self.orders.set_destination(position_id)

    def close(self):
        self.position = None

    def soldiers_here(self):
        return [sid for sid in sorted(self.sim.soldiers)
                if self.sim.soldiers[sid].position == self.position]

    # ---- layout: rebuilt every call so it follows the simulation ------------
    def layout(self):
        """Returns (buttons, rows): rows are (rect, soldier id)."""
        sim, pid = self.sim, self.position
        x, y = 10, 30
        buttons, rows = [], []
        if sim.elevated.position(pid).kind == BASE:
            bw = (WIDTH - 40) // 3
            for i, key in enumerate(("infantry", "sniper", "gunner")):
                kind = sim.soldier_types[key]
                buttons.append(Button((x + i * (bw + 10), y, bw, 24),
                                      f"{kind.name} ${kind.cost}",
                                      lambda k=key: self.app.report(sim.recruit(k)),
                                      color=theme.SOLDIER_COLORS[key]))
            y += 32
        y += 18                                   # "Soldiers here" label
        for sid in self.soldiers_here()[:MAX_ROWS]:
            rows.append((pygame.Rect(x, y, WIDTH - 20, ROW), sid))
            y += ROW
        y += 24                                   # "Send selected here" label
        transports = [(lambda m=m: ground_hint(sim, self.orders.selected, pid, m),
                       lambda m=m: self.orders.order(m), theme.ACCENT) for m in (FOOT, MOTO)]
        transports += [(lambda h=h: heli_hint(sim, h, self.orders.selected, pid),
                        lambda h=h: self.orders.fly(h), theme.HELICOPTER)
                       for h in sorted(sim.helicopters)]
        for hint, action, color in transports:
            buttons.append(Button((x, y, WIDTH - 20, 24), "", action,
                                  enabled=lambda h=hint: h()[0],
                                  label_fn=lambda h=hint: h()[1], color=color))
            y += 30
        height = y + 4
        self._place(height)
        for b in buttons:
            b.rect.move_ip(self.rect.topleft)
        rows = [(r.move(self.rect.topleft), sid) for r, sid in rows]
        return buttons, rows

    def _place(self, height):
        ax, ay = self.anchor
        rect = pygame.Rect(ax + 18, ay - 20, WIDTH, height)
        if rect.right > self.map_rect.right - 6:
            rect.right = ax - 18
        rect.clamp_ip(self.map_rect.inflate(-12, -12))
        self.rect = rect
