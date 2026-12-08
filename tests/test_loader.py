import copy
import json
import os
import tempfile
import unittest

from corredor.scenario.loader import load_scenario, parse_scenario
from corredor.scenario.validation import ScenarioError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASIC = os.path.join(ROOT, "scenarios", "basico.json")
ADVANCED = os.path.join(ROOT, "scenarios", "avanzado.json")


def basic_data():
    with open(BASIC, encoding="utf-8") as fh:
        return json.load(fh)


class LoaderTest(unittest.TestCase):
    def assert_invalid(self, data, fragment):
        with self.assertRaises(ScenarioError) as ctx:
            parse_scenario(data)
        joined = "\n".join(ctx.exception.errors)
        self.assertIn(fragment, joined)

    def test_bundled_scenarios_load(self):
        for path in (BASIC, ADVANCED):
            scenario = load_scenario(path)
            self.assertIsNotNone(scenario.elevated.base_id)
            self.assertNotEqual(scenario.maze.entrance, scenario.maze.exit)

    def test_bridge_data(self):
        scenario = load_scenario(BASIC)
        bridge = scenario.elevated.connection("e6")
        self.assertTrue(bridge.is_bridge)
        self.assertEqual((bridge.max_resistance, bridge.rebuild_crew), (3, 2))
        self.assertFalse(scenario.elevated.connection("e5").allows("moto"))

    def test_bridge_current_resistance(self):
        data = basic_data()
        data["elevated"]["connections"][5]["bridge"]["current"] = 1
        bridge = parse_scenario(data).elevated.connection("e6")
        self.assertEqual((bridge.resistance, bridge.max_resistance), (1, 3))
        data["elevated"]["connections"][5]["bridge"]["current"] = 4
        self.assert_invalid(data, "cannot exceed")

    def test_time_limit_is_fixed(self):
        self.assertEqual(load_scenario(BASIC).params.time_limit, 300)
        data = basic_data()
        data["params"]["time_limit"] = 120
        self.assert_invalid(data, "fixed at 300")

    def test_units_from_json(self):
        data = basic_data()
        data["units"]["soldiers"]["sniper"]["cost"] = 250
        data["units"]["enemies"]["tank"]["hp"] = 300
        scenario = parse_scenario(data)
        self.assertEqual(scenario.soldier_types["sniper"].cost, 250)
        self.assertEqual(scenario.enemy_types["tank"].max_hp, 300)
        self.assertTrue(scenario.soldier_types["gunner"].splash)

    def test_units_default_to_statement_tables(self):
        data = basic_data()
        del data["units"]
        scenario = parse_scenario(data)
        self.assertEqual(scenario.soldier_types["infantry"].cost, 100)
        self.assertEqual(scenario.enemy_types["robot"].reward, 50)

    def test_units_validation(self):
        data = basic_data()
        data["units"]["soldiers"]["wizard"] = {"cost": 1}
        data["units"]["enemies"]["truck"]["hp"] = 0
        with self.assertRaises(ScenarioError) as ctx:
            parse_scenario(data)
        joined = "\n".join(ctx.exception.errors)
        self.assertIn("unknown soldier type", joined)
        self.assertIn("truck.hp: must be positive", joined)

    def test_second_base_rejected(self):
        data = basic_data()
        data["elevated"]["positions"][7]["kind"] = "base"
        self.assert_invalid(data, "second base")

    def test_negative_coordinate_rejected(self):
        data = basic_data()
        data["elevated"]["positions"][1]["x"] = -3
        self.assert_invalid(data, "must be positive")

    def test_unknown_vertex_in_connection(self):
        data = basic_data()
        data["elevated"]["connections"][0]["to"] = "NOPE"
        self.assert_invalid(data, "unknown position 'NOPE'")

    def test_maze_needs_path(self):
        data = basic_data()
        data["maze"]["corridors"] = [c for c in data["maze"]["corridors"]
                                     if c["to"] != "S"]
        self.assert_invalid(data, "no path joins")

    def test_entrance_equals_exit(self):
        data = basic_data()
        data["maze"]["exit"] = "E"
        self.assert_invalid(data, "must be different")

    def test_bad_corridor_speed(self):
        data = basic_data()
        data["maze"]["corridors"][0]["speed"] = 0
        self.assert_invalid(data, "speed: must be positive")

    def test_reports_all_errors(self):
        data = copy.deepcopy(basic_data())
        data["convoy"] = {"dragon": 1}
        data["params"]["alpha"] = -1
        with self.assertRaises(ScenarioError) as ctx:
            parse_scenario(data)
        self.assertGreaterEqual(len(ctx.exception.errors), 3)

    def test_invalid_json_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{ not json")
        try:
            with self.assertRaises(ScenarioError):
                load_scenario(fh.name)
        finally:
            os.remove(fh.name)


if __name__ == "__main__":
    unittest.main()
