"""Conserve the surveyed rectangle and orient the east entrance by the corridor."""
from plate_layout import PlatePlan


class EastGate:
    side = "east"

    def __init__(self, plan):
        self.wall = plan.length
        self.depth = plan.depth
        self.lateral = self.depth - plan.corridor_y

    def uv(self, u, distance):
        return self.wall + distance, self.depth - u

    def station(self, distance):
        return self.uv(self.lateral, distance)

    def coords(self, u, v):
        return self.depth - v, u - self.wall


class Dorm116Plan(PlatePlan):
    def __init__(self, outline):
        ring = outline["coordinates"][0][:-1]
        start = min(range(len(ring)), key=lambda index: sum(ring[index]))
        ordered = ring[start:] + ring[:start]
        super().__init__({"type":"Polygon","coordinates":[ordered + ordered[:1]]})

    def door(self, options):
        self.corridor_south = options["corridor_south_m"]
        self.corridor_y = options["corridor_center_m"]
        return EastGate(self)
