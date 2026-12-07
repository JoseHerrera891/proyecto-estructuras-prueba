"""World <-> screen coordinate transform (pure math, no pygame)."""


class Viewport:
    """Fits the bounding box of both graphs into a screen rectangle.

    The same uniform scale is used on both axes so distances and ranges
    keep their proportions on screen.
    """

    def __init__(self, rect, points, margin=30):
        self.rect = rect  # (x, y, width, height) in pixels
        xs = [p[0] for p in points] or [0.0]
        ys = [p[1] for p in points] or [0.0]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        span_x = max(self.max_x - self.min_x, 1e-6)
        span_y = max(self.max_y - self.min_y, 1e-6)
        x, y, w, h = rect
        self.scale = min((w - 2 * margin) / span_x, (h - 2 * margin) / span_y)
        used_w = span_x * self.scale
        used_h = span_y * self.scale
        self.offset_x = x + (w - used_w) / 2
        self.offset_y = y + (h - used_h) / 2

    @classmethod
    def for_scenario(cls, rect, scenario, margin=30):
        points = [(p.x, p.y) for p in scenario.elevated.positions()]
        points += [(scenario.maze.node(n).x, scenario.maze.node(n).y)
                   for n in scenario.maze.vertex_ids()]
        return cls(rect, points, margin)

    def to_screen(self, x, y):
        return (int(round(self.offset_x + (x - self.min_x) * self.scale)),
                int(round(self.offset_y + (y - self.min_y) * self.scale)))

    def to_world(self, sx, sy):
        return (self.min_x + (sx - self.offset_x) / self.scale,
                self.min_y + (sy - self.offset_y) / self.scale)

    def length(self, world_length):
        return max(1, int(round(world_length * self.scale)))

    def contains(self, sx, sy):
        x, y, w, h = self.rect
        return x <= sx < x + w and y <= sy < y + h
