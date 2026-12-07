"""Draws both graphs and every unit on the map area."""

import math

import pygame

from corredor.domain.elevated import BASE, CANDIDATE, HELIPORT
from corredor.ui import theme
from corredor.ui.viewport import Viewport


class MapView:
    def __init__(self, sim, rect):
        self.sim = sim
        self.rect = pygame.Rect(rect)
        self.viewport = Viewport.for_scenario(tuple(self.rect), sim.scenario, margin=40)
        self.show_mst = True
        self.show_radius = False
        self.show_danger = True
        self.show_ranges = False
        self.show_labels = True
        self.selected = set()      # highlighted G_E positions
        self.overlay = pygame.Surface(self.rect.size, pygame.SRCALPHA)

    def screen(self, x, y):
        return self.viewport.to_screen(x, y)

    # ---- hit testing ------------------------------------------------------
    def position_at(self, sx, sy, radius=12):
        best, best_d = None, radius
        for pos in self.sim.elevated.positions():
            px, py = self.screen(pos.x, pos.y)
            d = math.hypot(px - sx, py - sy)
            if d <= best_d:
                best, best_d = pos.id, d
        return best

    # ---- drawing ----------------------------------------------------------
    def draw(self, surface):
        surface.fill(theme.BG, self.rect)
        self.overlay.fill((0, 0, 0, 0))
        self._draw_circles()
        surface.blit(self.overlay, self.rect.topleft)
        self._draw_maze(surface)
        self._draw_elevated(surface)
        pygame.draw.rect(surface, theme.PANEL_BORDER, self.rect, 1)

    def _local(self, x, y):
        sx, sy = self.screen(x, y)
        return (sx - self.rect.x, sy - self.rect.y)

    def _draw_circles(self):
        sim = self.sim
        if self.show_radius:
            for pos in sim.elevated.candidates():
                if sim.plan.tree.contains(pos.id):
                    pygame.draw.circle(self.overlay, theme.RADIUS, self._local(pos.x, pos.y),
                                       self.viewport.length(pos.watch_radius))
        if self.show_ranges:
            for tid, tower in sim.towers.items():
                pos = sim.elevated.position(tid)
                for sid in tower.occupants:
                    reach = sim.soldiers[sid].type.effective_range(sim.params.beta,
                                                                   tower.height)
                    pygame.draw.circle(self.overlay, theme.RANGE, self._local(pos.x, pos.y),
                                       self.viewport.length(reach))

    def _draw_maze(self, surface):
        sim, maze = self.sim, self.sim.maze
        covered = sim.plan.selection.covered
        worst = max((w.weight / w.travel_time for w in sim.weights.values()), default=1)
        for edge in maze.edges():
            a, b = maze.node(edge.u), maze.node(edge.v)
            color = theme.MAZE_COVERED if edge.id in covered else theme.MAZE_EDGE
            info = sim.weights.get(edge.id)
            if self.show_danger and info and info.potential > 0 and worst > 1:
                ratio = (info.weight / info.travel_time - 1) / (worst - 1)
                color = theme.lerp_color(color, theme.DANGER, 0.3 + 0.7 * ratio)
            pygame.draw.line(surface, color, self.screen(a.x, a.y), self.screen(b.x, b.y), 6)
        route = sim.planned_route()
        for u, v in zip(route, route[1:]):
            a, b = maze.node(u), maze.node(v)
            pygame.draw.line(surface, theme.ROUTE, self.screen(a.x, a.y),
                             self.screen(b.x, b.y), 2)
        for nid in maze.vertex_ids():
            node = maze.node(nid)
            p = self.screen(node.x, node.y)
            special = nid in (maze.entrance, maze.exit)
            pygame.draw.circle(surface, theme.ROUTE if special else theme.MAZE_NODE, p,
                               7 if special else 4)
            if self.show_labels and special:
                label = "IN" if nid == maze.entrance else "OUT"
                surface.blit(theme.font(12, True).render(label, True, theme.TEXT),
                             (p[0] - 10, p[1] + 8))

    def _draw_elevated(self, surface):
        sim, net = self.sim, self.sim.elevated
        tree_ids = {e.id for e in sim.plan.tree.edges}
        for edge in net.edges():
            conn = edge.data
            a, b = net.position(edge.u), net.position(edge.v)
            pa, pb = self.screen(a.x, a.y), self.screen(b.x, b.y)
            if conn.is_bridge:
                color = theme.BRIDGE_DOWN if conn.destroyed else theme.BRIDGE
                if conn.destroyed:
                    self._dashed(surface, color, pa, pb)
                else:
                    pygame.draw.line(surface, color, pa, pb, 4)
                mid = ((pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2)
                text = f"{conn.resistance}/{conn.max_resistance}"
                if conn.destroyed and conn.rebuild_done_at is not None:
                    text = f"rebuild {conn.rebuild_done_at:.0f}s ({conn.rebuild_crew}p)"
                surface.blit(theme.font(11).render(text, True, color), (mid[0] + 4, mid[1] - 14))
            else:
                color = theme.PATH if conn.foot_time is not None else theme.MOTO_ONLY
                pygame.draw.line(surface, color, pa, pb, 2)
            if self.show_mst and edge.id in tree_ids:
                pygame.draw.line(surface, theme.MST, pa, pb, 1)

    @staticmethod
    def _dashed(surface, color, a, b, dash=8):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(1, int(length // dash))
        for i in range(0, steps, 2):
            t0, t1 = i / steps, min(1.0, (i + 1) / steps)
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            pygame.draw.line(surface, color, p0, p1, 3)
