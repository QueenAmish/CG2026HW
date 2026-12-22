"""Align a regularized double-wing outline to each frozen local plan."""

import math


class BuildingFrame:
    def __init__(self, plan):
        ring = plan["coordinates"][0][:-1]
        if len(ring) != 20:
            raise ValueError("双翼地脚拓扑发生变化")
        a, b = ring[:2]
        self.length = math.dist(a, b)
        self.long = ((b[0] - a[0]) / self.length, (b[1] - a[1]) / self.length)
        self.cross = (-self.long[1], self.long[0])
        self.origin = a
        points = [self.uv(*xy) for xy in ring]
        self.depth = -sum(points[i][1] for i in (6, 7, 14, 15)) / 4
        self.origin = (a[0] - self.cross[0] * self.depth, a[1] - self.cross[1] * self.depth)
        pts = [self.uv(*xy) for xy in ring]
        avg = lambda axis, *ids: sum(pts[i][axis] for i in ids) / len(ids)
        self.bar_y = avg(1, 2, 3, 10, 11, 18, 19)
        self.wing_y = avg(1, 4, 5, 8, 9, 12, 13, 16, 17)
        west_neck = (avg(0, 17, 18), avg(0, 11, 12))
        east_neck = (avg(0, 9, 10), avg(0, 3, 4))
        self.wings = ((avg(0, 15, 16), avg(0, 13, 14)), (avg(0, 7, 8), avg(0, 5, 6)))
        self.necks = (west_neck, east_neck)
        self.outline_parts = [
            (0, self.bar_y, self.length, self.depth),
            *[(left, self.wing_y, right, self.bar_y) for left, right in self.necks],
            *[(left, 0, right, self.wing_y) for left, right in self.wings],
        ]
        self.cores = (
            {"x": west_neck[1] - 1.60, "bypass": west_neck[0] + .69},
            {"x": east_neck[0] + 1.60, "bypass": east_neck[1] - .77},
        )
        self.stair_low, self.stair_turn, self.stair_high = 8.10, 9.19, 12.15
        self.holes = [(c["x"] - 1.375, self.stair_low, c["x"] + 1.375, self.stair_high) for c in self.cores]
        self.hall_y = self.bar_y + 1.02
        self.shop_back = self.bar_y + 1.87

    def uv(self, x, y):
        dx, dy = x - self.origin[0], y - self.origin[1]
        return (dx * self.long[0] + dy * self.long[1], dx * self.cross[0] + dy * self.cross[1])

    def xy(self, u, v):
        return (self.origin[0] + u * self.long[0] + v * self.cross[0],
                self.origin[1] + u * self.long[1] + v * self.cross[1])

    def xyz(self, point):
        u, v, z = point
        return (*self.xy(u, v), z)


def front_rooms(opts, length):
    result = []
    for ix, item in enumerate(opts["ground_front"]):
        x0 = opts["ground_front"][ix-1]["end"] if ix else 0
        x1 = item.get("end", length)
        result.append(item | {"left": x0, "right": x1, "center": (x0 + x1) / 2})
    return result
