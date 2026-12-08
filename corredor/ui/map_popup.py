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
from corredor.ui.widgets import Button, text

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
        """Keep the top-left fixed while open so buttons do not jump when the
        list grows: it is chosen for the tallest popup this position can have."""
        ax, ay = self.anchor
        tallest = 30 + 32 + 18 + MAX_ROWS * ROW + 24 + (2 + len(self.sim.helicopters)) * 30 + 4
        rect = pygame.Rect(ax + 18, ay - 20, WIDTH, tallest)
        if rect.right > self.map_rect.right - 6:
            rect.right = ax - 18
        rect.clamp_ip(self.map_rect.inflate(-12, -12))
        self.rect = pygame.Rect(rect.x, rect.y, WIDTH, height)

    # ---- input ------------------------------------------------------------
    def click(self, pos):
        """True if the popup used the click (so the map ignores it)."""
        if not self.is_open:
            return False
        buttons, rows = self.layout()
        if not self.rect.collidepoint(pos):
            return False
        if self._close_rect().collidepoint(pos):
            self.close()
            return True
        for button in buttons:
            if button.click(pos):
                return True
        for rect, sid in rows:
            if rect.collidepoint(pos):
                selected = self.orders.selected
                if sid in selected:
                    selected.remove(sid)
                else:
                    selected.append(sid)
        return True

    def _close_rect(self):
        return pygame.Rect(self.rect.right - 24, self.rect.y + 4, 20, 20)

    # ---- drawing ------------------------------------------------------------
    def draw(self, surface, mouse):
        if not self.is_open:
            return
        sim = self.sim
        buttons, rows = self.layout()
        rect = self.rect
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((24, 28, 36, 242))
        surface.blit(shade, rect.topleft)
        pygame.draw.rect(surface, theme.ACCENT, rect, 1, border_radius=4)
        pos = sim.elevated.position(self.position)
        title = f"{pos.id} - {pos.kind}"
        tower = sim.towers.get(pos.id)
        if tower is not None:
            title += f"  tower {len(tower.occupants)}/{tower.capacity}"
        text(surface, title, (rect.x + 10, rect.y + 8), theme.TEXT, 14, True)
        close = self._close_rect()
        text(surface, "x", (close.x + 6, close.y + 1), theme.TEXT_DIM, 14, True)
        for button in buttons:
            button.draw(surface, mouse)
        label_y = rect.y + (64 if pos.kind == BASE else 32)
        here = self.soldiers_here()
        text(surface, f"Soldiers here ({len(here)}): click to select" if here
             else "No soldiers here", (rect.x + 10, label_y), theme.TEXT_DIM, 11)
        for row, sid in rows:
            soldier = sim.soldiers[sid]
            chosen = sid in self.orders.selected
            if chosen:
                pygame.draw.rect(surface, theme.lerp_color(theme.PANEL, theme.ACCENT, 0.4), row)
            line = f"{'[x]' if chosen else '[ ]'} {sid} {soldier.type.name:<9} {soldier.state}"
            text(surface, line, (row.x + 4, row.y + 2), theme.SOLDIER_COLORS[soldier.type.key], 12)
        first = buttons[-len(sim.helicopters) - 2]
        count = len(self.orders.selected)
        text(surface, f"Send {count} selected soldier{'s' if count != 1 else ''} here:",
             (rect.x + 10, first.rect.y - 18), theme.ACCENT, 12, True)
