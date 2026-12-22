"""Generate and independently reopen a standalone 577 entrance review fixture."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import entry_038 as entry


LOCK = "d31623d59668ae2ed6e386f2189931e818eacc04b739b909bbc08cd4d029603f"
REVIEW = HERE / "工作"
FIXTURE = REVIEW / "577北门独立复验.blend"
POSES = {
    "北面正视": ((-.35, 34.9, 12.18), (0.0, 18.9, 12.00), 42.),
    "北门斜视": ((-9.5, 30.5, 12.29), (0.0, 19.4, 12.38), 40.),
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(filename, data):
    (HERE / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                 encoding="utf-8")


def input_fingerprints(scene):
    keys = (entry.STAIR, entry.STAIR_CHEEKS, entry.WEST_GUARDIAN, entry.EAST_GUARDIAN,
            "site.hand.N/limestone", "site.lanterns_north/plinth")
    result = {}
    for key in keys:
        obj = entry.original(scene, key)
        verts = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        obj.data.vertices.foreach_get("co", verts)
        obj.data.calc_loop_triangles()
        triangles = np.empty(len(obj.data.loop_triangles) * 3, dtype=np.int32)
        obj.data.loop_triangles.foreach_get("vertices", triangles)
        hashed = sha256()
        hashed.update(verts.tobytes())
        hashed.update(triangles.tobytes())
        hashed.update(np.asarray(obj.matrix_world, dtype=np.float64).tobytes())
        result[key] = hashed.hexdigest()
    return result


def clay(scene):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studiolight_rotate_z = .55
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (.72, .73, .72)
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 1.20
    scene.display.shading.curvature_valley_factor = 1.25
    scene.display.shading.cavity_ridge_factor = 1.05
    scene.display.shading.cavity_valley_factor = 1.20
    scene.display.render_aa = "8"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.
    scene.world.color = (.72, .74, .76)
    scene.render.resolution_x = 1140
    scene.render.resolution_y = 704
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    for name, (start, focus, lens) in POSES.items():
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.clip_start = .06
        camera = bpy.data.objects.new(name, data)
        scene.collection.objects.link(camera)
        a, b = entry.to_world([start, focus])
        camera.location = a
        camera.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler()


def renders(scene, label):
    for name in POSES:
        scene.camera = scene.objects[name]
        scene.render.filepath = str(HERE / f"{name}_{label}.png")
        bpy.ops.render.render(write_still=True)


def saved_nosings(scene):
    stone = next(o for o in scene.objects if entry.component(o) == entry.STONE)
    world = np.asarray([tuple(stone.matrix_world @ v.co) for v in stone.data.vertices])
    local = entry.to_local(world)
    profiles = []
    for level in range(4):
        z = entry.PLATFORM_Z - level * entry.LOW_RISE
        along = [i for i, (x, y, h) in enumerate(local)
                 if abs(h - z) < .0001 and abs(y - (entry.front(x, level) - .008)) < .006]
        along.sort(key=lambda i: local[i, 0])
        profiles.append({"z_m": z, "world_xy_m": world[along, :2].tolist()})
    return profiles


def build():
    source = Path(bpy.data.filepath)
    if digest(source) != LOCK:
        raise ValueError("独立样件必须由指定的 577 冻结保存版制作")
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    before = input_fingerprints(scene)
    clay(scene)
    renders(scene, "修前")
    assembled = entry.apply(scene)
    if entry.apply(scene)["placed_now"] or input_fingerprints(scene) != before:
        raise ValueError("重复装配或原存楼梯、狮座、灯座实体有变化")
    write("工作/独立装配回执.json", {"assembly": assembled, "unchanged_original_mesh": before})
    write("接地修正范围.geojson", entry.footprint())
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), compress=True, relative_remap=False)


def reopen():
    bpy.ops.wm.open_mainfile(filepath=str(FIXTURE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    before = json.loads((REVIEW / "独立装配回执.json").read_text(encoding="utf-8"))
    actual = entry.review(scene)
    same_meshes = before["unchanged_original_mesh"] == input_fingerprints(scene)
    write("独立保存复验.json", {"fixture_sha256": digest(FIXTURE), "verified_source_sha256": LOCK,
                            "blender_version": bpy.app.version_string, "assembly": before["assembly"],
                            "frozen_component_fingerprints_match": same_meshes,
                            "saved_low_nosings": saved_nosings(scene), **actual})
    renders(scene, "修后")
    if not actual["passed"] or not same_meshes:
        raise ValueError("独立保存版复验有未通过项目")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("build", "reopen"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    REVIEW.mkdir(exist_ok=True)
    (build if args.stage == "build" else reopen)()


if __name__ == "__main__":
    main()
