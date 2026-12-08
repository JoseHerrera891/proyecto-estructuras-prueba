"""Draws both graphs and every unit on the map area."""

import math

import pygame

from corredor.domain.elevated import BASE, CANDIDATE, HELIPORT
from corredor.domain.units import IN_TOWER, STOPPED
from corredor.ui import theme
from corredor.ui.info_cards import distance_to_segment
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
        self.reveal = None         # PlanStep: draw the plan only up to this step
        self.show_legend = False
        self.legend_button = pygame.Rect(self.rect.right - 92, self.rect.y + 8, 84, 24)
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

    def item_at(self, sx, sy):
        """What else lies under a click: ("convoy", None), ("connection", id),
        ("corridor", id) or None. The convoy wins, then G_E edges."""
        sim, p = self.sim, (sx, sy)
        convoy = self.screen(*sim.convoy.position(sim.maze))
        if math.hypot(convoy[0] - sx, convoy[1] - sy) <= 14:
            return ("convoy", None)
        for kind, net, tolerance in (("connection", sim.elevated, 6),
                                     ("corridor", sim.maze, 7)):
            best, best_d = None, tolerance
            for edge in net.edges():
                a, b = net.vertex(edge.u), net.vertex(edge.v)
                d = distance_to_segment(p, self.screen(a.x, a.y), self.screen(b.x, b.y))
                if d <= best_d:
                    best, best_d = edge.id, d
            if best is not None:
                return (kind, best)
        return None

    # ---- drawing ----------------------------------------------------------
    def draw(self, surface):
        surface.fill(theme.BG, self.rect)
        self.overlay.fill((0, 0, 0, 0))
        self._draw_circles()
        surface.blit(self.overlay, self.rect.topleft)
        self._draw_maze(surface)
        self._draw_elevated(surface)
        self._draw_positions(surface)
        self._draw_units(surface)
        self._draw_legend(surface)
        pygame.draw.rect(surface, theme.PANEL_BORDER, self.rect, 1)

    LEGEND = (
        ("line", theme.MAZE_EDGE, "Maze corridor (convoy)"),
        ("line", theme.MAZE_COVERED, "Corridor watched by a tower"),
        ("line", theme.DANGER, "Dangerous corridor (red = more)"),
        ("thin", theme.ROUTE, "Convoy planned route"),
        ("thin", theme.PATH, "Path for soldiers"),
        ("line", theme.BRIDGE, "Bridge (resistance left/max)"),
        ("dash", theme.BRIDGE_DOWN, "Destroyed bridge"),
        ("thin", theme.MST, "Minimum spanning tree"),
        ("square", theme.BASE, "Base: bought soldiers appear here"),
        ("triangle", theme.TOWER, "Tower: 3 slots (yellow = reserved)"),
        ("ring", theme.CANDIDATE, "Candidate not chosen"),
        ("ring", theme.HELIPORT, "Heliport"),
        ("dot", theme.SOLDIER, "Soldier outside a tower"),
        ("dot", theme.CONVOY, "Convoy (number = machines alive)"),
        ("ring", theme.ACCENT, "Click anything on the map for details"),
    )

    def toggle_legend(self, pos):
        """Handle a click on the legend button. True if it was clicked."""
        if self.legend_button.collidepoint(pos):
            self.show_legend = not self.show_legend
            return True
        return False

    def _draw_legend(self, surface):
        button = self.legend_button
        pygame.draw.rect(surface, theme.PANEL, button, border_radius=4)
        pygame.draw.rect(surface, theme.ACCENT, button, 1, border_radius=4)
        label = theme.font(12, True).render("Legend " + ("x" if self.show_legend else "?"),
                                            True, theme.TEXT)
        surface.blit(label, label.get_rect(center=button.center))
        if not self.show_legend:
            return
        box = pygame.Rect(button.right - 290, button.bottom + 6, 290, 22 + 18 * len(self.LEGEND))
        shade = pygame.Surface(box.size, pygame.SRCALPHA)
        shade.fill((20, 24, 30, 235))
        surface.blit(shade, box.topleft)
        pygame.draw.rect(surface, theme.PANEL_BORDER, box, 1)
        y = box.y + 10
        for shape, color, text in self.LEGEND:
            cx, cy = box.x + 22, y + 7
            if shape in ("line", "thin"):
                pygame.draw.line(surface, color, (cx - 12, cy), (cx + 12, cy),
                                 5 if shape == "line" else 2)
            elif shape == "dash":
                self._dashed(surface, color, (cx - 12, cy), (cx + 12, cy), dash=5)
            elif shape == "square":
                pygame.draw.rect(surface, color, (cx - 6, cy - 6, 12, 12))
            elif shape == "triangle":
                pygame.draw.polygon(surface, color, [(cx, cy - 7), (cx - 7, cy + 6),
                                                     (cx + 7, cy + 6)])
            elif shape == "ring":
                pygame.draw.circle(surface, color, (cx, cy), 6, 2)
            else:
                pygame.draw.circle(surface, color, (cx, cy), 5)
            surface.blit(theme.font(12).render(text, True, theme.TEXT), (box.x + 44, y))
            y += 18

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
        covered = self.reveal.covered if self.reveal else sim.plan.selection.covered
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
        if sim.convoy.decision is None:  # before the battle: cheapest route by t(e)
            route = sim.plan.initial_vertices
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
        if self.reveal:
            tree_ids = self.reveal.tree_edges
        else:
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
                elif conn.destroyed:
                    text = f"down: needs {conn.rebuild_crew} idle at base"
                surface.blit(theme.font(11).render(text, True, color), (mid[0] + 4, mid[1] - 14))
            else:
                color = theme.PATH if conn.foot_time is not None else theme.MOTO_ONLY
                pygame.draw.line(surface, color, pa, pb, 2)
            if self.show_mst and edge.id in tree_ids:
                pygame.draw.line(surface, theme.MST, pa, pb, 3 if self.reveal else 1)
            if self.reveal and edge.id == self.reveal.focus_edge:
                color = theme.MST if self.reveal.focus_ok else theme.DANGER
                pygame.draw.line(surface, color, pa, pb, 7)
                mid = ((pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2)
                pygame.draw.circle(surface, color, mid, 14, 2)

    def _draw_positions(self, surface):
        sim = self.sim
        small = theme.font(11)
        for pos in sim.elevated.positions():
            p = self.screen(pos.x, pos.y)
            outside = not sim.plan.tree.contains(pos.id)
            if pos.kind == BASE:
                pygame.draw.rect(surface, theme.BASE, (p[0] - 9, p[1] - 9, 18, 18))
            elif self.reveal:
                self._draw_revealed(surface, pos, p, outside)
            elif pos.id in sim.towers:
                tower = sim.towers[pos.id]
                pygame.draw.polygon(surface, theme.TOWER, [(p[0], p[1] - 12),
                                    (p[0] - 10, p[1] + 8), (p[0] + 10, p[1] + 8)])
                for i in range(tower.capacity):
                    if i < len(tower.occupants):
                        kind = sim.soldiers[tower.occupants[i]].type.key
                        color = theme.SOLDIER_COLORS[kind]
                    elif i < len(tower.occupants) + tower.reserved:
                        color = theme.WARN
                    else:
                        color = theme.PANEL_BORDER
                    pygame.draw.rect(surface, color, (p[0] - 13 + i * 9, p[1] + 11, 7, 5))
            elif pos.kind == CANDIDATE:
                color = theme.PANEL_BORDER if outside else theme.CANDIDATE
                pygame.draw.circle(surface, color, p, 7, 2)
            elif pos.kind == HELIPORT:
                pygame.draw.circle(surface, theme.HELIPORT, p, 9, 2)
                surface.blit(small.render("H", True, theme.HELIPORT), (p[0] - 3, p[1] - 7))
            else:
                pygame.draw.circle(surface, theme.TRANSIT, p, 4)
            if pos.id in self.selected:
                pygame.draw.circle(surface, theme.ACCENT, p, 15, 2)
            if self.show_labels:
                surface.blit(small.render(pos.id, True, theme.TEXT_DIM), (p[0] + 10, p[1] - 6))

    def _draw_revealed(self, surface, pos, p, outside):
        """A position as the planning step shows it: chosen tower or candidate."""
        step = self.reveal
        if pos.id in step.towers:
            pygame.draw.polygon(surface, theme.TOWER, [(p[0], p[1] - 12),
                                (p[0] - 10, p[1] + 8), (p[0] + 10, p[1] + 8)])
        elif pos.kind == CANDIDATE:
            color = theme.PANEL_BORDER if outside else theme.CANDIDATE
            pygame.draw.circle(surface, color, p, 7, 2)
        elif pos.kind == HELIPORT:
            pygame.draw.circle(surface, theme.HELIPORT, p, 9, 2)
        else:
            pygame.draw.circle(surface, theme.TRANSIT, p, 4)
        if pos.id == step.focus_tower:
            pygame.draw.circle(surface, theme.TOWER, p, 18, 3)
        score = step.scores.get(pos.id)
        if score is not None:
            label = theme.font(11, True).render(f"S={score:.1f}", True, theme.WARN)
            box = label.get_rect(midbottom=(p[0], p[1] - 20))
            pygame.draw.rect(surface, theme.BG, box.inflate(4, 2))
            surface.blit(label, box)

    def _draw_units(self, surface):
        sim = self.sim
        cx, cy = self.screen(*sim.convoy.position(sim.maze))
        for shot in sim.recent_shots:
            tower = sim.elevated.position(shot.tower_id)
            pygame.draw.line(surface, theme.SHOT, self.screen(tower.x, tower.y), (cx, cy), 1)
        idle_offsets = {}
        for soldier in sim.soldiers.values():
            if soldier.state == IN_TOWER:
                continue
            x, y = self.screen(*sim.soldier_position(soldier))
            if soldier.position is not None:  # stacked at a vertex
                n = idle_offsets.get(soldier.position, 0)
                idle_offsets[soldier.position] = n + 1
                x, y = x - 12 + (n % 5) * 6, y + 14 + (n // 5) * 6
            color = theme.SOLDIER_COLORS[soldier.type.key]
            pygame.draw.circle(surface, color, (x, y), 3)
            if soldier.state == STOPPED:
                pygame.draw.circle(surface, theme.DANGER, (x, y), 5, 1)
        for flight in sim.air.flights:
            hx, hy = self.screen(*flight.position(sim.elevated, sim.time))
            pygame.draw.polygon(surface, theme.HELICOPTER,
                                [(hx, hy - 8), (hx - 7, hy + 6), (hx + 7, hy + 6)])
            label = f"{flight.heli.id} x{len(flight.aboard)}"
            surface.blit(theme.font(11).render(label, True, theme.HELICOPTER), (hx + 9, hy - 6))
        alive = sim.convoy.alive()
        if alive:
            pygame.draw.circle(surface, theme.CONVOY, (cx, cy), 11)
            text = theme.font(12, True).render(str(len(alive)), True, theme.BG)
            surface.blit(text, text.get_rect(center=(cx, cy)))
            total = sum(m.type.max_hp for m in sim.convoy.machines)
            ratio = sum(m.hp for m in alive) / total
            pygame.draw.rect(surface, theme.PANEL_BORDER, (cx - 16, cy - 20, 32, 4))
            pygame.draw.rect(surface, theme.OK, (cx - 16, cy - 20, int(32 * ratio), 4))

    @staticmethod
    def _dashed(surface, color, a, b, dash=8):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(1, int(length // dash))
        for i in range(0, steps, 2):
            t0, t1 = i / steps, min(1.0, (i + 1) / steps)
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            pygame.draw.line(surface, color, p0, p1, 3)
