"""Interface smoke test with a dummy video driver (no window opens)."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

try:
    import pygame
except ImportError:  # pragma: no cover - pygame is optional for logic tests
    pygame = None

from corredor.domain.units import IN_TRANSIT
from corredor.scenario.loader import load_scenario
from corredor.sim.engine import FINISHED, Simulation
from tests.test_loader import ADVANCED


@unittest.skipIf(pygame is None, "pygame not installed")
class UiSmokeTest(unittest.TestCase):
    def setUp(self):
        from corredor.ui.app import App
        global PlanningScreen, ResultScreen
        from corredor.ui.screens.planning import PlanningScreen
        from corredor.ui.screens.result import ResultScreen
        self.app = App()
        self.app.on_loaded(Simulation(load_scenario(ADVANCED)))

    def tearDown(self):
        pygame.quit()

    def test_order_flow_through_widgets(self):
        app = self.app
        app.draw()                                          # planning screen
        app.on_key(pygame.K_RETURN)                         # -> battle screen
        battle = app.current
        orders = battle.panel.orders
        app.on_click(orders.buttons[1].rect.center)          # buy a sniper
        app.on_click((orders.rect.x + 30, orders.list_top + 5))
        target = app.sim.elevated.position(app.sim.plan.selection.tower_ids[0])
        app.on_click(battle.map.screen(target.x, target.y))
        self.assertEqual(orders.destination, target.id)
        foot = next(b for b in orders.buttons if b.label == "foot")
        app.on_click(foot.rect.center)
        self.assertTrue(app.message[1], app.message[0])

    def test_orders_from_map_popup(self):
        app = self.app
        app.on_key(pygame.K_RETURN)
        battle, sim = app.current, app.sim
        base = next(p for p in sim.elevated.positions() if p.kind == "base")
        app.on_click(battle.map.screen(base.x, base.y))
        self.assertEqual(battle.popup.position, base.id)
        buttons, _ = battle.popup.layout()
        app.on_click(buttons[0].rect.center)                # buy infantry
        _, rows = battle.popup.layout()
        app.on_click(rows[0][0].center)                     # select it
        sid = rows[0][1]
        self.assertEqual(battle.panel.orders.selected, [sid])
        target = sim.elevated.position(sim.plan.selection.tower_ids[0])
        app.on_click(battle.map.screen(target.x, target.y))
        self.assertEqual(battle.popup.position, target.id)
        app.draw()
        buttons, _ = battle.popup.layout()
        app.on_click(buttons[0].rect.center)                # send on foot
        self.assertTrue(app.message[1], app.message[0])
        self.assertEqual(sim.soldiers[sid].state, IN_TRANSIT)
        self.assertEqual(battle.panel.orders.selected, [])
        app.on_key(pygame.K_ESCAPE)
        self.assertFalse(battle.popup.is_open)

    def test_info_cards_on_map_click(self):
        app = self.app
        app.on_key(pygame.K_RETURN)
        battle, sim = app.current, app.sim

        def middle(net, edge):
            a, b = net.vertex(edge.u), net.vertex(edge.v)
            pa, pb = battle.map.screen(a.x, a.y), battle.map.screen(b.x, b.y)
            return ((pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2)

        bridge = next(e for e in sim.elevated.edges() if e.data.is_bridge)
        app.on_click(middle(sim.elevated, bridge))
        self.assertEqual(battle.card.item, ("connection", bridge.id))
        app.draw()
        convoy = battle.map.screen(*sim.convoy.position(sim.maze))
        app.on_click(convoy)
        self.assertEqual(battle.card.item, ("convoy", None))
        app.draw()
        app.on_key(pygame.K_ESCAPE)
        self.assertFalse(battle.card.is_open)

    def test_planning_steps_navigation(self):
        app = self.app
        planning = app.current
        self.assertEqual(planning.index, 0)
        app.on_key(pygame.K_RIGHT)
        self.assertEqual(planning.index, 1)
        self.assertIs(planning.map.reveal, planning.steps[1])
        app.on_key(pygame.K_LEFT)
        app.on_key(pygame.K_LEFT)                           # stays on the first step
        self.assertEqual(planning.index, 0)
        app.on_key(pygame.K_SPACE)                          # autoplay
        planning.update(1.3)
        self.assertEqual(planning.index, 1)
        app.on_click(planning.buttons[3].rect.center)       # skip to the end
        self.assertEqual(planning.index, len(planning.steps) - 1)
        self.assertFalse(planning.playing)
        for i in range(len(planning.steps)):
            planning.index = i
            planning._show()
            app.draw()
        app.on_click(planning.buttons[4].rect.center)       # prepare the defense
        self.assertIs(app.current, app.battle)
        self.assertIsNone(app.battle.map.reveal)

    def test_screens_from_planning_to_result(self):
        app = self.app
        self.assertIsInstance(app.current, PlanningScreen)
        app.on_key(pygame.K_RETURN)
        self.assertIs(app.current, app.battle)
        app.on_key(pygame.K_SPACE)
        for tab in ("Orders", "Plan", "Routes", "Log"):
            app.battle.panel.select(tab)
            app.current.update(40)
            app.draw()
        app.current.update(1000)
        self.assertEqual(app.sim.phase, FINISHED)
        self.assertIsInstance(app.current, ResultScreen)
        app.draw()
        app.on_click(app.current.buttons[0].rect.center)    # view battlefield
        self.assertIs(app.current, app.battle)
        app.draw()


if __name__ == "__main__":
    unittest.main()
