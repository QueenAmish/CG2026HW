"""Save and reopen the two-component finish, then reproduce H10 with signed local geometry."""

from hashlib import file_digest
import gzip
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import westfinish091 as finish


STAGE = HERE.parents[1]
GROUND = STAGE / "实景精修/装配/南校园地表与景观.blend"
PACKED = STAGE / "实景精修/装配/实网格/000091.blend"
EDITABLE = STAGE / "实景精修/建筑/材质库/000091.blend"
INDEX = STAGE / "实景精修/装配/构件定位/000091.json.gz"
REFERENCE = STAGE / "实景精修/检查图/场景实景复核/H10_日间复核.json"
RESULT = HERE / "000091西北阶原铺装饰面-可编辑.blend"
HOLD = HERE / "000091原件保存控制.json"
REPORT = HERE / "黑石屋双入口饰面独立重开.json"


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def stamp(scene):
    return {str(obj.get("component_id")): [finish.signature(obj), [slot.material.name if slot.material else None for slot in obj.material_slots]]
            for obj in scene.objects if obj.type == "MESH" and obj.get("part_id") == finish.PART and obj.get("component_id")}


def build(scene):
    if Path(bpy.data.filepath).resolve() != EDITABLE.resolve():
        raise ValueError("Open the original editable 091 source when baking this optional variant")
    prior = stamp(scene)
    changes = finish.apply(scene)
    if not changes["passed"]:
        raise ValueError(changes)
    after = stamp(scene)
    altered = [identity for identity, initial in prior.items() if initial != after[identity]]
    assert set(altered) == set(finish.KITS)
    assert finish.apply(scene)["changed_components"] == 0
    assert finish.rollback(scene)["passed"] and stamp(scene) == prior
    assert finish.apply(scene)["passed"] and stamp(scene) == after
    assert all(prior[component][0] == after[component][0] for component in altered)
    write(HOLD, {"source_sha256": sha(EDITABLE), "before": prior, "after": after, "altered": altered})
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(RESULT), compress=True)


def reopen(scene):
    check = load(HOLD)
    geometry = finish.review(scene)
    assert geometry["passed"] and stamp(scene) == check["after"]
    assert finish.rollback(scene)["passed"] and stamp(scene) == check["before"]
    assert finish.apply(scene)["passed"] and stamp(scene) == check["after"]
    write(REPORT, {"passed": True, "editable_source_sha256": check["source_sha256"], "candidate_sha256": sha(RESULT),
                   "only_materials": check["altered"], "unaffected_mesh_components": len(check["after"]) - len(check["altered"]),
                   "geometry_and_face_indices_preserved": True, "saved_material_recovery_passed": True, "readback": geometry})


def append(scene, path, collected):
    with bpy.data.libraries.load(str(path), link=False) as (available, requested):
        requested.collections = [n for n in available.collections if n == collected]
    if len(requested.collections) != 1:
        raise ValueError(f"Missing scene collection {collected}")
    scene.collection.children.link(requested.collections[0])
    scene.view_layers[0].update()
    return requested.collections[0]


def packed_surface_rays(scene, reference):
    with gzip.open(INDEX, "rt", encoding="utf8") as handle:
        ranges = json.load(handle)["parts"]["R17_Out_000091"]
    camera = Matrix(reference["projection"])
    graph = bpy.context.evaluated_depsgraph_get()
    rows = []
    for x, y in ((680, 182), (735, 193), (810, 202), (838, 213), (705, 223), (920, 193)):
        travel = camera.to_3x3() @ Vector(((x / 964. - .5) * 36. / reference["lens"],
                         (.5 - y / 602.) * 36. / reference["lens"] * 602. / 964., -1.))
        hit, vertex, normal, idx, obj, _ = scene.ray_cast(graph, camera.translation, travel.normalized(), distance=28.)
        if not hit:
            continue
        part = next((row[0] for row in ranges if row[2] == obj.name and row[5] <= idx < row[5] + row[6]), None)
        material = obj.material_slots[obj.data.polygons[idx].material_index].material
        owner = obj.get("component_id") or obj.get("feature_id") or obj.name
        rows.append({"pixel": [x, y], "xyz": list(vertex), "component": part, "object": str(owner),
                     "source_surface": material.name if material else None, "face": idx})
    if len([row for row in rows if row["component"] == "BS-W-path"]) < 5:
        raise ValueError(f"Missing the signed near apron in H10: {rows}")
    return rows


def illumination(scene, reference):
    world = bpy.data.worlds.new("091 examination daylight")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.50, .55, .62, 1.)
    bg.inputs["Strength"].default_value = .55
    scene.world = world
    data = bpy.data.lights.new("091 diffuse comparison daylight", "SUN")
    data.energy, data.angle = 1.77, radians(17.)
    lamp = bpy.data.objects.new(data.name, data)
    lamp.rotation_euler = (radians(-20.), radians(-34.), radians(19.))
    scene.collection.objects.link(lamp)
    camera = bpy.data.cameras.new("091 comparison camera")
    camera.clip_start, camera.clip_end = .056, 90.
    eye = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(eye)
    eye.matrix_world = Matrix(reference["projection"])
    eye.data.lens = reference["lens"]
    scene.camera = eye
    scene.render.engine = "CYCLES"
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.resolution_x, scene.render.resolution_y = 672, 420
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    return eye


def render(scene, name):
    scene.render.filepath = str(HERE / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def actual_views():
    ref = load(REFERENCE)
    if sha(PACKED) != ref["model_signatures"]["000091"] or sha(GROUND) != ref["whole_source"]:
        raise ValueError("The 091 structure or ground differs from the signed H10")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(GROUND), link=False) as (available, requested):
        requested.objects = [name for name in available.objects if name in ("E+00 N-01 · 接地与绿地", "E+00 N-01 · 地面道路与广场")]
    for obj in requested.objects:
        scene.collection.objects.link(obj)
    old = append(scene, PACKED, "R17_Out_000091")
    previous = packed_surface_rays(scene, ref)
    write(HERE / "H10白坪完整签名首击.json", previous)
    camera = illumination(scene, ref)
    render(scene, "H10原实体白坪")
    scene.collection.children.unlink(old)
    append(scene, RESULT, "Exterior_000091")
    assert finish.review(scene)["passed"]
    render(scene, "H10西阶实体灰铺面")
    data = finish.plan()
    eye, target = finish.transform(data, -7.42, 17.55), finish.transform(data, -5.70, 12.93)
    camera.location = (*eye, 22.24)
    camera.rotation_euler = (Vector((*target, 20.99)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 32.
    render(scene, "北门短阶与原接路灰铺面")


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1]
    if mode == "build":
        build(bpy.context.scene)
    elif mode == "reopen":
        reopen(bpy.context.scene)
    else:
        actual_views()
