"""Read 359 Songtaoyuan and only its signed public surfaces, without opening the campus."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
WORK = HERE / "工作"
PUBLIC = STAGE / "实景精修/装配/南校园地表与景观.blend"
BUILDING = STAGE / "实景精修/装配/实网格/000278.blend"
INDEX = STAGE / "实景精修/装配/构件定位/000278.json.gz"
OLD_AUDIT = STAGE / "实景精修/复核/室内与公共地表/000278.json"
NATIVE = STAGE.parent / "全校高精度白模/批次17/000278_松涛园"
META = NATIVE / "model.json"
OUT = "R17_Out_000278"
IN = "R17_In_000278"
RECEIVER = "CAMPUS/TERRAIN/1/1/0"
ROAD = "CAMPUS/TERRAIN/1/1/1"
SCOPE = (337.0, 291.0, 471.0, 380.0)
PRIMARY = ("slab-B1", "slab-L1", "basement-structure", "stairs-B1-L1", "north-arcade-platform",
           "south-entrance-platform", "south-steps", "atrium-square-pavers")
PART_PREFIXES = ("north-", "south-", "east-", "west-", "main-", "slab-", "room-walls-B1")
PORTALS = {"north-court-to-L1-core", "south-court-to-L1-lobby", "east-lane-to-service-L1", "main-stair-to-B1",
           "atrium-gallery-return-L2", "atrium-gallery-return-L3"}


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def overlap(extent):
    (a, b), c = extent, SCOPE
    return a[0] < c[2] and b[0] > c[0] and a[1] < c[3] and b[1] > c[1]


def append_env(scene):
    key_file = STAGE / "工作/环境构件索引.json.gz"
    with gzip.open(key_file, "rt", encoding="utf8") as stream:
        index = json.load(stream)
    mesh_names = {row["name"] for row in index if row.get("visible") and row.get("bounds") and overlap(row["bounds"])
                 and row["id"].startswith(("CAMPUS/TERRAIN/", "CAMPUS/R17/EXTRA/", "CAMPUS/PAVE/", "R11/PAVING/"))}
    mesh_names.update(("E+01 N+01 · 接地与绿地", "E+01 N+01 · 地面道路与广场"))
    with bpy.data.libraries.load(str(PUBLIC), link=False) as (available, selected):
        selected.objects = sorted(mesh_names.intersection(available.objects))
    out = bpy.data.collections.new("359 松涛园 · 已签公共地表局部选件")
    scene.collection.children.link(out)
    for obj in selected.objects:
        out.objects.link(obj)
    if not {RECEIVER, ROAD} <= {cid(obj) for obj in out.objects}:
        raise ValueError("Missing the actual Songtaoyuan ground/road tile")
    scene.view_layers[0].update()
    return out


def append_building(scene):
    with bpy.data.libraries.load(str(BUILDING), link=False) as (available, selected):
        selected.collections = [name for name in available.collections if name in (OUT, IN)]
    if len(selected.collections) != 2:
        raise ValueError("The signed 359 inner and outer meshes are required")
    for group in selected.collections:
        scene.collection.children.link(group)
    scene.view_layers[0].update()


def inventory(scene):
    with gzip.open(INDEX, "rt", encoding="utf8") as stream:
        register = json.load(stream)
    if not register["part_id"].endswith("000278"):
        raise ValueError("Scope is not the signed Songtaoyuan index")
    records = {}
    for group in (OUT, IN):
        for name, role, mesh_name, start, count, face, size, room in register["parts"][group]:
            obj = scene.objects.get(mesh_name)
            if obj is not None:
                records[name] = (obj, start, count, face, size, role, room)
    return records


def signed_geometry(piece):
    obj, start, count, face, size, role, room = piece
    world = obj.matrix_world
    pts = [world @ v.co for v in obj.data.vertices[start:start + count]]
    polys = [tuple(i - start for i in item.vertices) for item in obj.data.polygons[face:face + size]]
    if not pts or not polys or min(i for poly in polys for i in poly) < 0 or max(i for poly in polys for i in poly) >= len(pts):
        raise ValueError("The component face range has changed from the signed index")
    return pts, polys


def piece_tree(piece):
    return BVHTree.FromPolygons(*signed_geometry(piece))


def ray(obj, x, y, z=15.):
    inv = obj.matrix_world.inverted()
    start = inv @ Vector((x, y, z))
    direction = (inv.to_3x3() @ Vector((0., 0., -1.))).normalized()
    hit, point, no, face = obj.ray_cast(start, direction, distance=9.)
    if not hit:
        return None
    tags = obj.data.attributes.get("source_surface_code")
    return {"id": cid(obj), "z": (obj.matrix_world @ point).z, "face": face,
            "code": tags.data[face].value if tags and tags.domain == "FACE" else None}


def scene_hit(scene, origin, distance=14.):
    got, pt, normal, index, obj, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(origin),
                                                    Vector((0., 0., -1.)), distance=distance)
    return {"id": cid(obj), "z": pt.z, "face": index, "clear_m": origin[2] - pt.z} if got else None


def report(scene, terrain):
    native = inventory(scene)
    first_sample = read(OLD_AUDIT)["low_levels"][0]
    shapes = {}
    for name, part in native.items():
        if name in PRIMARY or name.startswith(PART_PREFIXES) and part[-2] in ("wall", "stair", "floor", "site", "site_finish"):
            points, faces = signed_geometry(part)
            shapes[name] = {"xyz": [list(p) for p in points], "faces": faces, "bounds": [[float(f(p[i] for p in points))
                                  for i in range(3)] for f in (min, max)], "role": part[-2]}
    lower = piece_tree(native["slab-B1"])
    ceiling = piece_tree(native["slab-L1"])
    host = next(obj for obj in terrain.objects if cid(obj) == RECEIVER)
    cases = []
    for ix in range(347, 459, 3):
        for iy in range(302, 366, 3):
            low = lower.ray_cast(Vector((ix, iy, 9.38)), Vector((0., 0., -1.)), 1.0)[0]
            if low is None:
                continue
            high = ceiling.ray_cast(Vector((ix, iy, 12.91)), Vector((0., 0., 1.)), 1.0)[0]
            ground = ray(host, ix, iy, 15.0)
            cases.append((ix, iy, low.z, high.z if high is not None else None, ground))
    meta = read(META)
    paths = []
    for route in meta["paths"]:
        if route["level"] != "B1" and route["id"] not in PORTALS:
            continue
        for i, (x, y, z) in enumerate(route["points"]):
            paths.append({"path": route["id"], "level": route["level"], "i": i, "world": (x, y, z),
                          "first": scene_hit(scene, (x, y, z + min(1.45, 13.155 - z) if z < 12.3 else z + .65)),
                          "ground": ray(host, x, y, 16.)})
    fixtures = []
    for x, y, floor, old in first_sample["occupied_probe"]:
        fixtures.append({"world_floor": [x, y, floor], "ground": ray(host, x, y, 13.155),
                         "first": scene_hit(scene, (x, y, 13.155))})
    return {"sources": {str(p.relative_to(STAGE)): sha(p) for p in (PUBLIC, BUILDING, INDEX)},
            "geometry": shapes, "grid": cases, "working_paths": paths, "fixtures": fixtures,
            "tiles": {cid(obj): {"polygons": len(obj.data.polygons), "matrix": [list(row) for row in obj.matrix_world],
                                  "attributes": [[a.name, a.data_type, a.domain] for a in obj.data.attributes]}
                      for obj in terrain.objects if obj.type == "MESH" and not obj.hide_render}}


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    ground = append_env(scene)
    append_building(scene)
    values = report(scene, ground)
    save(WORK / "松涛园真实楼板墙与穿入测点.json", values)
    n = sum(row[4] is not None and row[3] is not None and row[2] + .15 < row[4]["z"] < row[3] for row in values["grid"])
    print("UV_278", len(values["grid"]), n, len(values["working_paths"]), flush=True)
