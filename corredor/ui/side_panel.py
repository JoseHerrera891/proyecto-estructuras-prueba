"""Right panel: indicators, last message and the four tabs."""

import pygame

from corredor.ui import theme
from corredor.ui.info_tabs import draw_log, draw_plan, draw_routes
from corredor.ui.orders_tab import OrdersTab
from corredor.ui.widgets import Button, text

TABS = ("Orders", "Plan", "Routes", "Log")
HEADER = 118


class SidePanel:
    def __init__(self, app, rect):
        self.app = app
        self.rect = pygame.Rect(rect)
        self.tab = "Orders"
        x, w = self.rect.x + 8, (self.rect.width - 16) // len(TABS)
        self.tab_buttons = [Button((x + i * w, self.rect.y + HEADER, w - 4, 26), name,
                                   lambda n=name: self.select(n))
                            for i, name in enumerate(TABS)]
        body = (self.rect.x, self.rect.y + HEADER + 32, self.rect.width,
                self.rect.height - HEADER - 60)
        self.body = pygame.Rect(body)
        self.orders = OrdersTab(app, body)

    def select(self, name):
        self.tab = name

    def click(self, pos):
        for button in self.tab_buttons:
            if button.click(pos):
                return
        if self.tab == "Orders":
            self.orders.click(pos)

    def wheel(self, dy):
        if self.tab == "Orders":
            self.orders.wheel(dy)

    def draw(self, surface, mouse):
        pygame.draw.rect(surface, theme.PANEL, self.rect)
        pygame.draw.line(surface, theme.PANEL_BORDER, self.rect.topleft,
                         self.rect.bottomleft)
        self.draw_indicators(surface)
        for button in self.tab_buttons:
            button.color = theme.WARN if button.label == self.tab else theme.ACCENT
            button.draw(surface, mouse)
        sim = self.app.sim
        if self.tab == "Orders":
            self.orders.draw(surface, mouse)
        elif self.tab == "Plan":
            draw_plan(surface, self.body, sim)
        elif self.tab == "Routes":
            draw_routes(surface, self.body, sim, self.orders)
        else:
            draw_log(surface, self.body, sim)
        message, ok = self.app.message
        if message:
            color = theme.OK if ok else theme.DANGER
            text(surface, message[:62], (self.rect.x + 10, self.rect.bottom - 24), color, 12)

    def draw_indicators(self, surface):
        info = self.app.sim.indicators()
        x, y = self.rect.x + 10, self.rect.y + 8
        ratio = info["time"] / info["time_limit"]
        text(surface, f"Time {info['time']:6.1f}s / {info['time_limit']:.0f}s  "
             f"[{info['phase']}]", (x, y), theme.TEXT, 15, True)
        pygame.draw.rect(surface, theme.PANEL_BORDER, (x, y + 22, self.rect.width - 20, 5))
        pygame.draw.rect(surface, theme.ACCENT,
                         (x, y + 22, int((self.rect.width - 20) * ratio), 5))
        text(surface, f"Budget {info['budget_available']}  reserved "
             f"{info['budget_reserved']}  earned {info['earned']}", (x, y + 34), theme.OK)
        text(surface, f"Convoy {info['machines_alive']}/{info['machines_total']} alive, "
             f"{info['convoy_hp']} HP   kills {info['kills']}   damage "
             f"{info['damage_dealt']}", (x, y + 52), theme.CONVOY)
        states = ", ".join(f"{k} {v}" for k, v in sorted(info["soldier_states"].items()))
        text(surface, f"Soldiers {info['soldiers']}: {states or '-'}", (x, y + 70),
             theme.SOLDIER)
        down = ", ".join(info["destroyed_bridges"]) or "none"
        text(surface, f"Coverage {info['coverage'] * 100:.0f}%   bridges down: {down}",
             (x, y + 88), theme.BRIDGE)
