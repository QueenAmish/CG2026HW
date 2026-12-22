"""Reopen the R09 asset libraries and render the material review in Cycles."""

import json
import hashlib
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


SOURCE = Path(__file__).resolve().parent
HERE = SOURCE / "取证暂存"
R09 = SOURCE.parents[1] / "M3-核心区步行接合R09"
sys.path.insert(0, str(SOURCE))
from building_materials import apply_materials, SCENE_SURFACES


VIEWS = {
    "000287": {
        "entry": ((212.445, 318.616, 15.75), (219.999, 361.147, 22.20), 28.0, None),
        "brick_close": ((214.94, 345.27, 16.0), (216.95, 358.56, 18.1), 46.0, None),
        "M203": ((255.845, 361.367, 17.08), (237.556, 357.614, 16.41), 18.35,
                 [((252, 362, 20.6), 2550, 9), ((242, 358, 20.6), 2150, 7), ((237, 358, 19.4), 1100, 5)]),
        "M201": ((213.869, 367.288, 15.66), (205.925, 364.544, 15.55), 18.75,
                 [((210, 364.1, 16.9), 280, 4), ((206.5, 365.9, 16.9), 266, 3)]),
    },
    "000274": {
        "west": ((320.55, 363.87, 11.29), (337.04, 369.33, 12.31), 38.0, None),
        "salon": ((342.404, 373.237, 11.28), (347.884, 372.452, 10.93), 22,
                  [((347.4, 372.8, 12.36), 205, 3), ((350.06, 372.93, 12.37), 225, 3)]),
        "gallery": ((338.099, 368.526, 11.28), (342.753, 366.665, 10.63), 23,
                    [((341, 366.8, 12.40), 155, 2.5), ((339.8, 368.25, 12.40), 125, 2.0)]),
        "gallery_alt": ((341.624, 364.802, 11.28), (339.51, 367.52, 10.80), 20,
                        [((341, 366.8, 12.40), 155, 2.5), ((339.8, 368.25, 12.40), 125, 2.0)]),
    },
    "000278": {
        "south": ((420.0, 282.0, 18.50), (405.0, 303.8, 17.7), 24, None),
        "atrium": ((402.8, 317.1, 15.13), (393.8, 336.2, 20.55), 22,
                   [((403, 321, 16.98), 450, 4), ((400, 334, 28), 650, 5)]),
        "atrium_alt": ((425.15, 332.8, 15.13), (392.0, 332.65, 23.75), 21,
                       [((419, 333, 17.02), 190, 4), ((402, 334, 29), 750, 5),
                        ((376, 332.5, 16.97), 475, 6), ((393, 333.5, 22.5), 575, 5)]),
        "western": ((432.17, 326.97, 27.18), (422.1, 319.7, 26.72), 22,
                    [((427.3, 324, 28.71), 395, 4), ((422.55, 320.92, 28.71), 390, 3)]),
    },
}


def add_light(scene, name, kind, position, target, watts, width):
    data = bpy.data.lights.new(name, kind)
    data.energy = watts
    if kind == "AREA":
        data.shape = "DISK"
        data.size = width
        data.color = (1.0, .948, .875)
    else:
        data.angle = width
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def signature(obj):
    if obj.type != "MESH":
        return None
    mesh = obj.data
    checksum = hashlib.sha256()
    for collection, field, dtype, stride in (
        (mesh.vertices, "co", np.float32, 3),
        (mesh.edges, "vertices", np.int32, 2),
        (mesh.loops, "vertex_index", np.int32, 1),
        (mesh.polygons, "loop_total", np.int32, 1),
    ):
        values = np.empty(len(collection) * stride, dtype=dtype)
        collection.foreach_get(field, values)
        checksum.update(memoryview(values))
    return (checksum.digest(), tuple(tuple(r) for r in obj.matrix_world))


def check_saved(part, signatures):
    path = HERE / f"packed-check-{part}.blend"
    image = bpy.data.images["fired_clay_normal.png"]
    stored_path = image.filepath_raw
    image.filepath_raw = "//pack-check-no-external-normal.png"
    bpy.context.preferences.filepaths.save_version = 0
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True)
        bpy.ops.wm.open_mainfile(filepath=str(path))
        bpy.context.view_layer.update()
        reread = bpy.data.images["fired_clay_normal.png"]
        return {
            "normal_map_dimensions": list(reread.size),
            "normal_map_sha256": hashlib.sha256(reread.packed_file.data).hexdigest(),
            "mesh_and_transforms_sha": signatures == {
                obj.name: signature(obj) for obj in bpy.context.scene.objects
            },
        }
    finally:
        current = bpy.data.images.get("fired_clay_normal.png")
        if current is not None:
            current.filepath_raw = stored_path
        path.unlink(missing_ok=True)


def render(scene, part, selected):
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 5
    scene.cycles.transmission_bounces = 9
    scene.cycles.transparent_max_bounces = 12
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 496
    scene.render.resolution_y = 304
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.world = bpy.data.worlds.new("Test ambient")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs[0].default_value = (.62, .75, .87, 1)
    sun_position = (-150, -120, 145) if part == "000274" else (108, -153, 160)
    sun = add_light(scene, "Test direct sun", "SUN", sun_position, (0, 0, 0), 2.35, .055)
    camera = bpy.data.objects.new("Test lens", bpy.data.cameras.new("Test lens"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.clip_end = 400
    for view, (eye, target, lens, fills) in VIEWS[part].items():
        if selected and f"{part}:{view}" not in selected:
            continue
        background.inputs[1].default_value = .43 if fills else .54
        sun.data.energy = 1.8 if fills else 2.35
        lamps = [
            add_light(scene, f"Test room fill {i}", "AREA", loc,
                      (loc[0], loc[1], loc[2] - 1), power, width)
            for i, (loc, power, width) in enumerate(fills or (), 1)
        ]
        camera.location = eye
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        camera.data.clip_start = .08
        scene.render.filepath = str(HERE / f"{part}_{view}.png")
        bpy.ops.render.render(write_still=True)
        for lamp in lamps:
            bpy.data.objects.remove(lamp, do_unlink=True)


def check_assembly():
    source = SOURCE.parent / "取证暂存" / "建筑与铺石原件.blend"
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    groups = {part: [] for part in VIEWS}
    for obj in scene.objects:
        part = str(obj.get("part_id", ""))[-6:]
        if part in groups:
            groups[part].append(obj)
    before = {obj.name: signature(obj) for obj in scene.objects}
    report = apply_materials(groups)
    result = {
        "groups": report,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "geometry_and_transforms_match": before == {obj.name: signature(obj) for obj in scene.objects},
    }
    (HERE / "assembly_review.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ASSEMBLY AUDIT", result, flush=True)
    if not result["geometry_and_transforms_match"] or any(
        not item["objects"] or item["unmapped_source_slots"] for item in report.values()
    ):
        raise RuntimeError("R10 assembly material slot or mesh review failed")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    chosen = [a for a in args if ":" in a]
    HERE.mkdir(exist_ok=True)
    if "--assembly" in args:
        check_assembly()
        return
    for part in VIEWS:
        if chosen and not any(a.startswith(part) for a in chosen):
            continue
        bpy.ops.wm.open_mainfile(filepath=str(R09 / "建筑库" / f"{part}.blend"))
        scene = bpy.context.scene
        for zone in ("Exterior", "Interior"):
            coll = bpy.data.collections[f"{zone}_{part}"]
            scene.collection.children.link(coll)
        bpy.context.view_layer.update()
        objects = list(scene.objects)
        before = {obj.name: signature(obj) for obj in objects}
        report = apply_materials({part: objects})[part]
        report["unchanged_geometry_layout"] = before == {obj.name: signature(obj) for obj in objects}
        report["unassigned_objects"] = [
            obj.name for obj in objects if obj.type == "MESH" and obj.get("component_id") not in SCENE_SURFACES
            and any(slot.material is None or not slot.material.get("r10_finish_key") for slot in obj.material_slots)
        ]
        report["packed_images"] = [im.name for im in bpy.data.images if im.packed_file]
        report["render_lenses"] = [view for view in VIEWS[part] if not chosen or f"{part}:{view}" in chosen]
        if "--saved-reopen" in args:
            report["saved_reopen"] = check_saved(part, before)
            scene = bpy.context.scene
        (HERE / f"{part}_review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("MATERIAL AUDIT", part, report, flush=True)
        if not report["unchanged_geometry_layout"] or report["unassigned_objects"] or report["unmapped_source_slots"]:
            raise RuntimeError(f"Material assignment failed the mesh and slot review for {part}")
        if "--saved-reopen" in args:
            saved = report["saved_reopen"]
            expected = hashlib.sha256((SOURCE / "贴图" / "fired_clay_normal.png").read_bytes()).hexdigest()
            if not saved["mesh_and_transforms_sha"] or saved["normal_map_sha256"] != expected:
                raise RuntimeError(f"Saved mesh or packed normal failed review for {part}")
        if "--audit" not in args:
            render(scene, part, chosen)


if __name__ == "__main__":
    main()
