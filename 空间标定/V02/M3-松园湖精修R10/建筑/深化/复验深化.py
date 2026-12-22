"""Test the 386 display option on the integrated sample, preserving the source."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
R10 = HERE.parents[1]
WORK = HERE / "取证暂存"
sys.path.insert(0, str(HERE))
from fine_finishes import COURT_WALLS, LOCAL, PREFIX, WORLD, _bounds, _key, refine


def named_view(view, eye, aim, lens):
    return {"key": view, "eye": eye, "aim": aim, "lens": lens}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(source):
    with source.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def signature(obj):
    check = hashlib.sha256()
    for source, attr, shape, dtype in (
        (obj.data.vertices, "co", 3, np.float32),
        (obj.data.loops, "vertex_index", 1, np.int32),
        (obj.data.polygons, "loop_total", 1, np.int32),
    ):
        arr = np.empty(len(source) * shape, dtype=dtype)
        source.foreach_get(attr, arr)
        check.update(memoryview(arr))
    return check.hexdigest(), tuple(tuple(row) for row in obj.matrix_world)


def tree(obj):
    matrix = LOCAL @ obj.matrix_world
    vertices = [matrix @ v.co for v in obj.data.vertices]
    faces = [tuple(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(vertices, faces)


def wall_checks(by):
    result = {}
    schedules = dict(COURT_WALLS)
    schedules["L1-MULTI.partition.E"] = ("v",1,((-2.38,1.60),(4.12,8.00)))
    for name, (axis,side,spans) in schedules.items():
        old = by[name]
        new = by[PREFIX+"wall."+name]
        low,high = _bounds(old)
        index = 1 if axis == "u" else 0
        opposite = 1-index
        old_tree, new_tree = tree(old), tree(new)

        def ray(obj_tree, station, z):
            start = [0,0,z]
            outside = low[index] if side < 0 else high[index]
            start[index] = outside + side*.17
            start[opposite] = station
            direction = [0,0,0]
            direction[index] = -side
            return obj_tree.ray_cast(Vector(start),Vector(direction),.45)[0] is not None

        hole_rays = []
        for a,b in spans:
            for t in (.15,.50,.85):
                station = a+(b-a)*t
                z = low[2]+1.55
                hole_rays.append(ray(old_tree,station,z) and not ray(new_tree,station,z))
        floor_rays, door_rays = [], []
        for station in np.linspace(low[opposite]+.055,high[opposite]-.055,111):
            z=low[2]+.45
            original = ray(old_tree,station,z)
            floor_rays.append(original==ray(new_tree,station,z))
            if not original:
                for height in (1.10,1.72,2.16):
                    z=low[2]+height
                    door_rays.append(ray(old_tree,station,z)==ray(new_tree,station,z))
        result[name] = {"added_aperture_rays": sum(hole_rays), "expected_aperture_rays": len(hole_rays),
                        "walking_level_samples": len(floor_rays), "walking_level_equal": all(floor_rays),
                        "door_clearance_samples": len(door_rays), "door_clearance_equal": all(door_rays)}
        if not all(hole_rays) or not all(floor_rays) or not all(door_rays):
            raise RuntimeError(f"Failed aperture or walk-level validation for {name}: {result[name]}")
    return result


def guard_checks(by):
    target = {
        "lake.lower.circular_guard": "lake.arc.round_landing",
        "lake.lower.side_guards": "lake.arc.apron_floor",
    }
    result = {}
    for key,support in target.items():
        obj = by[PREFIX+key]
        deck = tree(by[support])
        transform = LOCAL @ obj.matrix_world
        points = [transform @ v.co for v in obj.data.vertices]
        feet = [p for p in points if 10.294 <= p.z <= 10.301]
        height_gaps = []
        for foot in feet:
            hit = deck.ray_cast(Vector((foot.x,foot.y,foot.z+.19)), Vector((0,0,-1)),.38)[0]
            if hit is not None:
                height_gaps.append(abs(hit.z-foot.z))
        result[key] = {"sampled_feet":len(feet),"contacts":len(height_gaps),"max_gap_m":max(height_gaps,default=None)}
        if len(height_gaps) != len(feet) or not feet or max(height_gaps) > .03:
            raise RuntimeError(f"Lake guard foot support check failed: {key} {result[key]}")
    return result


def main():
    WORK.mkdir(exist_ok=True)
    scene_path = R10 / "取证暂存" / "初版整合.blend"
    source_hash = digest(scene_path)
    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    objects = [o for o in scene.objects if o.type == "MESH" and o.get("part_id") == "SYSU-SC-DRAFT-PART-000287"]
    before = {_key(o):signature(o) for o in objects}
    report = refine({"000287":objects})
    after = {_key(o):signature(o) for o in objects}
    report["source_sha256"] = source_hash
    report["unchanged_source_mesh_and_transforms"] = before == after and digest(scene_path) == source_hash
    current = {_key(o):o for o in scene.objects if o.type=="MESH"}
    report["real_windows_and_walk_level"] = wall_checks(current)
    report["lake_guard_support"] = guard_checks(current)
    if not report["unchanged_source_mesh_and_transforms"]:
        raise RuntimeError("R10 display option changed original source mesh or placement")
    report["repeat_call_no_new_geometry"] = refine({"000287":objects}).get("already_applied")
    (WORK/"深化回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("DETAIL CHECK", len(report["new_objects"]), len(report["archived"]), len(report["real_windows_and_walk_level"]), flush=True)
    if "--audit" in sys.argv:
        return
    sample = WORK / "386_深化独立副本.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(sample), compress=True, relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(sample))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    reread = {_key(o):o for o in scene.objects if o.type=="MESH"}
    report["saved_revision_objects"] = sum(code in reread for code in report["new_objects"])
    archived = [reread[key] for key in report["archived"]]
    states = {obj: (obj.hide_get(), obj.hide_viewport) for obj in archived}
    try:
        for obj in archived:
            obj.hide_viewport = False
            obj.hide_set(False)
        bpy.context.view_layer.update()
        report["saved_wall_and_walk_samples"] = wall_checks(reread)
        report["saved_guard_support"] = guard_checks(reread)
        report["saved_source_geometry_match"] = before == {key: signature(reread[key]) for key in before}
    finally:
        for obj,(local,global_state) in states.items():
            obj.hide_set(local)
            obj.hide_viewport = global_state
    report["saved_revision_sha256"] = digest(sample)
    (WORK/"深化回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if report["saved_revision_objects"] != len(report["new_objects"]) or not report["saved_source_geometry_match"]:
        raise RuntimeError("Display revision or source geometry differs after readback")
    if "--no-render" in sys.argv:
        return
    poses = read(R10/"机位.json")
    class_pose = read(R10/"建筑"/"室内复验机位.json")["views"]["000287"]["m201"]
    cam = bpy.data.objects.new("R10 detail review lens",bpy.data.cameras.new("R10 detail review lens"))
    scene.collection.objects.link(cam)
    scene.camera=cam
    scene.render.resolution_x=704
    scene.render.resolution_y=440
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.image_settings.file_format="PNG"
    scene.render.engine="CYCLES"
    scene.cycles.samples=14
    scene.cycles.use_denoising=True
    scene.cycles.device="CPU"
    chosen = [v for v in poses if v["key"][:2] in ("01","03","05")]
    chosen.append(named_view("11_M201教室",class_pose["eye"],class_pose["target"],class_pose["focal_length_mm"]))
    chosen.append(named_view("03b_铭牌近看",list(WORLD@Vector((71.8,2.98,18.65))),
                            list(WORLD@Vector((59.9,2.95,18.23))),39))
    for pose in chosen:
        cam.location=pose["eye"]
        cam.rotation_euler=(Vector(pose["aim"])-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.lens=pose["lens"]
        scene.render.filepath=str(WORK/f'{pose["key"]}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
