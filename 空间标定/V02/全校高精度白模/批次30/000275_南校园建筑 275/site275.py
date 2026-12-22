"""Prepare the short building-owned aprons and the public surface handoff."""

import gzip
import hashlib
import math

import numpy as np

from basis275 import (
    ALONG, DEPTH, FRONT_TIE, GROUND_UNITS, HERE, INWARD, LENGTH, L2, OUTWARD, PART,
    REVISION, STAIR_BOTTOM_DEPTH, STAIR_END, STAIR_LOWER, STAIR_START, STAIR_STEPS, V02,
    json_write, local, xyz,
)


TILES = V02 / "M3-R18.7岭南路与北湖东岸" / "工作" / "沿街"
ROUTES = V02 / "M3-R18.6中央草坪与纪念建筑" / "工作" / "routes.json.gz"
SURFACES = (61, 62, 64, 65, 91, 135)
ACCESS_Z_FUDGE = 0.004


def read_gz(path):
    import json

    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TriangleField:
    def __init__(self, triangles, metadata):
        self.points = np.asarray(triangles, dtype=np.float64)
        self.tags = metadata
        self.low = self.points[:, :, :2].min(axis=1)
        self.high = self.points[:, :, :2].max(axis=1)

    def all(self, x, y):
        point = np.array([x, y])
        mask = np.all(point >= self.low - 0.000003, axis=1)
        mask &= np.all(point <= self.high + 0.000003, axis=1)
        candidates = mask.nonzero()[0]
        tri = self.points[candidates]
        if not len(tri):
            return []
        a, b, c = (tri[:, col] for col in range(3))
        u, v, w = b - a, c - a, point - a[:, :2]
        det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        usable = np.abs(det) > 1e-10
        safe = np.where(usable, det, 1)
        r = (w[:, 0] * v[:, 1] - w[:, 1] * v[:, 0]) / safe
        s = (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / safe
        contained = usable & (r > -1e-6) & (s > -1e-6) & (r + s < 1.000001)
        heights = a[:, 2] + r * u[:, 2] + s * v[:, 2]
        return [(float(heights[i]), self.tags[candidates[i]]) for i in contained.nonzero()[0]]


class Terrain:
    def __init__(self):
        meta = read_gz(TILES / "base.json.gz")["ground"]
        sections = []
        for index in SURFACES:
            record = meta[index]
            source = np.load(TILES / record["file"])
            tags = [(index, int(i), record["slots"][i]) for i in source["mi"]]
            sections.append(TriangleField(source["t"], tags))
        self.current = sections
        self.road = sections[1]
        old = read_gz(HERE / "terrain_input.json.gz")
        triangles = np.asarray(old["vertices"])[old["faces"]]
        self.frozen = TriangleField(triangles, [(0, 0, "V01 冻结地形")] * len(triangles))

    def sample(self, along, inward):
        x, y, _ = xyz(along, inward, 0)
        current = [hit for field in self.current for hit in field.all(x, y)]
        if current:
            return max(current)
        frozen = self.frozen.all(x, y)
        if not frozen:
            raise ValueError(f"地面超出取样：{along:.3f}, {inward:.3f}")
        return max(frozen)

    def grade(self, along, inward):
        return self.sample(along, inward)[0]

    def road_hit(self, along, inward):
        x, y, _ = xyz(along, inward, 0)
        return [hit for hit in self.road.all(x, y) if "园东路沥青" in hit[1][2]]

    def east_road_edge(self, along):
        lower, upper = -5.10, -1.15
        if not self.road_hit(along, lower) or self.road_hit(along, upper):
            raise ValueError(f"园东路东缘范围错误：{along}")
        for _ in range(16):
            center = (lower + upper) / 2
            if self.road_hit(along, center):
                lower = center
            else:
                upper = center
        return lower, max(self.road_hit(along, lower))[0]


def grid(lo, hi, pitch):
    count = max(1, math.ceil((hi - lo) / pitch))
    return [float(v) for v in np.linspace(lo, hi, count + 1)]


def grade_height(field, a, b):
    heights = [field.grade(s, d) for s in grid(a, b, 0.50) for d in grid(0, DEPTH, 0.65)]
    return round(max(heights) + 0.055, 2)


def apron(field, ident, start, end, inner, floor, entry):
    center_grade = field.grade(entry, FRONT_TIE)
    use_step = floor - center_grade > 0.145
    samples = grid(start, end, 0.40)
    samples.extend([entry] if start < entry < end else [])
    samples = sorted(set(samples))

    surface = [[(s, FRONT_TIE, field.grade(s, FRONT_TIE) + ACCESS_Z_FUDGE) for s in samples]]
    if use_step:
        step_depth = -0.31
        step_height = min(0.135, max(0.080, floor - center_grade - 0.043))
        surface.append([(s, step_depth, max(floor - step_height, field.grade(s, step_depth) + .007)) for s in samples])
        surface.append([(s, step_depth, floor) for s in samples])
    else:
        step_depth = None
    surface.append([(s, inner, floor) for s in samples])
    road_rows = []
    nearest = 10.0
    for s in grid(start, end, 0.45):
        edge, height = field.east_road_edge(s)
        nearest = min(nearest, FRONT_TIE - edge)
        road_rows.append({"along_m": s, "local_road_edge_m": edge, "xyz": xyz(s, edge, height),
                          "building_tie_xyz": xyz(s, FRONT_TIE, field.grade(s, FRONT_TIE) + ACCESS_Z_FUDGE)})
    return {
        "id": ident, "surface_local": surface, "entry_along": entry,
        "threshold_xyz": xyz(entry, inner, floor), "floor_z_m": floor,
        "front_edge_xyz": [xyz(*point) for point in surface[0]],
        "step_nosing_xyz": [xyz(*point) for point in surface[2]] if use_step else [],
        "step_depth_m": step_depth, "clear_to_east_asphalt_edge_m": nearest,
        "cross_sections": road_rows,
    }


def finish_at_wall(field, ident, start, end, inner, outer, transverse=False):
    samples = grid(start, end, 0.65)
    rows = []
    for depth in (inner, outer):
        line = [(depth, v) if transverse else (v, depth) for v in samples]
        rows.append([(s, d, field.grade(s, d) + ACCESS_Z_FUDGE) for s, d in line])
    return {"id": ident, "surface_local": rows}


def surface_difference(field, records):
    cut, fill = 0.0, 0.0
    lowest, highest, samples = 0.0, 0.0, 0
    for item in records:
        for lower, upper in zip(item["surface_local"], item["surface_local"][1:]):
            for a, b, c, d in zip(lower, lower[1:], upper[1:], upper):
                for tri in ((a, b, c), (a, c, d)):
                    p, q, r = tri
                    area = .5 * abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]))
                    if area < .000001:
                        continue
                    s, dep, level = (sum(col) / 3 for col in zip(*tri))
                    delta = level - field.grade(s, dep)
                    lowest = min(lowest, delta)
                    highest = max(highest, delta)
                    cut -= min(0, delta * area)
                    fill += max(0, delta * area)
                    samples += 1
    return {"method": "新增铺装顶面与现有显示地表的三角重心面积积分，未将基础埋深作为土方量。",
            "sample_count": samples, "surface_lowering_m3": cut, "surface_raise_m3": fill,
            "min_finished_vs_source_m": lowest, "max_finished_vs_source_m": highest}


def prepare():
    field = Terrain()
    aprons = []
    a_grade = {}
    for unit in GROUND_UNITS:
        z = grade_height(field, unit.start, unit.end)
        a_grade[unit.id] = z
        aprons.append(apron(field, unit.id, unit.start + 0.07, unit.end - 0.07,
                            unit.recess + 0.07, z, unit.entry))
    stair_z = grade_height(field, STAIR_START, STAIR_END)
    mid = sum(STAIR_LOWER) / 2
    stair_apron = apron(field, "L1-STAIR", STAIR_START + 0.17, STAIR_END - 0.17,
                        STAIR_BOTTOM_DEPTH, stair_z, mid)
    aprons.append(stair_apron)
    aprons.sort(key=lambda row: row["entry_along"])

    wall_aprons = [
        finish_at_wall(field, "east_drip", 0.03, LENGTH - 0.03, DEPTH, DEPTH + 0.18),
        finish_at_wall(field, "north_return", 0.04, DEPTH, 0.0, -0.18, True),
        finish_at_wall(field, "south_return", 0.04, DEPTH, LENGTH, LENGTH + 0.18, True),
    ]
    under_wall = {}
    for side, s_values, depth_values in (
        ("east", grid(0, LENGTH, 0.50), [DEPTH]),
        ("north", [0.0], grid(0, DEPTH, 0.55)),
        ("south", [LENGTH], grid(0, DEPTH, 0.55)),
    ):
        under_wall[side] = [(s, d, field.grade(s, d)) for s in s_values for d in depth_values]

    road = next(row for row in read_gz(ROUTES) if row["key"] == "way/301016542")
    centerline = [row[1:5] for row in road["z"] if 165.85 <= row[2] <= 235.0]
    sample_sources = {
        str(path.relative_to(V02)): fingerprint(path)
        for path in [TILES / "base.json.gz", *(TILES / f"surf{i}.npz" for i in SURFACES), ROUTES,
                     HERE / "terrain_input.json.gz"]
    }
    data = {
        "part_id": PART, "geometry_revision": REVISION, "source_ids": ["GRADE-R187", "DESIGN-275"],
        "source_sha256": sample_sources, "entry_aprons": aprons, "drip_aprons": wall_aprons,
        "below_wall_existing_grade_local": under_wall, "unit_floor_z_m": a_grade,
        "stair_floor_z_m": stair_z, "road_centerline_reference_xyz_and_original_z": centerline,
        "front_tie_local_inward_m": FRONT_TIE, "front_wall_outward_world_xy": OUTWARD,
        "front_southward_axis_world_xy": ALONG, "front_inward_axis_world_xy": INWARD,
        "minimum_clearance_to_east_asphalt_m": min(row["clear_to_east_asphalt_edge_m"] for row in aprons),
        "tie_in_target": "现有地表采样 +0.004m。道路、路缘、公共步道与树池由总图施工。",
        "display_cut_fill_estimate": surface_difference(field, [*aprons, *wall_aprons]),
    }
    json_write(HERE / "site_grade.json", data)
    features = []
    for row in aprons:
        props = {"entry_id": row["id"], "outward_xy": OUTWARD, "threshold_xyz_m": row["threshold_xyz"],
                 "clear_to_asphalt_m": row["clear_to_east_asphalt_edge_m"],
                 "keep_open": "店门或外梯入口，公共步道沿界面连续。"}
        features.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": row["front_edge_xyz"]},
                         "properties": {**props, "role": "building_to_public_walk_edge"}})
        if row["step_nosing_xyz"]:
            features.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": row["step_nosing_xyz"]},
                             "properties": {**props, "role": "step_nosing"}})
    features.append({"type": "Feature", "geometry": {"type": "LineString",
                                                      "coordinates": [xyz(0, 0, field.grade(0, 0)), xyz(LENGTH, 0, field.grade(LENGTH, 0))]},
                     "properties": {"role": "west_wall_foot_reference", "outward_xy": OUTWARD}})
    first_rise = stair_z + (L2 - stair_z) / (2 * STAIR_STEPS) + .003
    nosing_span = (STAIR_LOWER[0] + .014, STAIR_LOWER[1] - .014)
    features.append({"type": "Feature", "geometry": {"type": "LineString",
                 "coordinates": [xyz(s, STAIR_BOTTOM_DEPTH, first_rise) for s in nosing_span]},
                 "properties": {"role": "first_internal_stair_nosing", "entry_id": "L1-STAIR",
                                "outward_xy": OUTWARD, "keep_open": "楼梯前过渡口"}})
    south_limit, _ = local(574.25637, 165.91005)
    passage = [xyz(s, -1.76, field.grade(s, -1.76)) for s in grid(LENGTH, south_limit, 2.4)]
    features.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": passage},
                     "properties": {"role": "public_walk_reserve", "keep_open": "沿园东路东侧通往松园路口",
                                    "state": "inferred"}})
    json_write(HERE / "site_handoff.geojson",
               {"type": "FeatureCollection", "coordinate_reference": "V01 translated EPSG:32649, EGM2008 display metres",
                "part_id": PART, "features": features})
    for row in aprons:
        print(row["id"], "threshold", [round(x, 3) for x in row["threshold_xyz"]],
              "edge", [round(x, 3) for x in row["front_edge_xyz"][len(row["front_edge_xyz"]) // 2]],
              "road clearance", round(row["clear_to_east_asphalt_edge_m"], 3),
              "step", row["step_depth_m"])


if __name__ == "__main__":
    prepare()
