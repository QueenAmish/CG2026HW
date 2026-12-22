"""Triage the 15 saved basement probes against the actual 705 ramp and surroundings."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
FIELD = STAGE / "实景精修/装配/南校园地表与景观.blend"
BUILDING = STAGE / "实景精修/装配/实网格/000113.blend"
INDEX = STAGE / "实景精修/装配/构件定位/000113.json.gz"
RELEASE = STAGE / "实景精修/复核/实网格分库/000113.json"
PUBLIC_REPORT = STAGE / "实景精修/复核/下部空间逐项复核.json"
FIELD_INDEX = STAGE / "工作/精修/分栋查地/下沉梯回读/场地索引.json"
FRAME = STAGE.parent / "全校高精度白模/批次23/000113_中大科技园二期/骨架尺度与坐标.json"
TERRAIN = "CAMPUS/TERRAIN/-3/-2/0"
RAMP = "SITE-INFERRED-GARAGE-RAMPS"
SURFACES = {RAMP, "B1-STRUCTURAL-SLAB", "B2-STRUCTURAL-SLAB", "L01-STRUCTURAL-SLAB"}
BOUNDS = np.array([[-2., 3., 6.9], [86., 27.0, 15.0]])
DOWN = Vector((0., 0., -1.))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


FRAME_DATA = read(FRAME)
ORIGIN = np.array(FRAME_DATA["world_origin_sw"])
BASIS = np.array((FRAME_DATA["east_u_dir"], FRAME_DATA["north_v_dir"]))


def local(world):
    coords = np.array(world, dtype=float, copy=True)
    coords[..., :2] = (coords[..., :2] - ORIGIN) @ BASIS.T
    return coords


def world(uvz):
    coords = np.array(uvz, dtype=float, copy=True)
    coords[..., :2] = ORIGIN + coords[..., :2] @ BASIS
    return coords


def append_objects(scene, library, names):
    with bpy.data.libraries.load(str(library), link=False) as (available, selected):
        if not set(names) <= set(available.objects):
            raise ValueError(f"Missing signed objects in {library.name}: {set(names) - set(available.objects)}")
        selected.objects = list(names)
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    return selected.objects


class Surface:
    def __init__(self, triangles, labels):
        keep = (triangles.min(1) <= BOUNDS[1]).all(1) & (triangles.max(1) >= BOUNDS[0]).all(1)
        self.tri = triangles[keep]
        self.labels = np.asarray(labels)[keep]
        self.bvh = BVHTree.FromPolygons(self.tri.reshape((-1, 3)), np.arange(self.tri.size // 3).reshape((-1, 3)), all_triangles=True)

    def hit(self, start, direction, distance):
        point, normal, face, depth = self.bvh.ray_cast(Vector(start), Vector(direction), distance)
        if point is None:
            return None
        return {"part": str(self.labels[face]), "uvz": [round(float(p), 6) for p in point],
                "normal_z": round(float(normal.z), 6), "distance": round(float(depth), 6)}

    def column(self, u, v, lo=7., hi=14.6):
        result = []
        while hi > lo:
            hit = self.hit((u, v, hi), DOWN, hi - lo)
            if hit is None:
                break
            result.append(hit)
            hi = hit["uvz"][2] - .00025
        return result


def first(trees, origin, aim, extra=0.03):
    direction = np.asarray(aim) - origin
    length = float(np.linalg.norm(direction))
    if length < .0001:
        return None
    hits = [hit for tree in trees if (hit := tree.hit(origin, direction / length, length + extra))]
    return min(hits, key=lambda row: row["distance"]) if hits else None


def object_tris(obj):
    data = obj.data
    data.calc_loop_triangles()
    coords = np.empty((len(data.vertices), 3), dtype=np.float32)
    data.vertices.foreach_get("co", coords.ravel())
    mat = np.asarray(obj.matrix_world, dtype=float)
    points = local(coords @ mat[:3, :3].T + mat[:3, 3])
    tris = np.empty((len(data.loop_triangles), 3), dtype=np.int32)
    data.loop_triangles.foreach_get("vertices", tris.ravel())
    owner = np.empty(len(tris), dtype=np.int32)
    data.loop_triangles.foreach_get("polygon_index", owner)
    return points[tris], owner


def load(scene):
    with gzip.open(INDEX, "rt", encoding="utf-8") as stream:
        index = json.load(stream)
    signed = read(RELEASE)
    if not (signed["passed"] and signed["source"] == index["source_sha"]
            and signed["sha256"] == sha(BUILDING) and signed["lookup_sha"] == sha(INDEX)):
        raise ValueError("Signed building mesh and component index disagree")
    parts = [dict(zip(index["columns"], row, strict=True)) for subset in index["parts"].values() for row in subset]
    objects = append_objects(scene, BUILDING, sorted({p["mesh"] for p in parts}))
    all_tris, all_labels = [], []
    for obj in objects:
        tris, source_face = object_tris(obj)
        owners = np.full(len(obj.data.polygons), "unknown", dtype="U80")
        for row in parts:
            if row["mesh"] == obj.name:
                start = row["face_start"]
                owners[start:start + row["face_count"]] = row["component_id"]
        keep = (tris.min(1) <= BOUNDS[1]).all(1) & (tris.max(1) >= BOUNDS[0]).all(1)
        all_tris.append(tris[keep])
        all_labels.append(owners[source_face[keep]])
    tris = np.concatenate(all_tris)
    labels = np.concatenate(all_labels)
    part_trees = {key: Surface(tris[labels == key], labels[labels == key]) for key in SURFACES}
    field = read(FIELD_INDEX)
    row = next(item for item in field["objects"] if item["key"] == TERRAIN)
    path = FIELD_INDEX.parent / (row["file"] + ".npz")
    if sha(path) != row["sha"]:
        raise ValueError("Signed public triangle cache has been changed")
    tile, = append_objects(scene, FIELD, [row["name"]])
    soil, _ = object_tris(tile)
    with np.load(path) as recorded:
        archived = local(recorded["tri"])
    return Surface(tris, labels), Surface(soil, ["public"] * len(soil)), Surface(archived, ["archive"] * len(archived)), part_trees


def hit_z(tree, u, v, hi=13., lo=7.2):
    hit = tree.hit((u, v, hi), DOWN, hi - lo)
    return None if hit is None else hit["uvz"][2]


def run(scene):
    building, public, archive, parts = load(scene)
    source = read(PUBLIC_REPORT)
    pending = next(row for row in source["by_building"] if row["code"] == "000113")["unresolved"]
    ramp = parts[RAMP]
    ramp_select = (ramp.tri[:, :, 0].min(1) > 17.) & (ramp.tri[:, :, 1].min(1) > 15.)
    ramp_local = ramp.tri[ramp_select]
    u0, v0, _ = ramp_local.min(axis=(0, 1))
    u1, v1, _ = ramp_local.max(axis=(0, 1))
    recorded = []
    for index, (x, y, floor, flagged, tag) in enumerate(pending):
        u, v, h = local((x, y, flagged))
        station = min(u1 - .035, max(u0 + .035, u))
        targets = []
        if u0 - .15 < u < u1 + .15 and v0 - .15 < v < v1 + .15:
            for eyv in (v0 + 1.0, (v0 + v1) / 2., v1 - 1.0):
                for eu in (station, max(u0 + .12, station - 2.9), min(u1 - .12, station + 2.9)):
                    deck = hit_z(ramp, eu, eyv, 11.25, 7.15)
                    eye = (eu, eyv, deck + 1.21)
                    targets.append({"eye_uvz": [round(p, 6) for p in eye], "first_hit": first((building, public), eye, (u, v, h))})
        recorded.append({"index": index, "world_xy": [x, y], "uvz": [float(u), float(v), float(h)], "old_floor_z": floor,
                         "original_classification": tag, "building_column": building.column(u, v), "public_column": public.column(u, v),
                         "archive_column": archive.column(u, v), "signed_ramp_surface": hit_z(ramp, u, v, 11.25, 7.15),
                         "view_from_ramp": targets})
    sections = []
    for u in np.linspace(u0 - .09, u1 + .09, 84):
        for v in np.unique(np.r_[v0 + np.array((-.55, -.32, -.22, -.15, -.10, -.07, -.045, -.031, -.016, -.008, 0., .008, .016, .031, .045, .07, .10, .17, .285)),
                               np.linspace(v0 + .45, v1 - .45, 9),
                               v1 + np.array((-.285, -.17, -.10, -.07, -.045, -.031, -.016, -.008, 0., .008, .016, .031, .045, .07, .10, .15, .22, .32, .55))]):
            deck = hit_z(ramp, u, v, 11.25, 7.15)
            ground = hit_z(public, u, v, 14.25, 7.15)
            zb1 = hit_z(parts["B1-STRUCTURAL-SLAB"], u, v, 11., 9.7)
            if deck is None and ground is None:
                continue
            sections.append([round(float(u), 6), round(float(v), 6), deck, ground, zb1])
    doc = {"building_sha256": sha(BUILDING), "public_tile_sha256_in_audit": read(FIELD_INDEX)["parent"], "active_public_sha256": sha(FIELD),
           "ramp_local_bounds": [float(u0), float(v0), float(u1), float(v1)], "actual_ramp_triangles": ramp_local.tolist(),
           "sample_points": recorded, "section_fields": ["u", "v", "actual_ramp_top", "actual_public_top", "actual_B1_top"],
           "profiles": sections}
    write(HERE / "坡口与余点首击.json", doc)
    print("RAMP113", doc["ramp_local_bounds"], "points", len(recorded), "section points", len(sections), flush=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    run(bpy.context.scene)
