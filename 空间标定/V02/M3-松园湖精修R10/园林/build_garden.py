"""Build R10_Garden in V01 world coordinates from the frozen support mesh."""

import json
import math
import sys
from bisect import bisect_right
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
INPUTS = HERE / "取证暂存"
sys.path.insert(0, str(HERE))

from garden_components import Mesh, garden_palette
from garden_pavilion import DECK_EDGE, PAD, PAVILION_XY, build_pavilion, outline_curve, expanded


REVISION = "R10-GARDEN-01"
AREA = (184.0, 295.0, 465.0, 414.0)
ROAD_APPROACH = [(307.55, 323.82), (304.46, 325.56), (300.45, 327.90), (296.08, 330.71),
                 (293.17, 332.64), (291.70, 334.22), (291.58, 335.32)]
ALUMNI_APPROACH = [(324.95, 366.66), (332.88, 369.62)]
SHANSI_ENTRY = [(213.50, 340.15), (214.67, 345.28), (216.05, 354.91)]
SONGTAO_SOUTH = [(382.5, 297.95), (396.7, 297.32), (406.3, 298.29), (417.6, 299.05), (432.8, 301.46)]
ALUMNI_ORIGIN = (339.16823322178413, 363.22559430530106)
ALUMNI_ANGLE = math.radians(20.45)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Ground:
    def __init__(self):
        with np.load(INPUTS / "园林局部支承.npz") as data:
            self.vertices = data["vertices"]
            self.faces = data["faces"]
            self.source_indices = data["source_face_indices"]
        self.tree = BVHTree.FromPolygons(self.vertices.tolist(), self.faces[:, :3].tolist(), all_triangles=True)

    def hit(self, x, y):
        location, normal, index, distance = self.tree.ray_cast((x, y, 80.0), (0, 0, -1), 100.0)
        if location is None:
            raise ValueError(f"Outside the saved R09 support at {(x, y)}")
        return float(location.z), int(self.faces[index, 3]), int(self.source_indices[index])

    def z(self, x, y):
        return self.hit(x, y)[0]


class Line:
    def __init__(self, points):
        self.points = [tuple(p) for p in points]
        self.lengths = [0.0]
        for a, b in zip(self.points, self.points[1:]):
            self.lengths.append(self.lengths[-1] + math.dist(a, b))

    @property
    def length(self):
        return self.lengths[-1]

    def at(self, station):
        s = max(0.0, min(self.length, station))
        i = max(0, min(len(self.points) - 2, bisect_right(self.lengths, s) - 1))
        a, b = self.points[i:i + 2]
        mix = (s - self.lengths[i]) / (self.lengths[i + 1] - self.lengths[i])
        return (a[0] + (b[0] - a[0]) * mix, a[1] + (b[1] - a[1]) * mix)

    def axes(self, station, look=.25):
        a, b = self.at(station - look), self.at(station + look)
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        return (dx / length, dy / length), (-dy / length, dx / length)

    def offset(self, station, offset):
        x, y = self.at(station)
        _, (nx, ny) = self.axes(station)
        return (x + nx * offset, y + ny * offset)

    def stations(self, start, end, spacing):
        n = max(1, math.ceil((end - start) / spacing))
        return [start + (end - start) * i / n for i in range(n + 1)]


def point_in(x, y, poly):
    hit = False
    a = poly[-1]
    for b in poly:
        if (b[1] > y) != (a[1] > y):
            hit ^= x < (a[0] - b[0]) * (y - b[1]) / (a[1] - b[1]) + b[0]
        a = b
    return hit


class NearLine:
    def __init__(self, points, margin):
        self.segments = []
        x, y = zip(*points, strict=True)
        self.bounds = min(x) - margin, min(y) - margin, max(x) + margin, max(y) + margin
        self.limit = margin**2
        for a, b in zip(points, points[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            self.segments.append((a[0], a[1], dx, dy, dx * dx + dy * dy))

    def contains(self, x, y):
        x0, y0, x1, y1 = self.bounds
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        for a, b, dx, dy, squared in self.segments:
            px, py = x - a, y - b
            t = max(0.0, min(1.0, (px * dx + py * dy) / squared))
            if (px - t * dx)**2 + (py - t * dy)**2 <= self.limit:
                return True
        return False


def create_collection(parent, name):
    collection = bpy.data.collections.new(name)
    parent.children.link(collection)
    return collection


class Build:
    def __init__(self):
        self.root = create_collection(bpy.context.scene.collection, "R10_Garden")
        self.collections = {label: create_collection(self.root, f"R10 · 园林 · {label}") for label in
                            ("亭身", "亭台", "水岸", "校道收口", "设施", "草本与湿缝")}
        self.root["coordinate_system"] = "EPSG:32649 / V01 local metric; EGM2008 display Z"
        self.root["geometry_revision"] = REVISION
        self.root["scope"] = "Songyuan Lake / Shansi / alumni west approach / Songtao site edges"
        self.palette = garden_palette()
        self.terrain = Ground()
        self.source = read_json(INPUTS / "园林局部支承.json")
        self.water_z = float(self.source["water"]["level_display_m"])
        self.wet_poly = self.source["water"]["water_outline_display"]["coordinates"][0]
        self.shoreline = Line(self.wet_poly)
        self.water_mask = NearLine(self.wet_poly, .19)
        self.path_masks = []
        self.building_masks = []
        for row in self.source["buildings"]:
            shape = row["shape"]
            polys = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
            for outline, *holes in polys:
                x, y = zip(*outline, strict=True)
                self.building_masks.append(((min(x), min(y), max(x), max(y)), outline))
        self.pavilion_mask = expanded(outline_curve(DECK_EDGE), 2.73)
        self.records = {"geometry_revision": REVISION, "source_inputs": self.source["inputs"], "water_display_z_m": self.water_z,
                        "authoring_bounds_xy_m": AREA, "coordinate_system": dict(self.root.items()),
                        "components": [], "control_vertices": [], "ray_probes": [], "support_contacts": [], "footpaths": []}
        self.planter_arc = None

    def emit(self, part, label, layer, mesh, status, sources, elements=None, description=None):
        label = "G10 · " + label
        obj = mesh.object(label, self.collections[layer], self.palette)
        cid = "R10.GARDEN." + part
        obj["part_id"] = "SYSU-SC-R10-SITE-SONGYUAN"
        obj["entity_id"] = "SYSU-SC-R10-SITE-" + part.split(".")[0].upper()
        obj["geometry_revision"] = REVISION
        obj["component_id"] = cid
        obj["evidence_state"] = status
        obj["source_ids"] = ", ".join(sources)
        local_xyz = np.asarray(mesh.vertices)
        bounds = np.asarray([local_xyz.min(axis=0), local_xyz.max(axis=0)])
        if np.any(bounds[0, :2] < AREA[:2]) or np.any(bounds[1, :2] > AREA[2:]):
            raise ValueError(f"{cid} escaped the R10 bounds {bounds.tolist()}")
        spec = {"component_id": cid, "name": label, "collection": layer, "part_id": obj["part_id"],
                "entity_id": obj["entity_id"], "geometry_revision": REVISION, "evidence_state": status,
                "sources": sources, "bounds_m": np.round(bounds, 5).tolist(), "vertices": len(local_xyz),
                "faces": len(mesh.faces), "materials": list(dict.fromkeys(mesh.face_material))}
        if elements is not None:
            spec["elements"] = elements
        if description is not None:
            spec["description"] = description
        self.records["components"].append(spec)
        for axis in (0, 1, 2):
            index = int(np.argmax(local_xyz[:, axis]))
            self.records["control_vertices"].append({"component_id": cid, "index": index,
                                                     "xyz_m": local_xyz[index].round(7).tolist()})
        return obj

    def probe(self, obj, xy, z, role):
        self.records["ray_probes"].append({"component_id": obj["component_id"], "xy_m": xy,
                                          "expected_z_m": z, "role": role})

    def support(self, obj, xy, lower, supporting_z=None, role="R09_ground"):
        x, y = xy
        record = {"component_id": obj["component_id"], "xy_m": list(xy), "base_z_m": lower, "role": role}
        if supporting_z is not None:
            record["expected_support_z_m"] = supporting_z
        else:
            z, mat, index = self.terrain.hit(x, y)
            record.update(expected_support_z_m=z, r09_source_triangle=index, r09_material_code=mat)
        self.records["support_contacts"].append(record)

    def grass_support(self, obj, roots):
        for index, (x, y, z), terrain_z, triangle in roots:
            self.records["support_contacts"].append({"component_id": obj["component_id"], "xy_m": [x, y],
                                                     "base_z_m": z, "expected_support_z_m": terrain_z,
                                                     "r09_source_triangle": triangle, "vertex_index": index,
                                                     "role": "grass_roots"})

    def path(self, key, nodes, width, detail):
        self.path_masks.append(NearLine(nodes, .5 * width))
        self.records["footpaths"].append({"id": key, "centerline_xy_m": nodes, "clear_width_m": width, "basis": detail})

    def clear_plant(self, x, y):
        if self.water_mask.contains(x, y) or point_in(x, y, self.pavilion_mask):
            return False
        if any(line.contains(x, y) for line in self.path_masks):
            return False
        dx, dy = x - ALUMNI_ORIGIN[0], y - ALUMNI_ORIGIN[1]
        c, s = math.cos(ALUMNI_ANGLE), math.sin(ALUMNI_ANGLE)
        u, v = dx * c + dy * s, -dx * s + dy * c
        if -3.41 <= u <= .16 and -.15 <= v <= 12.49:
            return False
        for (x0, y0, x1, y1), poly in self.building_masks:
            if x0 <= x <= x1 and y0 <= y <= y1 and point_in(x, y, poly):
                return False
        return True


def ribbon(mesh, points_low, points_high, mat):
    outline = [(x, y) for x, y, z in points_high]
    mesh.prism(outline, [z for x, y, z in points_low], [z for x, y, z in points_high], mat)


def stone_shore(build, key, start, end, height, source):
    line, ground, water = build.shoreline, build.terrain, build.water_z
    rng = Random(1092 + int(start * 19))
    chosen = line.stations(start, end, .36)

    def cap_z(s):
        z = sum(ground.z(*line.offset(s + ds, 1.53)) for ds in (-.49, 0, .49)) / 3
        # A masonry walk tread remains above the project's fixed display level.
        return max(water + .31, min(water + 1.39, z + .117))

    # The near-water footing seats into the R09 cut. The back edge meets the bank or retains it.
    front, back = -.063, .403
    lows = []
    highs = []
    for station, side in [(s, front) for s in chosen] + [(s, back) for s in reversed(chosen)]:
        xy = line.offset(station, side)
        lows.append((*xy, min(water - .071, ground.z(*xy) - .028)))
        highs.append((*xy, cap_z(station) - .051))
    lowwall = Mesh()
    ribbon(lowwall, lows, highs, "mortar")
    wall = build.emit(f"shore.{key}.foundation", f"{source} · 落地岸墙与水下石脚", "水岸", lowwall, "photo_estimated",
                      ["G-LAKE-FRONT", "G-DRONE-2024", "G-R04", "G-R09"])
    for s in (chosen[len(chosen)//4], chosen[len(chosen)//2], chosen[-len(chosen)//4]):
        p = line.offset(s, .179)
        base_z = min(water - .071, ground.z(*p) - .028)
        build.support(wall, p, base_z, role="R09_retaining_embed")

    stone = Mesh()
    for row in range(5):
        station = start + (.13 if row % 2 else 0)
        while station < end - .12:
            size = min(end - station, rng.uniform(.34, .72))
            if size <= .09:
                break
            s = station + size / 2
            xy = line.offset(s, -.085 + rng.uniform(-.010, .024))
            direction, _ = line.axes(s)
            z0 = min(water - .078, ground.z(*xy) - .039)
            top = cap_z(s) - .057
            step = (top - z0) / 5
            z = z0 + step * (row + .5)
            material = "stone_wet" if row < 2 or z < water + .145 else rng.choice(("stone_a", "stone_b", "stone_c", "stone_d"))
            stone.chamfered_box((*xy, z), (size - .012, .084, step - .009), direction, material, .005)
            station += size
    build.emit(f"shore.{key}.ashlar", f"{source} · 石脚五皮实砌与潮湿缝", "水岸", stone, "photo_estimated",
               ["G-LAKE-FRONT", "G-DRONE-2024"])

    cap = Mesh()
    caps = line.stations(start, end, .82)
    for a, b in zip(caps, caps[1:]):
        mid = (a + b) / 2
        p, q = line.offset(a + .005, -.105), line.offset(b - .005, -.105)
        r, s = line.offset(b - .005, .445), line.offset(a + .005, .445)
        lo = [cap_z(a) - .077, cap_z(b) - .077, cap_z(b) - .077, cap_z(a) - .077]
        hi = [value + .077 + .004 * math.sin(mid * 3.) for value in lo]
        cap.prism([p, q, r, s], lo, hi, rng.choice(("cap", "cap", "stone_a", "stone_b")))
    build.emit(f"shore.{key}.caps", f"{source} · 湿岸窄压顶石", "水岸", cap, "photo_estimated", ["G-LAKE-FRONT", "G-R04"])

    rails, posts = Mesh(), Mesh()
    supports = line.stations(start + .17, end - .17, 2.10 if key == "north" else 1.85)
    for s in supports:
        xy = line.offset(s, .169)
        tang, _ = line.axes(s)
        z = cap_z(s)
        posts.chamfered_box((*xy, z + .029), (.348, .305, .075), tang, "cap", .010)
        posts.chamfered_box((*xy, z + height / 2), (.216, .224, height - .026), tang, "stone_a", .010)
        posts.chamfered_box((*xy, z + height - .032), (.268, .265, .098), tang, "cap", .015)
        posts.chamfered_box((*xy, z + height + .017), (.224, .219, .032), tang, "cap", .006)
    for a, b in zip(supports, supports[1:]):
        first, last = a + .080, b - .080
        stations = line.stations(first, last, .26)
        for zoff, depth, width, mat in ((.128, .126, .165, "stone_a"), (height - .135, .115, .191, "cap")):
            points = [line.offset(s, .169 - width / 2) for s in stations] + [line.offset(s, .169 + width / 2) for s in reversed(stations)]
            zs = [cap_z(s) + zoff for s in [*stations, *reversed(stations)]]
            rails.prism(points, [z - depth / 2 for z in zs], [z + depth / 2 for z in zs], mat)
        for i in (1, 2, 3):
            s = a + (b - a) * i / 4
            z, xy = cap_z(s), line.offset(s, .169)
            tang, _ = line.axes(s)
            baluster_h = height - .253
            rails.chamfered_box((*xy, z + .158 + baluster_h / 2), (.091, .115, baluster_h),
                                tang, "stone_c" if i == 2 else "stone_a", .009)
    obj = build.emit(f"shore.{key}.posts", f"{source} · 石柱、帽石和定位石脚", "水岸", posts,
                     "photo_estimated", ["G-LAKE-FRONT", "G-DRONE-2024"], elements=len(supports))
    build.probe(obj, line.offset(supports[len(supports)//2], .169), cap_z(supports[len(supports)//2]) + height + .033,
                "stone_rail_cap")
    build.emit(f"shore.{key}.rails", f"{source} · 可穿视的石栏横槛与栏板", "水岸", rails,
               "photo_estimated", ["G-LAKE-FRONT", "G-DRONE-2024"], elements=len(supports) - 1)

    # Leave the natural bank and the main ground surface visible behind the wall. A short
    # raised toe walkway is needed at the north elbow, where the R09 bank lies below the lake.
    if key == "north":
        dry = line.stations(start, min(133., end), .43)
        upper_side = .432
        lower_side = 1.96
        approach_stations = line.stations(start - 2.06, start, .46)
        path_centers = [line.offset(s, 1.20) for s in [*approach_stations[:-1], *dry]]
        build.path("north_lake_path", path_centers, 1.46, "围栏后狭长步道以图像位置和 R04 岸坡推定，西端以短阶接入低地。")
        near = [(*line.offset(s, upper_side), cap_z(s) + .011) for s in dry]
        far = []
        for s in dry:
            xy = line.offset(s, lower_side)
            grade = ground.z(*xy)
            z = max(grade + .014, cap_z(s) - .046)
            far.append((*xy, z))
        # A long concave draped outline is triangulated in ruled strips to follow real grade.
        count = len(near)
        xyz = [*near, *far]
        faces = [face for j in range(count - 1)
                 for face in ((j, j + 1, j + count + 1), (j, j + count + 1, j + count))]
        walk = Mesh()
        bottom = [(x, y, min(z - .128, ground.z(x, y) - .022)) for x, y, z in xyz]
        walk.solid_plate(xyz, faces, .128, "pebble", bottom=bottom)
        build.emit("shore.north.retaining_tread", "北岸 · 带底床的最窄亲水步带", "水岸", walk,
                   "inferred", ["G-LAKE-FRONT", "G-R09"], description="补齐原地表低于栏后走道的窄带。")

        stairs = Mesh()
        start_point = line.offset(approach_stations[0], 1.20)
        floor = ground.z(*start_point)
        far_step = (near[0][2] + far[0][2]) / 2
        rise = (far_step - floor) / len(approach_stations)
        for i, (a, b) in enumerate(zip(approach_stations, approach_stations[1:])):
            q = [line.offset(a, upper_side), line.offset(b, upper_side), line.offset(b, lower_side), line.offset(a, lower_side)]
            top = floor + (i + 1) * rise
            bottom = [min(ground.z(*xy) - .022, top - .131) for xy in q]
            stairs.prism(q, bottom, top, "stone_b" if i % 2 else "pebble")
        entry = build.emit("shore.north.west_access_treads", "北岸西端 · 顺接低地的五道短阶", "水岸", stairs,
                          "inferred", ["G-R09", "G-LAKE-FRONT"], elements=len(approach_stations) - 1,
                          description="按保存地表解决既有低地到后方岸道的落差。短阶位置和做法为工程显示推定。")
        xy = line.offset((approach_stations[1] + approach_stations[2]) / 2, 1.20)
        build.support(entry, xy, min(ground.z(*xy) - .022, floor + 2 * rise - .131), role="R09_stair_bedding")


def curb_run(build, key, display, points, width, upstand, source_ids, state, stone=("stone_a", "stone_b", "stone_d")):
    line = Line(points)
    rng = Random(1290 + sum(ord(c) for c in key))
    mesh = Mesh()
    stations = line.stations(0, line.length, .60)
    ground = build.terrain
    for j, (a, b) in enumerate(zip(stations, stations[1:])):
        q = [line.offset(a + .005, -.5 * width), line.offset(b - .005, -.5 * width),
             line.offset(b - .005, .5 * width), line.offset(a + .005, .5 * width)]
        terrain = [ground.z(x, y) for x, y in q]
        setback = .30 + .70 * min(1, min(j + 1, len(stations) - j - 1) / 3)
        hi = [z + upstand * setback + rng.uniform(.003, .008) for z in terrain]
        lo = [z - .018 for z in terrain]
        mesh.prism(q, lo, hi, rng.choice(stone))
    step = build.emit(key, display, "校道收口", mesh, state, source_ids, elements=len(stations) - 1)
    s = .5 * (stations[len(stations) // 2] + stations[len(stations) // 2 - 1])
    xy = line.at(s)
    build.support(step, xy, ground.z(*xy) - .018, role="R09_kerb_bedding")


def site_paths(build):
    build.path("pavilion_approach", ROAD_APPROACH, 1.82, "南侧现状地表顺坡接亭台，具体步行划分推定。")
    build.path("alumni_existing_west", ALUMNI_APPROACH, 1.65, "保留西阶来向和现有 1.63 米引道。")
    build.path("shansi_entry", SHANSI_ENTRY, 2.1, "已验收善思堂主阶中轴来向。")
    build.path("songtao_south", SONGTAO_SOUTH, 2.0, "绕松涛园南弧前缘行走，灯杆位于远侧。")
    build.path("access_road", [(285.43, 306.59), (360.73, 353.20), (366.37, 362.09), (368.93, 386.67)],
               4.25, "冻结路中线和 R09 车行三角面的控制关系。")

    curb_run(build, "road.songyuan.east_join", "松园路岔口 · 通向松涛园西侧的路缘压石",
             [(292.97, 313.60), (300.76, 318.43), (313.25, 326.17), (325.52, 333.76)],
             .205, .083, ["G-R09", "G-DRONE-2024", "G-SONGTAO-2020"], "inferred")

    # The pavilion access is expressed with three graded shoulder fragments. The main path remains
    # the saved ground so the parent scene can provide continuous surfacing at the final join.
    p = Line(ROAD_APPROACH)
    for i, (start, end, offset) in enumerate(((1.2, 5.9, -.94), (6.05, 11.02, -.94), (11.1, 17.14, .93)), 1):
        points = [p.offset(s, offset) for s in p.stations(start, min(p.length, end), .63)]
        curb_run(build, f"road.pavilion.return.{i}", f"亭台来向 · 第 {i} 段窄灰边石",
                 points, .157, .039, ["G-LAKE-FRONT", "G-R09"], "inferred")

    # Low repairs to the existing Songyuan walk between the building forecourt and the fork.
    for side, a, b in (("west", (236.4, 315.38), (249.24, 313.41)), ("east", (259.63, 311.73), (280.82, 308.18))):
        xy = [a, b]
        curb_run(build, f"road.songyuan.{side}", "松园路 · 边石与缓接端", xy,
                 .163, .043, ["G-R09", "G-DRONE-2024"], "inferred")

    old = Line(ALUMNI_APPROACH)
    for i, offset in enumerate((-.904, .899), 1):
        samples = old.stations(.41, old.length - .37, .59)
        points = [old.offset(s, offset) for s in samples]
        curb_run(build, f"alumni.west.flush.{i}", f"同舟轩 · 西入户齐平收边 {i}", points,
                 .121, .018, ["G-ALUMNI-P74", "G-ALUMNI-SAVE"], "photo_estimated", ("stone_a", "stone_b"))


def lamp_post(build, index, xy, toward):
    x, y = xy
    z = build.terrain.z(x, y)
    ax, ay = toward
    shaft = Mesh()
    shaft.lathe(xy, [(z - .019, .091), (z + .018, .091), (z + .032, .071), (z + .22, .058),
                     (z + .35, .046), (z + 3.91, .033), (z + 4.138, .033)], "metal", 14)
    points = [(x, y, z + 4.04), (x, y, z + 4.19), (x + .075 * ax, y + .075 * ay, z + 4.32),
              (x + .208 * ax, y + .208 * ay, z + 4.42), (x + .414 * ax, y + .414 * ay, z + 4.47),
              (x + .577 * ax, y + .577 * ay, z + 4.468)]
    shaft.tube(points, [.033, .033, .031, .029, .025, .023], "metal", 12)
    p = (x + .734 * ax, y + .734 * ay, z + 4.449)
    shaft.chamfered_box(p, (.378, .145, .082), toward, "metal", .018)
    shaft.chamfered_box((p[0], p[1], p[2] - .040), (.301, .113, .026), toward, "lens", .011)
    obj = build.emit(f"songtao.south.lamp.{index}", f"松涛园南侧 · 单头银灰校道灯 {index}", "设施", shaft,
                     "inferred", ["G-SONGTAO-2020", "G-R09"], description="单头灯外形有实照。杆位与姿态依据通道退让推定。")
    build.support(obj, xy, z - .019)


def grate(build, index, xy, tangent):
    x, y = xy
    z = build.terrain.z(x, y)
    tx, ty = tangent
    frame_mesh = Mesh()
    frame_mesh.chamfered_box((x, y, z - .012), (.413, .324, .048), tangent, "stone_dark", .007)
    for sign in (-1, 1):
        p = (x - sign * ty * .153, y + sign * tx * .153, z + .006)
        frame_mesh.chamfered_box(p, (.410, .029, .022), tangent, "iron", .003)
        p = (x + sign * tx * .191, y + sign * ty * .191, z + .006)
        frame_mesh.chamfered_box(p, (.027, .310, .022), tangent, "iron", .003)
    for i in range(9):
        offset = .037 * (i - 4)
        frame_mesh.chamfered_box((x + offset * tx, y + offset * ty, z + .008),
                                 (.021, .287, .018), tangent, "iron", .002)
    obj = build.emit(f"songtao.north.drain.{index}", f"松涛园北广场 · 平接条孔检修盖 {index}", "设施", frame_mesh,
                     "inferred", ["G-SONGTAO-2020", "G-SONGTAO-2026", "G-R09"])
    build.probe(obj, xy, z + .017, "flush_drain")
    build.support(obj, xy, z - .036, role="R09_flush_embed")


def green_leaf(mesh, rng, xy, z, count, scale, broad, ground=None):
    root = None
    for j in range(count):
        angle = rng.uniform(0, math.tau)
        radius = rng.uniform(.001, .048 if broad else .028)
        x, y = xy[0] + radius * math.cos(angle), xy[1] + radius * math.sin(angle)
        actual, source_triangle = z, None
        if ground is not None:
            actual, _, source_triangle = ground.hit(x, y)
        p = (x, y, actual - .005)
        if broad:
            key = rng.choices(("blade_0", "blade_1", "blade_2"), (.44, .49, .07))[0]
            height = scale * rng.uniform(.74, 1.19)
            length = height * rng.uniform(.32, .94)
            width = rng.uniform(.012, .025) * min(1.35, scale / .24)
            thickness = width * .22
        else:
            key = rng.choices(("short_0", "short_1", "short_2", "short_3"), (.41, .41, .14, .04))[0]
            height = scale * rng.uniform(.42, 1.35)
            length = height * rng.uniform(.15, .61)
            width = rng.uniform(.0039, .0088)
            thickness = width * .18
        base = len(mesh.vertices)
        mesh.blade(p, angle, height, length, width, thickness, rng.uniform(-.23, .23) * height, key)
        if root is None:
            root = (base + 1, mesh.vertices[base + 1], actual, source_triangle)
    return root


def pebble_pot(build):
    rng = Random(1441)
    center = (286.42, 337.79)
    z = PAD
    t = (.85, .5267826876)
    tx, ty = t
    mesh = Mesh()
    mesh.chamfered_box((*center, z + .034), (.79, .67, .075), t, "stone_b", .010)
    for sign in (-1, 1):
        p = (center[0] + sign * tx * .402, center[1] + sign * ty * .402)
        mesh.chamfered_box((*p, z + .139), (.101, .717, .273), t, "stone_c", .010)
        p = (center[0] - sign * ty * .354, center[1] + sign * tx * .354)
        mesh.chamfered_box((*p, z + .142), (.888, .101, .280), t, "stone_b", .010)
    mesh.chamfered_box((*center, z + .109), (.710, .585, .120), t, "soil", .008)
    build.emit("pavilion.south.low_pot", "亭台入口侧 · 低石草本池", "亭台", mesh,
               "photo_estimated", ["G-LAKE-FRONT"], description="入亭路线侧面的浅灰方槽。植物按照片可辨的外形推定。")
    mesh = Mesh()
    for i, offset in enumerate((-.21, .03, .23)):
        p = (center[0] + offset * tx, center[1] + offset * ty)
        green_leaf(mesh, rng, p, z + .169, 16, .28 - .035 * i, broad=True)
    build.emit("pavilion.south.low_pot_herbs", "亭台入口侧 · 土床矮叶草本", "草本与湿缝", mesh,
               "inferred", ["G-LAKE-FRONT"], elements=3)


def lawn_zone(build, key, label, box, attempt, seed, class_ids, scale, shape_id):
    rng = Random(seed)
    x0, y0, x1, y1 = box
    ground = build.terrain
    mesh = Mesh()
    roots = []
    leaves = 0
    for i in range(attempt):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        patch = .56 + .25 * math.sin(x * .83 + y * .61) * math.sin(y * 1.17 - x * .44) + .08 * math.cos(x * 2.8 - y * 2.1)
        if rng.random() > patch or not build.clear_plant(x, y):
            continue
        z, group, _ = ground.hit(x, y)
        if group not in class_ids or (group == 142 and z < build.water_z + .10):
            continue
        count = rng.randint(3, 8)
        little = (scale * rng.uniform(.64, 1.35))
        root = green_leaf(mesh, rng, (x, y), z, count, little, broad=False, ground=ground)
        if len(roots) < 30 and (i % 11 == 0 or not roots):
            roots.append(root)
        leaves += count
    obj = build.emit(key, label, "草本与湿缝", mesh, "inferred", [shape_id, "G-R09"], elements=leaves,
                     description="每株草叶带体积，根部逐点射线读取 R09 支承，叶长及密度按地区场景推定。")
    build.grass_support(obj, roots)


def wet_clusters(build):
    rng = Random(3382)
    line = build.shoreline
    mesh = Mesh()
    spots = []
    for low, high, width, qty in ((148, 166, .74, 26), (194.5, 208.5, .38, 15), (222.5, 228.5, .85, 9)):
        for i in range(qty):
            s = rng.uniform(low, high)
            xy = line.offset(s, width * rng.uniform(.76, 1.42))
            z, group, _ = build.terrain.hit(*xy)
            if not build.clear_plant(*xy) or group not in (0, 142, 143) or z < build.water_z + .049:
                continue
            root = green_leaf(mesh, rng, xy, z, rng.randint(8, 15), rng.uniform(.22, .49), broad=True, ground=build.terrain)
            spots.append(root)
    # Three separately spaced damp pockets outside the pavilion's west curb.
    for center in [(282.67, 337.40), (284.32, 334.22), (299.14, 337.19)]:
        for i in range(6):
            xy = (center[0] + rng.uniform(-.40, .40), center[1] + rng.uniform(-.32, .32))
            z, group, _ = build.terrain.hit(*xy)
            if not build.clear_plant(*xy) or group not in (0, 142, 143) or z < build.water_z + .10:
                continue
            root = green_leaf(mesh, rng, xy, z, rng.randint(8, 14), rng.uniform(.19, .36), broad=True, ground=build.terrain)
            spots.append(root)
    obj = build.emit("shore.herbs.wet_joints", "湖岸 · 孔隙湿生叶丛和低伏宽叶", "草本与湿缝", mesh,
                     "inferred", ["G-LAKE-FRONT", "G-LAKE-WORKS", "G-R09"], elements=len(spots))
    build.grass_support(obj, spots)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "R10 Garden"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    build = Build()
    build_pavilion(build)
    stone_shore(build, "north", 71.10, 150.40, .77, "北及东北岸")
    stone_shore(build, "south", 208.42, 229.90, .64, "南岸")
    site_paths(build)
    lamp_post(build, 1, (392.68, 296.16), (.077, -.9970300898))
    lamp_post(build, 2, (426.31, 296.73), (.233, -.9724767350))
    grate(build, 1, (383.62, 379.14), (.9991, -.0424168599))
    grate(build, 2, (431.18, 376.66), (.9745, -.2243886138))
    pebble_pot(build)
    wet_clusters(build)
    lawn_zone(build, "plants.pavilion_dry", "亭台脚 · 丛生修剪草与阴坡混叶",
              (279.7, 329.7, 301.48, 347.45), 5100, 274881, {0, 142, 143}, .103, "G-LAKE-FRONT")
    lawn_zone(build, "plants.east_shore", "松园湖东岸 · 林下有空隙的细草",
              (301.5, 338.4, 315.2, 371.8), 3700, 19149, {0, 142, 143}, .083, "G-DRONE-2024")
    lawn_zone(build, "plants.north_shore", "北岸栏后 · 细草和露土斑块",
              (254.1, 382.22, 293.25, 397.8), 2800, 201284, {0, 31, 142}, .080, "G-DRONE-2024")
    lawn_zone(build, "plants.south_bank_foot", "南岸台脚至松园路 · 阴生低草",
              (259.6, 320.2, 283.7, 334.20), 2900, 998841, {0, 31, 142}, .091, "G-LAKE-FRONT")
    lawn_zone(build, "plants.alumni", "同舟轩 · 西东两侧连续修剪草边",
              (324.1, 362.46, 356.1, 384.80), 6200, 161720, {120}, .069, "G-ALUMNI-P74")
    lawn_zone(build, "plants.songtao_west", "松涛园西侧分岔 · 草埂和透水边",
              (302.05, 318.85, 331.2, 340.4), 3400, 173196, {0, 142}, .083, "G-SONGTAO-2020")

    build.records["pavilion_center_xy_m"] = PAVILION_XY
    build.records["planter_arc"] = build.planter_arc
    build.records["scope"] = "Only R10_Garden is ready for local append; materials are procedural and self-contained."
    write_json(HERE / "构件与坐标.json", build.records)
    preferences = bpy.context.preferences.filepaths
    preferences.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "garden.blend"), compress=True, relative_remap=False)
    print(f"{len(build.records['components'])} meshes, {sum(x['vertices'] for x in build.records['components']):,} editable vertices")


if __name__ == "__main__":
    main()
