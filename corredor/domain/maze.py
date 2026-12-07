"""Entities of the maze graph G_M: nodes and corridors."""


class MazeNode:
    """Vertex payload of G_M."""

    __slots__ = ("id", "x", "y")

    def __init__(self, node_id, x, y):
        self.id = node_id
        self.x = x
        self.y = y


class Corridor:
    """Edge payload of G_M. Travel time t(e) = l(e) / v(e)."""

    __slots__ = ("id", "length", "speed")

    def __init__(self, corridor_id, length, speed):
        self.id = corridor_id
        self.length = length
        self.speed = speed

    @property
    def travel_time(self):
        return self.length / self.speed
