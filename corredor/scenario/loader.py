"""Builds a Scenario from the team JSON schema (see docs for the format)."""

import json

from corredor.algorithms.traversal import is_connected_pair
from corredor.domain.catalog import ENEMY_TYPES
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
    resistance, rebuild, crew = 0, 0.0, 0
    if bridge is not None:
        resistance = chk.integer(chk.field(bridge, "resistance", f"{where}.bridge"),
                                 f"{where}.bridge.resistance", positive=True)
        rebuild = chk.number(chk.field(bridge, "rebuild_time", f"{where}.bridge"),
                             f"{where}.bridge.rebuild_time", positive=True)
        crew = chk.integer(chk.field(bridge, "crew", f"{where}.bridge", 1),
                           f"{where}.bridge.crew", non_negative=True)
    if len(chk.errors) > before:
        return None
    conn = Connection(conn_id, times["foot_time"], times["moto_time"],
                      is_bridge=bridge is not None, max_resistance=resistance,
                      rebuild_time=rebuild, rebuild_crew=crew)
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
