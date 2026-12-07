"""Interface smoke test with a dummy video driver (no window opens)."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

try:
    import pygame
except ImportError:  # pragma: no cover - pygame is optional for logic tests
    pygame = None

from corredor.scenario.loader import load_scenario
from corredor.sim.engine import FINISHED, Simulation
from tests.test_loader import ADVANCED


@unittest.skipIf(pygame is None, "pygame not installed")
class UiSmokeTest(unittest.TestCase):
    def setUp(self):
        from corredor.ui.app import App
        self.app = App()
        self.app.on_loaded(Simulation(load_scenario(ADVANCED)))

    def tearDown(self):
        pygame.quit()

    def test_order_flow_through_widgets(self):
        app, orders = self.app, self.app.panel.orders
        app.on_click(orders.buttons[1].rect.center)          # buy a sniper
        app.on_click((orders.rect.x + 30, orders.list_top + 5))
        target = app.sim.elevated.position(app.sim.plan.selection.tower_ids[0])
        app.on_click(app.map.screen(target.x, target.y))
        self.assertEqual(orders.destination, target.id)
        foot = next(b for b in orders.buttons if b.label == "Move on foot")
        app.on_click(foot.rect.center)
        self.assertTrue(app.message[1], app.message[0])

    def test_every_tab_draws_until_the_end(self):
        app = self.app
        app.on_key(pygame.K_SPACE)
        for tab in ("Orders", "Plan", "Routes", "Log"):
            app.panel.select(tab)
            app.sim.advance(40)
            app.draw()
        app.sim.advance(1000)
        app.draw()
        self.assertEqual(app.sim.phase, FINISHED)


if __name__ == "__main__":
    unittest.main()
