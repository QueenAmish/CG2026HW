"""Cut the local display terrain around the building and form the two approaches."""

from math import hypot

from mathutils import Vector
from mathutils.bvhtree import BVHTree

import basis219 as b
from geometry219 import MeshParts


WEST_DOOR = -2.53
WEST_STAIR = (-3.62, -1.44)
WEST_TREAD = 0.33
WEST_LANDING = 0.80
WEST_STAIRS_START = b.WEST - WEST_LANDING - 2 * WEST_TREAD


def ease(t):
    t = max(0.0, min(t, 1.0))
    return t * t * (3.0 - 2.0 * t)


def gap_to_interval(value, bounds):
    return max(bounds[0] - value, value - bounds[1], 0.0)


def wall_distance(u, v):
    main = hypot(gap_to_interval(u, (b.JOIN, b.EAST)), gap_to_interval(v, (b.SOUTH, b.NORTH)))
    annex = hypot(gap_to_interval(u, (b.WEST, b.JOIN)), gap_to_interval(v, (b.SOUTH, b.ANNEX_NORTH)))
    return min(main, annex)


def grid(low, high, target):
    intervals = round((high - low) / target)
    return [low + i * (high - low) / intervals for i in range(intervals + 1)]


class Ground:
    def __init__(self):
        data = b.terrain_input()
        self.frozen_vertices = [(*b.station(x, y), z) for x, y, z in data["vertices"]]
        self.frozen_faces = data["faces"]
        self.frozen = BVHTree.FromPolygons(self.frozen_vertices, self.frozen_faces, all_triangles=True)
        self.surface = None

    @staticmethod
    def hit_z(tree, u, v):
        location = tree.ray_cast(Vector((u, v, 90)), Vector((0, 0, -1)), 100)[0]
        if location is None:
            raise ValueError(f"Missing terrain at {(u,v)}")
        return location.z

    def frozen_z(self, u, v):
        return self.hit_z(self.frozen, u, v)

    def at(self, u, v):
        return self.hit_z(self.surface, u, v)

    def east_apron_z(self, u, v):
        road_z = self.frozen_z(b.EAST_APRON_END, v)
        fraction = ease((u - b.EAST) / (b.EAST_APRON_END - b.EAST))
        return b.FLOOR * (1.0 - fraction) + road_z * fraction

    def grade(self, u, v, original):
        # A small trim at the masonry toe leaves the ungraded slip-side yard in place.
        outside_blend = ease(min(u - b.X_SITE[0], b.X_SITE[1] - u, v - b.Y_SITE[0], b.Y_SITE[1] - v) / 0.65)
        fit = 0.064 * (1 - ease(wall_distance(u, v) / 1.33))
        grade = original + outside_blend * fit
        if u < b.EAST:
            return grade
        edge_v = min(max(v, b.EAST_APRON_Y[0]), b.EAST_APRON_Y[1])
        apron = self.east_apron_z(u, edge_v)
        if v <= b.EAST_APRON_Y[1]:
            blend = 1.0 - ease(gap_to_interval(v, b.EAST_APRON_Y) / 0.86)
            blend *= 1.0 - ease(gap_to_interval(u, (b.EAST, b.EAST_APRON_END)) / 0.85)
            return grade + outside_blend * blend * (apron - grade)
        apron_to_road = ease((v - b.EAST_APRON_Y[1]) / (b.Y_SITE[1] - b.EAST_APRON_Y[1]))
        blend = 1.0 - ease(gap_to_interval(u, b.EAST_PATH_X) / 0.75)
        side_transition = ease((v - b.EAST_APRON_Y[1]) / 0.65)
        return grade + outside_blend * (1 - apron_to_road) * (1 - side_transition * (1 - blend)) * (apron - grade)

    def axis_stations(self):
        """Keep frozen triangle-edge crossings on all four patch boundaries."""
        x0, x1 = b.X_SITE
        y0, y1 = b.Y_SITE
        stations = set(grid(x0, x1, 1.6)) | {b.WEST, b.JOIN, b.EAST, WEST_STAIRS_START,
                                                b.EAST - 0.08, *b.EAST_PATH_X, 217.55, 214.07}
        offsets = set(grid(y0, y1, 0.58)) | {b.NORTH, b.SOUTH, b.ANNEX_NORTH, 7.18, -6.53,
                                             *WEST_STAIR, *b.EAST_APRON_Y, b.ENTRY_Y, 8.72}
        for face in self.frozen_faces:
            for first, second in zip(face, (*face[1:], face[0])):
                a, c = self.frozen_vertices[first], self.frozen_vertices[second]
                for y in (y0, y1):
                    if min(a[1], c[1]) < y < max(a[1], c[1]):
                        x = a[0] + (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1])
                        if x0 < x < x1:
                            stations.add(x)
                for x in (x0, x1):
                    if min(a[0], c[0]) < x < max(a[0], c[0]):
                        y = a[1] + (c[1] - a[1]) * (x - a[0]) / (c[0] - a[0])
                        if y0 < y < y1:
                            offsets.add(y)
        return [sorted({round(t, 6) for t in axis}) for axis in (stations, offsets)]

    @staticmethod
    def is_paved(u, v):
        north_lane = b.JOIN < u < b.EAST and b.NORTH < v < 7.18
        south_lane = b.WEST < u < b.EAST and -6.53 < v < b.SOUTH
        east_apron = b.EAST < u < b.EAST_APRON_END and b.EAST_APRON_Y[0] < v < b.EAST_APRON_Y[1]
        east_path = b.EAST_PATH_X[0] < u < b.EAST_PATH_X[1] and b.EAST_APRON_Y[1] < v
        west_entry = b.X_SITE[0] < u < b.WEST and WEST_STAIR[0] < v < WEST_STAIR[1]
        return north_lane or south_lane or east_apron or east_path or west_entry

    def create_patch(self, building):
        xs, ys = self.axis_stations()
        parts = MeshParts()
        index = {}
        shifts = []
        fill = cut = area = 0.0

        def vert(u, v):
            key = (u, v)
            if key not in index:
                original = self.frozen_z(u, v)
                adjusted = self.grade(u, v, original)
                index[key] = len(parts.vertices)
                parts.vertices.append((u, v, adjusted))
                shifts.append(adjusted - original)
            return index[key]

        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                u, v = (x0 + x1) / 2, (y0 + y1) / 2
                if wall_distance(u, v) <= 0.0:
                    continue
                purpose = "paving" if self.is_paved(u, v) else "ground"
                face = (vert(x0, y0), vert(x1, y0), vert(x1, y1), vert(x0, y1))
                triangle_area = (x1 - x0) * (y1 - y0) / 2
                for triangle in ((face[0], face[1], face[2]), (face[0], face[2], face[3])):
                    parts.faces.append(triangle)
                    parts.finishes.append(purpose)
                    area += triangle_area
                    fill += triangle_area * sum(max(shifts[j], 0) for j in triangle) / 3
                    cut += triangle_area * sum(max(-shifts[j], 0) for j in triangle) / 3

        patch = building.mesh("site.patch", "校园地表回接与门前铺装", "site", parts, walk="support", layer="ground",
                              sources=("V01-SITE-219", "AIR-2024"), solid=False)
        for face in patch.data.polygons:
            face.use_smooth = True
        self.surface = BVHTree.FromPolygons(parts.vertices, parts.faces, all_triangles=True)
        return {"mask_world_xy": [list(b.world(*point)) for point in b.SITE_RING],
                "building_void_world_xy": [list(b.world(*point)) for point in b.WALL_RING],
                "regraded_ring_area_m2": round(area, 3), "sampled_fill_m3": round(fill, 3),
                "sampled_cut_m3": round(cut, 3), "site_max_raise_m": round(max(shifts), 4),
                "site_max_lower_m": round(-min(shifts), 4),
                "cut_fill_scope": "outside wall line only, excluding basin and footings",
                "integration": "mask the campus display ground inside mask_world_xy before adding site.patch"}

    def west_steps(self, building):
        base = self.at(WEST_STAIRS_START - 0.10, WEST_DOOR)
        rise = (b.FLOOR - base) / 3
        a = WEST_STAIRS_START
        p = (a, a + WEST_TREAD, a + 2 * WEST_TREAD, b.WEST)
        stops = [base + rise, base + 2 * rise, b.FLOOR]
        bottom = min(self.at(a - 0.03, y) for y in WEST_STAIR) - 0.08
        section = [(p[0], bottom), (p[3], bottom), (p[3], stops[-1]), (p[2], stops[-1]),
                   (p[2], stops[1]), (p[1], stops[1]), (p[1], stops[0]), (p[0], stops[0])]
        building.mesh("site.west-steps", "西端检修门室外踏步", "stair",
                      MeshParts().along_y(*WEST_STAIR, section, "concrete"), walk="support", layer="ground",
                      sources=("V01-SITE-219", "PLAN-219"))
        return [(p[0] - 0.15, WEST_DOOR, self.at(p[0] - 0.15, WEST_DOOR)),
                *[((a + c) / 2, WEST_DOOR, z) for a, c, z in zip(p, p[1:], stops)]]
