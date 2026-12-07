import unittest

from corredor.scenario.loader import load_scenario
from corredor.ui.viewport import Viewport
from tests.test_loader import BASIC


class ViewportTest(unittest.TestCase):
    def test_round_trip(self):
        vp = Viewport((0, 0, 800, 600), [(0, 0), (100, 50)], margin=0)
        sx, sy = vp.to_screen(50, 25)
        wx, wy = vp.to_world(sx, sy)
        self.assertAlmostEqual(wx, 50, delta=0.2)
        self.assertAlmostEqual(wy, 25, delta=0.2)

    def test_uniform_scale_and_centering(self):
        vp = Viewport((0, 0, 800, 600), [(0, 0), (100, 50)], margin=0)
        self.assertAlmostEqual(vp.scale, 8.0)
        self.assertEqual(vp.to_screen(0, 0), (0, 100))
        self.assertEqual(vp.to_screen(100, 50), (800, 500))

    def test_scenario_fits_rect(self):
        rect = (10, 20, 900, 500)
        vp = Viewport.for_scenario(rect, load_scenario(BASIC))
        for x, y in [(vp.min_x, vp.min_y), (vp.max_x, vp.max_y)]:
            self.assertTrue(vp.contains(*vp.to_screen(x, y)))


if __name__ == "__main__":
    unittest.main()
