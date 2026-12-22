"""Read the actual 496 basement, native approaches and signed public tiles."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
WORK = HERE / "工作"
SOURCE = STAGE / "实景精修/装配/南校园地表与景观.blend"
SIGNED = STAGE / "实景精修/装配/实网格/000272.blend"
SCENE_INDEX = STAGE / "工作/环境构件索引.json.gz"
LINKS = STAGE / "实景精修/装配/构件定位/000272.json.gz"
MOUNTS = STAGE / "建筑/学一饭堂照明接地"
sys.path.insert(0, str(MOUNTS))
import mount496 as mounts


ID0 = "CAMPUS/TERRAIN/-1/-1/0"
ID1 = "CAMPUS/TERRAIN/-1/-1/1"
IDS = (ID0, ID1)
BOX = (-238., -165., -176., -90.)
PIECES = ("496.B1.BasementEdge", "496.B1.StructuralSlab", "496.L1.StructuralSlab", "496.Stair.B1.L1",
          "496.Site.B1", "496.Site.NorthThreshold", "496.Site.LocalFrozen", "496.Site.FootingsAndWallBase")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def relevant(extent):
    a, b = extent
    return a[0] < BOX[2] and b[0] > BOX[0] and a[1] < BOX[3] and b[1] > BOX[1]


def partial(scene, with_building=True):
    with gzip.open(SCENE_INDEX, "rt", encoding="utf8") as stream:
        source_records = json.load(stream)
    keys = {row["name"] for row in source_records if row.get("visible") and row.get("bounds") and relevant(row["bounds"])
            and row["id"].startswith(("CAMPUS/TERRAIN/", "CAMPUS/R17/EXTRA/", "CAMPUS/PAVE/"))}
    keys.update(("E-01 N-01 · 接地与绿地", "E-01 N-01 · 地面道路与广场"))
    with bpy.data.libraries.load(str(SOURCE), link=False) as (available, selected):
        selected.objects = sorted(keys.intersection(available.objects))
    group = bpy.data.collections.new("496 Selected genuine landscape")
    scene.collection.children.link(group)
    for obj in selected.objects:
        group.objects.link(obj)
    if not set(IDS) <= {cid(obj) for obj in group.objects}:
        raise ValueError("Both saved E-01 N-01 ground tiles are required")
    if with_building:
        with bpy.data.libraries.load(str(SIGNED), link=False) as (available, selected):
            selected.collections = [name for name in available.collections if name in ("R17_In_000272", "R17_Out_000272")]
        if len(selected.collections) != 2:
            raise ValueError("The signed exterior and B1 interior are required")
        for collection in selected.collections:
            scene.collection.children.link(collection)
    scene.view_layers[0].update()
    return group


def ground_cast(obj, u, v, start=22.):
    inverse = obj.matrix_world.inverted()
    down = (inverse.to_3x3() @ Vector((0., 0., -1.))).normalized()
    hit, point, normal, face = obj.ray_cast(inverse @ mounts.xyz(u, v, start), down, distance=18.)
    if not hit:
        return None
    code = obj.data.attributes.get("source_surface_code")
    return {"z": (obj.matrix_world @ point).z, "face": face, "code": code.data[face].value if code else None}


def scene_cast(scene, u, v, top):
    hit, point, normal, face, obj, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), mounts.xyz(u, v, top),
                                                     Vector((0., 0., -1.)), distance=16.)
    if not hit:
        return None
    return {"id": cid(obj), "z": point.z, "clear_m": top - point.z, "packed_face": face}


def read_saved(scene, group):
    _, native = mounts.inventory(scene)
    actual = {}
    for name, piece in native.items():
        if not any(name.startswith(i) for i in PIECES):
            continue
        obj, start = piece.obj, piece.first_vertex
        cloud = [mounts.rounded(mounts.local(obj.matrix_world @ v.co)) for v in obj.data.vertices[start:start + piece.vertices]]
        actual[name] = {"u_v_z": cloud, "geometry": len(cloud), "box_local": [[f(r[i] for r in cloud) for i in range(3)] for f in (min, max)]}
    views = []
    for unit in mounts.interior_layout():
        if unit.room != mounts.B1:
            continue
        u, v = unit.center
        views.append({"light": unit.uid, "u_v": (u, v), "at_z": unit.underside - .009,
                      "first": scene_cast(scene, u, v, unit.underside - .009),
                      "public": {cid(obj): hit for obj in group.objects if (hit := ground_cast(obj, u, v))}})
    lanes = []
    for u, v, role in [(13.5, v, "B1 patio-to-door") for v in (-5.42, -4.3, -2.1, -.30, .1, .38, 1., 2.6)] + [
        (18.73, v, "B1 outdoor approach") for v in (-11.1, -10.35, -10.19, -10.08, -9.82, -8.62, -7.42, -6.22, -5.82, -5.61)] + [
        (12.65, v, "north ground level entry") for v in (43.6, 44.23, 44.75, 45.23, 45.6, 46.02, 47.26)]:
        lanes.append({"path": role, "u_v": (u, v), "first": scene_cast(scene, u, v, 17.12 if v > 40. else 16.06),
                      "public": {cid(obj): hit for obj in group.objects if (hit := ground_cast(obj, u, v))}})
    output = {"source_sha256": sha(SOURCE), "house_sha256": sha(SIGNED),
              "tiles": {cid(obj): {"faces": len(obj.data.polygons), "attributes": [(att.name, att.data_type, att.domain) for att in obj.data.attributes],
                                   "polygon_sizes": sorted(set(p.loop_total for p in obj.data.polygons))} for obj in group.objects},
              "known_native_geometry": actual, "lights": views, "walks": lanes}
    return output


def main():
    WORK.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    group = partial(scene)
    report = read_saved(scene, group)
    save(HERE / "手工构件及公共穿入源测.json", report)
    for point in report["lights"]:
        print(point["light"], point["first"], flush=True)


if __name__ == "__main__":
    main()
