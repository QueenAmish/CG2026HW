"""Fit deterministic 3D turf and patchy shore grasses to the saved R10 ground."""

import argparse
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOTHER = ROOT / "取证暂存/复拟/复拟整合.blend"
GROUND_ID = "R10/SITE/GROUND"
WATER_ID = "R10/LAKE/VOLUME"
GROUND_SIGN = "R10-GROUNDCOVER-02"
SOIL_CODES = {0, 10, 13, 19, 31, 42, 46, 52, 71, 99, 120, 130, 142, 143}
WET_LIMIT = 8.666
STATS = HERE / "草被落位与来源.json"
POINTS = HERE / "草被落点.npz"
SOURCE_REFS = {
    "lake": {"source_id": "GC-L01", "state": "photo_estimated", "url": "https://bus.sysu.edu.cn/sites/default/files/2020-09/SYSBS%281%29.jpg",
             "working_reference": "园林/取证暂存/lake_a.jpg", "evidence": "亭台、石栏和水线可辨；低草和覆土在林缘及石缝呈局部簇状。"},
    "drone": {"source_id": "GC-F24", "state": "photo_estimated", "url": "https://www.bilibili.com/video/BV12mydYWE2o/?t=134",
              "working_reference": "园林/取证暂存/drone_134.jpg", "evidence": "02:14 周围草坪、树荫、岸栏与硬质园路可联合定向。"},
    "alumni": {"source_id": "GC-A74", "state": "photo_estimated", "url": "https://www.haizhu.gov.cn/gzhzgh/attachment/7/7431/7431216/9000395.pdf#page=74",
               "working_reference": "园林/取证暂存/heritage-west.png", "evidence": "西引道两侧短草随木平台外坡，前缘受树荫。"},
    "road": {"source_id": "GC-S20", "state": "photo_estimated", "url": "https://news.sina.cn/gn/2020-09-29/detail-iivhuipp7204960.d.html?wm=3049_0015",
             "working_reference": "园林/取证暂存/wechat-03.png", "evidence": "南弧外的路面和草坡边界、林下近路草带。"},
}


sys.path.insert(0, str(HERE))
from grass_mesh import FORMS, blade_sheet, points_object, prototypes_and_nodes


ZONES = {
    "north": {"name": "东北岸石栏后坡与林下前景", "bounds": (263.7, 361.8, 316.4, 399.4), "step": .047, "quota": 36500,
              "seed": 620827, "sources": ["GC-L01", "GC-F24"], "cameras": ["09", "16", "01"]},
    "wet_joint": {"name": "亭台水石间的伏地湿草斑", "bounds": (280., 328.4, 306.65, 349.45), "step": .037, "quota": 4400,
                  "seed": 741103, "sources": ["GC-L01", "GC-F24"], "cameras": ["01", "02"]},
    "pavilion": {"name": "亭台外侧干湿接合与南来向", "bounds": (275.6, 326.5, 308.9, 350.4), "step": .042, "quota": 19600,
                 "seed": 882619, "sources": ["GC-L01", "GC-F24"], "cameras": ["01", "02", "16"]},
    "alumni": {"name": "同舟轩西引道两侧院草", "bounds": (320.95, 354.5, 346.1, 383.1), "step": .043, "quota": 25200,
               "seed": 143719, "sources": ["GC-A74", "GC-F24"], "cameras": ["06", "18"]},
    "road": {"name": "松园路步道两侧近地草坡", "bounds": (247.4, 297.8, 300.5, 322.5), "step": .047, "quota": 28100,
             "seed": 263172, "sources": ["GC-S20", "GC-F24"], "cameras": ["17", "16"]},
    "south": {"name": "松园湖南岸林缘干湿回收", "bounds": (250.8, 319.9, 280.3, 341.5), "step": .058, "quota": 5900,
              "seed": 173642, "sources": ["GC-L01", "GC-F24"], "cameras": ["01", "16"]},
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def xyz_world(obj):
    data = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", data)
    matrix = np.asarray(obj.matrix_world)
    return data.reshape((-1, 3)).astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    array = np.empty(len(obj.data.loop_triangles) * 3, dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices", array)
    return array.reshape(-1, 3)


def tree_from_points(xyz, faces):
    return BVHTree.FromPolygons(xyz.tolist(), faces.tolist(), all_triangles=True)


def smooth01(t):
    t = np.clip(t, 0., 1.)
    return t * t * (3. - 2. * t)


def line_distance(points, path):
    squared = np.full(len(points), np.inf)
    for a, b in zip(path, path[1:]):
        d = np.asarray(b, dtype=float) - a
        delta = points - a
        scale = np.clip(np.sum(delta * d, axis=1) / (d @ d), 0., 1.)
        length = np.square(delta[:, 0] - scale * d[0]) + np.square(delta[:, 1] - scale * d[1])
        np.minimum(squared, length, out=squared)
    return np.sqrt(squared)


class SegmentIndex:
    def __init__(self, stride=2.):
        self.stride = stride
        self.bins = defaultdict(list)

    def add(self, a, b, radius):
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = dx * dx + dy * dy
        if d < 1.e-10:
            return
        record = a[0], a[1], dx, dy, d, radius
        u = self.stride
        index_margin = radius + .32
        for ix in range(math.floor((min(a[0], b[0]) - index_margin) / u), math.floor((max(a[0], b[0]) + index_margin) / u) + 1):
            for iy in range(math.floor((min(a[1], b[1]) - index_margin) / u), math.floor((max(a[1], b[1]) + index_margin) / u) + 1):
                self.bins[ix, iy].append(record)

    def contains(self, x, y, extra=0.):
        u = self.stride
        for px, py, dx, dy, length, radius in self.bins.get((math.floor(x / u), math.floor(y / u)), ()):
            tx, ty = x - px, y - py
            t = min(1., max(0., (tx * dx + ty * dy) / length))
            if (tx - t * dx)**2 + (ty - t * dy)**2 < (radius + extra)**2:
                return True
        return False


class Context:
    def __init__(self, scene):
        self.scene = scene
        obj = next(o for o in scene.objects if o.get("component_id") == GROUND_ID)
        xyz, faces = xyz_world(obj), triangles(obj)
        self.face_codes = np.asarray([src.value for src in obj.data.attributes["source_surface_code"].data], dtype=np.int32)
        if len(faces) != len(self.face_codes):
            raise ValueError("The saved R10 effect requires triangular supporting ground")
        self.ground = tree_from_points(xyz, faces)
        crc = sha256()
        for array in (xyz.astype(np.float32), faces, self.face_codes):
            crc.update(np.ascontiguousarray(array).tobytes())
        self.ground_fingerprint = crc.hexdigest()
        water = next(o for o in scene.objects if o.get("component_id") == WATER_ID)
        wet_xyz, wet_faces = xyz_world(water), triangles(water)
        split = len(wet_xyz) // 2
        self.water = tree_from_points(wet_xyz[:split], wet_faces[(wet_faces < split).all(axis=1)])
        self.protected_paths = SegmentIndex()
        for route in read(ROOT / "园林/构件与坐标.json")["footpaths"]:
            coords = route["centerline_xy_m"]
            for a, b in zip(coords, coords[1:]):
                self.protected_paths.add(a, b, route["clear_width_m"] / 2 + .044)
        self.hard, self.hard_names = self.hard_surfaces(scene)
        self.trunks = self.trunk_mask(scene)

    def hard_surfaces(self, scene):
        relevant = {"l1-slab", "slab-L1", "west-deck-boards", "west-walk", "west-step-lower", "west-step-upper", "south-porch-slab",
                    "north-door-step", "south-entry-step", "entry.arc_stair.tread.01", "north-fan-steps", "south-steps", "south-entrance-platform"}
        points, faces, count, seen = [], [], 0, []
        for obj in scene.objects:
            if obj.type != "MESH" or obj.hide_render:
                continue
            key = obj.get("component_id", "")
            is_road = obj.name.startswith("松园路 · 石板")
            is_fixed = key.startswith(("R10.GARDEN.pavilion.terrace", "R10.GARDEN.pavilion.plinth", "R10.GARDEN.pavilion.planter",
                                       "R10.GARDEN.alumni.west.flush", "R10.GARDEN.road."))
            is_shore = key.startswith("R10.GARDEN.shore.") and not key.startswith("R10.GARDEN.shore.herbs.")
            if not (key in relevant or is_road or is_fixed or is_shore):
                continue
            xyz = xyz_world(obj)
            tris = triangles(obj)
            if not len(xyz) or not len(tris):
                continue
            points.append(xyz)
            faces.append(tris + count)
            count += len(xyz)
            seen.append(obj.name)
        return tree_from_points(np.vstack(points), np.vstack(faces)), seen

    def trunk_mask(self, scene):
        trunk_grid = defaultdict(list)
        for o in scene.objects:
            if o.type != "EMPTY" or not o.get("part_id", "").startswith(("R10-TREES", "R10-UNDERSTORY")):
                continue
            x, y, _ = o.matrix_world.translation
            r = max(.15, .52 * float(o.get("dbh_m", .22)) + .12)
            for i in range(math.floor(x-r-.13), math.floor(x+r+.13) + 1):
                for j in range(math.floor(y-r-.13), math.floor(y+r+.13) + 1):
                    trunk_grid[i, j].append((x, y, r))
        return trunk_grid

    def intersects_trunk(self, x, y, reach):
        for tx, ty, radius in self.trunks.get((math.floor(x), math.floor(y)), ()):
            if (tx-x)**2 + (ty-y)**2 < (radius + .55 * reach)**2:
                return True
        return False

    def surface(self, x, y):
        point, normal, face, _ = self.ground.ray_cast((x, y, 66.), (0, 0, -1), 90.)
        if point is None:
            return None
        return float(point.z), float(normal.z), int(face), int(self.face_codes[face])

    def water_at(self, x, y):
        position, _, _, _ = self.water.ray_cast((x, y, 30.), (0, 0, -1), 40.)
        return position is not None

    def hard_cover(self, x, y, ground_z):
        p, _, _, _ = self.hard.ray_cast((x, y, 50.), (0, 0, -1), 60.)
        return p is not None and p.z >= ground_z - .008

    def can_root(self, x, y, support, stay_clear, near_water):
        if self.protected_paths.contains(x, y, stay_clear) or self.intersects_trunk(x, y, stay_clear):
            return False
        if self.hard_cover(x, y, support[0]):
            return False
        if near_water and self.water_at(x, y):
            return False
        # A full horizontal reach is removed where a blade could project across a hard edge.
        r = stay_clear * .96
        samples = ((x+r, y), (x-r, y), (x, y+r), (x, y-r), (x+r*.71, y+r*.71), (x-r*.71, y-r*.71))
        for px, py in samples:
            row = self.surface(px, py)
            if row is None or row[3] not in SOIL_CODES or self.hard_cover(px, py, row[0]):
                return False
            if near_water and (row[0] < WET_LIMIT or self.water_at(px, py)):
                return False
        return True


def fades(points, bounds):
    x, y = points.T
    x0, y0, x1, y1 = bounds
    edge = np.minimum.reduce([x - x0, y - y0, x1 - x, y1 - y])
    return .12 + .88 * smooth01(edge / 2.)


def fields(points, zone, bounds):
    x, y = points.T
    patch = .69 + .19 * np.sin(x * .72 + y * .54) * np.sin(y * 1.31 - x *.26)
    patch += .11 * np.cos(x * 3.14 - y * 2.19) * np.sin(x *.87 + y * 1.63)
    edge = fades(points, bounds)
    if zone == "north":
        dist = line_distance(points, ((265., 391.5), (271.4, 390.1), (283., 382.1), (295., 371.9), (302.8, 362.7)))
        camera = np.exp(-((x - 294.)/24.)**2 - ((y-379.)/22.)**2)
        close = np.exp(-((dist - 2.6)/2.75)**2)
        weight = edge * patch * (.14 + close * .84) * (.48 + .52 * camera)
    elif zone in {"pavilion", "wet_joint"}:
        dist = line_distance(points, ((280.9, 330.2), (281.2, 335.3), (281.6, 342.1), (286., 347.5),
                                      (292., 347.6), (299.4, 345.), (299.9, 339.4), (305., 339.6), (306., 344.1)))
        approach = line_distance(points, ((290.25, 332.7), (294.8, 330.8), (303., 324.4)))
        shore = np.exp(-((dist - .97)/2.4)**2)
        weight = edge * patch * (.19 + .78 * np.maximum(shore, np.exp(-((approach - 2.1)/2.6)**2)))
        if zone == "wet_joint":
            interrupted = (.48 + .45 * np.sin(x*.83 + y*1.02) * np.sin(y*2.13 - x*.64))**2
            weight = edge * (.10 + .91 * interrupted) * (.16 + np.exp(-((dist-.48)/1.20)**2))
    elif zone == "alumni":
        dx, dy = x - 339.1682332, y - 363.2255943
        angle = math.radians(20.45)
        u, v = dx*np.cos(angle) + dy*np.sin(angle), -dx*np.sin(angle) + dy*np.cos(angle)
        near = np.exp(-((u+6.)/8.4)**2 - ((v-8.2)/7.15)**2)
        verge = np.exp(-((abs(v-8.19) - 2.36)/3.5)**2)
        weight = edge * patch * near * (.25 + .72*verge)
    elif zone == "road":
        dist = line_distance(points, ((239.2, 314.1), (256.3, 311.49), (285.4, 306.59), (300.0, 304.28)))
        long = np.exp(-((x - 268.5)/24.)**2)
        weight = edge * patch * long * (.19 + .78*np.exp(-((dist-2.32)/3.35)**2))
    else:
        dist = line_distance(points, ((250., 337.8), (264., 333.2), (272.8, 328.7), (279.9, 329.3)))
        weight = edge * patch * (.17 + .75*np.exp(-((dist - 2.15)/3.6)**2))
    return np.minimum(weight, 1.)


class BlueNoise:
    def __init__(self, separation=.030):
        self.separation = separation
        self.bins = defaultdict(list)

    def place(self, x, y):
        d = self.separation
        ix, iy = math.floor(x / d), math.floor(y / d)
        for i in range(ix - 1, ix + 2):
            for j in range(iy - 1, iy + 2):
                if any((x-a)**2 + (y-b)**2 < d*d for a,b in self.bins.get((i,j), ())):
                    return False
        self.bins[ix, iy].append((x, y))
        return True


def point_kind(zone, code, rng):
    if zone == "wet_joint":
        return "crevice"
    if zone in {"north", "pavilion", "south"} and code in {142, 143}:
        return "shore" if rng.random() < (.18 if zone == "pavilion" else .075) else "shade"
    if zone == "road":
        return "road" if rng.random() < .87 else "lawn"
    if zone == "alumni":
        return "lawn" if rng.random() < .67 else "shade"
    return "shade" if rng.random() < .77 else "lawn"


def sample_zone(context, blue, key, cfg):
    rng = np.random.default_rng(cfg["seed"])
    x0, y0, x1, y1 = cfg["bounds"]
    step = cfg["step"]
    xs, ys = np.meshgrid(np.arange(x0 + step/2., x1, step), np.arange(y0 + step/2., y1, step), indexing="ij")
    candidates = np.column_stack((xs.ravel(), ys.ravel()))
    candidates += rng.uniform(-.46*step, .46*step, size=candidates.shape)
    density = fields(candidates, key, cfg["bounds"])
    rank = -np.log(rng.uniform(.0001, .9999, len(candidates))) / np.maximum(density, .002)
    sequence = np.argsort(rank)
    accepted = defaultdict(list)
    counts = Counter()
    quota = cfg["quota"]
    for i in sequence:
        if counts["planted"] >= quota:
            break
        if density[i] < .035:
            continue
        x, y = (float(a) for a in candidates[i])
        sample = context.surface(x, y)
        if sample is None:
            counts["unsupported_or_wrong_cover"] += 1
            continue
        z, nz, face, code = sample
        if code not in SOIL_CODES or nz < .57 or (code in (142,143) and z < WET_LIMIT):
            counts["unsupported_or_wrong_cover"] += 1
            continue
        if key == "wet_joint" and not (code in (142, 143) and z < 9.30):
            counts["outside_low_wet_bank"] += 1
            continue
        kind = point_kind(key, code, rng)
        axis = rng.uniform(.68, 1.19) * (.92 + .16 * math.sin(x*.91 + y*.62)**2)
        height = rng.uniform(.72, 1.24)
        scale = (axis * rng.uniform(.91, 1.10), axis * rng.uniform(.91, 1.10), height)
        angles = (rng.uniform(-.19, .19), rng.uniform(-.19, .19), rng.uniform(0., math.tau))
        variant = int(rng.integers(FORMS[kind][0]))
        *_, max_radius, max_z = blade_sheet(kind, variant)
        tilt_extra = max_z * height * (abs(math.sin(angles[0])) + abs(math.sin(angles[1])))
        reach = max_radius * max(scale[:2]) + tilt_extra + .011
        near_water = key in {"north", "pavilion", "south", "wet_joint"} and code in {142, 143, 0, 31}
        if not context.can_root(x, y, sample, reach, near_water):
            counts["path_constructed_edge_or_water"] += 1
            continue
        if not blue.place(x, y):
            counts["poisson_separation"] += 1
            continue
        pl = (x, y, z - rng.uniform(.0060, .0095))
        item = pl, variant, angles, scale, code, face, z, reach
        accepted[kind].append(item)
        counts["planted"] += 1
    return accepted, dict(counts)


def array_columns(rows):
    xyz, variants, angles, scale, codes, faces, support, reach = zip(*rows, strict=True)
    return {"xyz_m": np.asarray(xyz, dtype=np.float32), "variant": np.asarray(variants, dtype=np.int32),
            "rotation": np.asarray(angles, dtype=np.float32), "scale": np.asarray(scale, dtype=np.float32),
            "ground_code": np.asarray(codes, dtype=np.int32), "saved_face": np.asarray(faces, dtype=np.int32),
            "saved_ground_z_m": np.asarray(support, dtype=np.float32), "clear_radius_m": np.asarray(reach, dtype=np.float32)}


def save_library(batches):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "R10 · 松园湖地表草被"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    root = bpy.data.collections.new("R10_Groundcover")
    root["coordinate_frame"] = "V01 local, EPSG:32649 metre +X east +Y north; EGM2008 display Z"
    root["geometry_revision"] = GROUND_SIGN
    root["purpose"] = "Instanced three-dimensional grass clumps rooted on the saved refit terrain"
    scene.collection.children.link(root)
    groups, models = prototypes_and_nodes()
    specs = []
    for zone, records in batches.items():
        cfg = ZONES[zone]
        for kind, table in records.items():
            cid = f"R10.COVER.{zone}.{kind}"
            label = "R10 · 草被 · " + cfg["name"] + " · " + kind
            obj = points_object(label, root, groups[kind], table["xyz_m"], table["variant"], table["rotation"],
                                table["scale"], table["ground_code"], table["saved_face"], table["saved_ground_z_m"] - table["xyz_m"][:, 2])
            obj["component_id"] = cid
            obj["part_id"] = "SYSU-SC-R10-SITE-SONGYUAN"
            obj["entity_id"] = f"SYSU-SC-R10-COVER-{zone.upper()}"
            obj["geometry_revision"] = GROUND_SIGN
            obj["evidence_state"] = "inferred"
            obj["source_ids"] = ", ".join(cfg["sources"])
            obj["tufts"] = len(table["xyz_m"])
            specs.append({"component_id": cid, "count": len(table["xyz_m"]), "layer": kind, "zone": zone,
                          "bounds_m": np.round([table["xyz_m"].min(axis=0), table["xyz_m"].max(axis=0)], 5).tolist(),
                          "nominal_sources": cfg["sources"], "archive_prefix": f"{zone}_{kind}"})
    bpy.context.preferences.filepaths.save_version = 0
    filepath = HERE / "grass.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath), compress=True, relative_remap=False)
    return filepath, specs, models


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=MOTHER)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not args.source.is_file():
        raise FileNotFoundError(args.source)
    source_digest = digest(args.source)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    context = Context(bpy.context.scene)
    fingerprint, obstacles = context.ground_fingerprint, context.hard_names
    blue = BlueNoise()
    batches = {}
    zonal = {}
    for zone, cfg in ZONES.items():
        records, outcome = sample_zone(context, blue, zone, cfg)
        batches[zone] = {k: array_columns(v) for k, v in records.items() if v}
        zonal[zone] = {**cfg, "placements": outcome}
        print(zone, outcome, flush=True)
    total = sum(r["placements"].get("planted", 0) for r in zonal.values())
    if not 80000 <= total <= 140000:
        raise ValueError(f"Groundcover clump count {total} is outside the requested range")

    arrays = {f"{zone}_{kind}_{key}": v for zone, groups in batches.items() for kind, table in groups.items() for key, v in table.items()}
    np.savez_compressed(POINTS, **arrays)
    del context
    filepath, parts, prototypes = save_library(batches)
    report = {"revision": GROUND_SIGN, "collection": "R10_Groundcover", "asset": filepath.name, "sha256": digest(filepath),
              "bytes": filepath.stat().st_size, "count": total, "source_scene_sha256": source_digest,
              "source_readonly_verified": source_digest == digest(args.source), "ground_geometry_sha256": fingerprint,
              "root_archive": POINTS.name, "root_archive_sha256": digest(POINTS), "placement_zones": zonal,
              "supported_soil_codes": sorted(SOIL_CODES), "physical_keepouts": obstacles, "point_components": parts,
              "prototypes": prototypes, "sources": list(SOURCE_REFS.values())}
    if report["bytes"] > 25_000_000:
        raise ValueError(f"Grass asset grew past the budget: {report['bytes']} bytes")
    write(STATS, report)
    print(f"Grass saved {total:,} clumps; {report['bytes']:,} bytes; SHA256 {report['sha256']}", flush=True)


if __name__ == "__main__":
    main()
