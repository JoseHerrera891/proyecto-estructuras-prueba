"""Builds a Scenario from the team JSON schema (see docs for the format)."""

import json

from corredor.algorithms.traversal import is_connected_pair
from corredor.domain.catalog import (ENEMY_TYPES, SOLDIER_TYPES, TIME_LIMIT, EnemyType,
                                     SoldierType)
from corredor.domain.elevated import BASE, CANDIDATE, POSITION_KINDS, Connection, Position
from corredor.domain.maze import Corridor, MazeNode
from corredor.domain.networks import ElevatedNetwork, MazeNetwork
from corredor.scenario.model import HelicopterSpec, Params, Scenario
from corredor.scenario.validation import Checker, ScenarioError


def _parse_position(chk, raw, i, seen):
    where = f"elevated.positions[{i}]"
    pos_id = chk.identifier(chk.field(raw, "id", where), where, seen)
    x = chk.number(chk.field(raw, "x", where), f"{where}.x", positive=True)
    y = chk.number(chk.field(raw, "y", where), f"{where}.y", positive=True)
    kind = chk.field(raw, "kind", where)
    if kind not in POSITION_KINDS:
        chk.fail(f"{where}.kind: must be one of {', '.join(POSITION_KINDS)}")
    height = chk.number(chk.field(raw, "height", where, 0), f"{where}.height",
                        non_negative=True)
    radius = chk.number(chk.field(raw, "watch_radius", where, 0),
                        f"{where}.watch_radius", non_negative=True)
    if kind == CANDIDATE and radius is not None and radius <= 0:
        chk.fail(f"{where}.watch_radius: a candidate needs a positive radius")
    if None in (pos_id, x, y, height, radius) or kind not in POSITION_KINDS:
        return None
    return Position(pos_id, x, y, kind, height, radius)


def _parse_connection(chk, raw, i, seen, net):
    where = f"elevated.connections[{i}]"
    before = len(chk.errors)
    if not isinstance(raw, dict):
        return chk.fail(f"{where}: expected an object")
    conn_id = chk.identifier(chk.field(raw, "id", where), where, seen)
    u, v = chk.field(raw, "from", where), chk.field(raw, "to", where)
    for end in (u, v):
        if end is not None and not net.has_vertex(end):
            chk.fail(f"{where}: unknown position '{end}'")
    if u is not None and u == v:
        chk.fail(f"{where}: both ends are '{u}'")
    times = {}
    for key in ("foot_time", "moto_time"):
        raw_time = chk.field(raw, key, where, None)
        times[key] = None if raw_time is None else chk.number(
            raw_time, f"{where}.{key}", positive=True)
    if raw.get("foot_time") is None and raw.get("moto_time") is None:
        chk.fail(f"{where}: allows no transport mode")
    bridge = raw.get("bridge")
    resistance, current, rebuild, crew = 0, 0, 0.0, 0
    if bridge is not None:
        resistance = chk.integer(chk.field(bridge, "resistance", f"{where}.bridge"),
                                 f"{where}.bridge.resistance", positive=True)
        current = chk.integer(chk.field(bridge, "current", f"{where}.bridge", resistance),
                              f"{where}.bridge.current", positive=True)
        if None not in (resistance, current) and current > resistance:
            chk.fail(f"{where}.bridge.current: cannot exceed the maximum resistance")
        rebuild = chk.number(chk.field(bridge, "rebuild_time", f"{where}.bridge"),
                             f"{where}.bridge.rebuild_time", positive=True)
        crew = chk.integer(chk.field(bridge, "crew", f"{where}.bridge", 1),
                           f"{where}.bridge.crew", non_negative=True)
    if len(chk.errors) > before:
        return None
    conn = Connection(conn_id, times["foot_time"], times["moto_time"],
                      is_bridge=bridge is not None, max_resistance=resistance,
                      rebuild_time=rebuild, rebuild_crew=crew)
    conn.resistance = current
    return u, v, conn


def parse_elevated(chk, raw):
    net = ElevatedNetwork()
    seen = set()
    for i, item in enumerate(chk.items(raw, "positions", "elevated")):
        position = _parse_position(chk, item, i, seen)
        if position is not None:
            if position.kind == BASE and net.base_id is not None:
                chk.fail(f"elevated.positions[{i}]: second base '{position.id}'")
                continue
            net.add_position(position)
    if net.base_id is None:
        chk.fail("elevated: exactly one position must be the base")
    seen_edges = set()
    for i, item in enumerate(chk.items(raw, "connections", "elevated")):
        parsed = _parse_connection(chk, item, i, seen_edges, net)
        if parsed is not None:
            net.add_connection(*parsed)
    return net


def parse_maze(chk, raw):
    maze = MazeNetwork()
    seen = set()
    for i, item in enumerate(chk.items(raw, "nodes", "maze")):
        where = f"maze.nodes[{i}]"
        node_id = chk.identifier(chk.field(item, "id", where), where, seen)
        x = chk.number(chk.field(item, "x", where), f"{where}.x")
        y = chk.number(chk.field(item, "y", where), f"{where}.y")
        if None not in (node_id, x, y):
            maze.add_node(MazeNode(node_id, x, y))
    seen_edges = set()
    for i, item in enumerate(chk.items(raw, "corridors", "maze")):
        where = f"maze.corridors[{i}]"
        before = len(chk.errors)
        cid = chk.identifier(chk.field(item, "id", where), where, seen_edges)
        u, v = chk.field(item, "from", where), chk.field(item, "to", where)
        for end in (u, v):
            if end is not None and not maze.has_vertex(end):
                chk.fail(f"{where}: unknown node '{end}'")
        if u is not None and u == v:
            chk.fail(f"{where}: both ends are '{u}'")
        length = chk.number(chk.field(item, "length", where), f"{where}.length",
                            positive=True)
        speed = chk.number(chk.field(item, "speed", where), f"{where}.speed",
                           positive=True)
        if len(chk.errors) == before:
            maze.add_corridor(u, v, Corridor(cid, length, speed))
    maze.entrance = chk.field(raw, "entrance", "maze")
    maze.exit = chk.field(raw, "exit", "maze")
    for label, node in (("entrance", maze.entrance), ("exit", maze.exit)):
        if node is not None and not maze.has_vertex(node):
            chk.fail(f"maze.{label}: unknown node '{node}'")
    if maze.entrance is not None and maze.entrance == maze.exit:
        chk.fail("maze: entrance and exit must be different")
    elif (maze.has_vertex(maze.entrance or "") and maze.has_vertex(maze.exit or "")
          and not is_connected_pair(maze, maze.entrance, maze.exit)):
        chk.fail("maze: no path joins the entrance and the exit")
    return maze


def parse_params(chk, raw):
    raw = raw or {}
    values = {}
    rules = {
        "budget": dict(non_negative=True), "k_max": dict(positive=True),
        "d0": dict(positive=True), "alpha": dict(non_negative=True),
        "beta": dict(non_negative=True), "tick": dict(positive=True),
    }
    # The 300 s resistance limit is a fixed rule of the statement, not a parameter.
    if "time_limit" in raw and raw["time_limit"] != TIME_LIMIT:
        chk.fail(f"params.time_limit: fixed at {TIME_LIMIT:.0f} s by the rules")
    for key, rule in rules.items():
        if key in raw:
            where = f"params.{key}"
            if key in ("budget", "k_max"):
                values[key] = chk.integer(raw[key], where, **rule)
            else:
                values[key] = chk.number(raw[key], where, **rule)
    return Params(**{k: v for k, v in values.items() if v is not None})


def parse_convoy(chk, raw):
    convoy = {}
    if not isinstance(raw, dict):
        chk.fail("convoy: expected an object with counts per enemy type")
        return convoy
    for key, count in raw.items():
        if key not in ENEMY_TYPES:
            chk.fail(f"convoy.{key}: unknown enemy type")
            continue
        value = chk.integer(count, f"convoy.{key}", non_negative=True)
        if value:
            convoy[key] = value
    if not convoy:
        chk.fail("convoy: at least one machine is required")
    return convoy


def parse_units(chk, raw):
    """Optional unit tables. Keys are fixed (behaviour such as splash belongs
    to each specialty); numbers default to the statement tables."""
    soldiers, enemies = dict(SOLDIER_TYPES), dict(ENEMY_TYPES)
    if raw is None:
        return soldiers, enemies
    if not isinstance(raw, dict):
        chk.fail("units: expected an object")
        return soldiers, enemies
    for key, spec in (raw.get("soldiers") or {}).items():
        where = f"units.soldiers.{key}"
        base = SOLDIER_TYPES.get(key)
        if base is None or not isinstance(spec, dict):
            chk.fail(f"{where}: unknown soldier type or not an object")
            continue
        cost = chk.integer(spec.get("cost", base.cost), f"{where}.cost", positive=True)
        damage = chk.integer(spec.get("damage", base.damage), f"{where}.damage",
                            positive=True)
        reach = chk.number(spec.get("range", base.base_range), f"{where}.range",
                           positive=True)
        freq = chk.number(spec.get("frequency", base.frequency), f"{where}.frequency",
                          positive=True)
        if None not in (cost, damage, reach, freq):
            soldiers[key] = SoldierType(key, base.name, cost, damage, reach, freq,
                                        base.splash)
    for key, spec in (raw.get("enemies") or {}).items():
        where = f"units.enemies.{key}"
        base = ENEMY_TYPES.get(key)
        if base is None or not isinstance(spec, dict):
            chk.fail(f"{where}: unknown enemy type or not an object")
            continue
        hp = chk.integer(spec.get("hp", base.max_hp), f"{where}.hp", positive=True)
        reward = chk.integer(spec.get("reward", base.reward), f"{where}.reward",
                             non_negative=True)
        if None not in (hp, reward):
            enemies[key] = EnemyType(key, base.name, hp, reward)
    return soldiers, enemies


def parse_helicopters(chk, raw):
    specs, seen = [], set()
    for i, item in enumerate(raw or []):
        where = f"helicopters[{i}]"
        heli_id = chk.identifier(chk.field(item, "id", where), where, seen)
        speed = chk.number(chk.field(item, "speed", where), f"{where}.speed",
                           positive=True)
        cost = chk.integer(chk.field(item, "cost", where), f"{where}.cost",
                           non_negative=True)
        uses = chk.integer(chk.field(item, "max_uses", where),
                           f"{where}.max_uses", positive=True)
        if None not in (heli_id, speed, cost, uses):
            specs.append(HelicopterSpec(heli_id, speed, cost, uses))
    return specs


def parse_scenario(data, source=None):
    """Validate a decoded JSON document and build the Scenario."""
    chk = Checker()
    if not isinstance(data, dict):
        raise ScenarioError(["root: expected a JSON object"])
    elevated = parse_elevated(chk, chk.field(data, "elevated", "root") or {})
    maze = parse_maze(chk, chk.field(data, "maze", "root") or {})
    params = parse_params(chk, data.get("params"))
    convoy = parse_convoy(chk, chk.field(data, "convoy", "root"))
    helicopters = parse_helicopters(chk, data.get("helicopters"))
    soldier_types, enemy_types = parse_units(chk, data.get("units"))
    chk.raise_if_errors()
    name = data.get("name") or (source or "scenario")
    return Scenario(name, elevated, maze, params, convoy, helicopters, source,
                    soldier_types, enemy_types)


def load_scenario(path):
    """Read and validate a scenario file chosen by the user."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise ScenarioError([f"cannot read file: {exc}"]) from exc
    except json.JSONDecodeError as exc:
        raise ScenarioError([f"invalid JSON: {exc}"]) from exc
    return parse_scenario(data, source=path)
