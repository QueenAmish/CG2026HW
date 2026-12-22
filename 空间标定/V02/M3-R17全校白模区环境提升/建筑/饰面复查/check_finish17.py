"""Render a bounded pair from the exact issued camera and one signed building."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(HERE))

from inspect_area17 import camera, shotlist
import director17 as director
from finish_review17 import apply, component, for_code, review


LIBRARY = HERE.parent / "材质库"
SHOT = HERE / "同机位"
VIEWS = {
    "000052": {"key": "000052-东侧", "inner": False, "entrance_xy": (.50, .47),
               "archive": "批次04/000052_陈嘉庚堂", "camera_name": "exterior"},
    "000091": {"key": "H06", "inner": False, "entrance_xy": (.683, .50)},
    "000096": {"key": "000096-外观", "inner": False, "entrance_xy": (.50, .45), "archive": "批次15/000096_校工会", "camera_name": "exterior"},
    "000098": {"key": "000098-外观", "inner": False, "entrance_xy": (.50, .45), "archive": "批次19/000098_法学院", "camera_name": "exterior"},
    "000102": {"key": "000102-外观", "inner": True, "entrance_xy": (.50, .45), "archive": "批次23/000102_中大科技园一期", "camera_name": "exterior"},
    "000139": {"key": "000139-北面", "inner": False, "entrance_xy": (.50, .45),
               "archive": "批次02/000139_陈寅恪故居", "camera_name": "north"},
    "000218": {"key": "W01", "inner": True, "entrance_xy": (.468, .423)},
    "000273": {"key": "000273-外观", "inner": True, "entrance_xy": (.50, .45), "archive": "批次17/000273_紫荆园", "camera_name": "exterior"},
    "000276": {"key": "000276-外观", "inner": False, "entrance_xy": (.50, .45), "archive": "批次23/000276_岭南学院", "camera_name": "exterior"},
}


def digest(path):
    with path.open("rb") as incoming:
        return file_digest(incoming, "sha256").hexdigest()


def hash_array(h, words, attr, width, dtype):
    data = np.empty(len(words) * width, dtype)
    words.foreach_get(attr, data)
    h.update(data.tobytes())


def invariants(scene, code):
    geometry, placement, faceslots = sha256(), sha256(), sha256()
    slots = []
    for o in for_code(scene, code, include_hidden=True):
        mesh = o.data
        key = (o.name, component(o), str(o.get("entity_id", "")), str(o.get("geometry_revision", "")),
               bool(o.hide_render), bool(o.hide_viewport), [c.name for c in o.users_collection])
        placement.update(repr(key).encode("utf-8"))
        placement.update(np.array(o.matrix_world).tobytes())
        geometry.update(str((o.name, len(mesh.vertices), len(mesh.polygons), len(mesh.loops))).encode("utf-8"))
        hash_array(geometry, mesh.vertices, "co", 3, np.float32)
        hash_array(geometry, mesh.loops, "vertex_index", 1, np.int32)
        hash_array(faceslots, mesh.polygons, "material_index", 1, np.int32)
        faceslots.update(str(len(o.material_slots)).encode("utf8"))
        slots.extend((o.name, i, slot.material.name if slot.material else None) for i, slot in enumerate(o.material_slots))
    return {"vertices_faces_sha256": geometry.hexdigest(), "component_visibility_transform_sha256": placement.hexdigest(),
            "slot_count_and_polygon_binding_sha256": faceslots.hexdigest()}, slots


def front_ray(scene, frame, uv):
    # Camera coordinates use the exact existing frame, including existing lens shifts.
    view = frame.data.view_frame(scene=scene)
    x = min(co.x for co in view) + uv[0] * (max(co.x for co in view) - min(co.x for co in view))
    y = min(co.y for co in view) + uv[1] * (max(co.y for co in view) - min(co.y for co in view))
    if frame.data.type == "ORTHO":
        head = frame.matrix_world @ Vector((x, y, 0.))
        ray = (frame.matrix_world.to_3x3() @ Vector((0., 0., -1.))).normalized()
    else:
        head = frame.matrix_world.translation.copy()
        ray = (frame.matrix_world.to_3x3() @ Vector((x, y, view[0].z))).normalized()
    graph = bpy.context.evaluated_depsgraph_get()
    layers = []
    for _ in range(8):
        hit, point, normal, i, obj, _ = scene.ray_cast(graph, head, ray, distance=200.)
        if not hit:
            break
        face = obj.data.polygons[i]
        slot = obj.material_slots[face.material_index].material if face.material_index < len(obj.material_slots) else None
        layers.append({"component": component(obj), "role": str(obj.get("role", "")),
                       "point_m": [round(x, 5) for x in point], "slot": slot.name if slot else None})
        head = point + ray * .001
    return layers


def issued_camera(scene, config):
    if "archive" not in config:
        key = config["key"]
        return camera(scene, key, shotlist()[key])
    source = STAGE.parent / "全校高精度白模" / config["archive"] / "model.blend"
    name = config["camera_name"]
    with bpy.data.libraries.load(str(source), link=False) as (available, selected):
        if name not in available.objects:
            name = next((obj for obj in available.objects
                         if obj.lower() in {"exterior", "outside", "exterior_slant", "south", "north", "west"}
                         and obj in available.cameras), None)
            if not name:
                raise ValueError(f"找不到锁定的原建筑机位。{source}")
        selected.objects = [name]
    frame = selected.objects[0]
    assert frame.type == "CAMERA"
    scene.collection.objects.link(frame)
    return frame


def setup(scene, code, config, width):
    frame = issued_camera(scene, config)
    obstructions_note = "同原保存相机。此试样仅含目标签名单栋与相同日景世界，片区树木、街景、邻楼均交由原总装显示。"
    director.sky17.install(scene)
    director.import_groups(scene, director.SKY, [director.GROUP], world=True)
    director.sky17.exposure(scene)
    if config["inner"]:
        scene[director.indoor17.CAMERA_SWITCH] = 1
        indoor = director.indoor17.apply(scene, [code])
    else:
        pending = [scene.view_layers[0].layer_collection]
        inner = []
        while pending:
            layer = pending.pop()
            if layer.name == "Interior_" + code:
                inner.append(layer)
            pending.extend(layer.children)
        if len(inner) != 1:
            raise RuntimeError("未找到原室内分组")
        inner[0].exclude = True
        indoor = None
    director.sky17.look(scene, 0, .139)
    scene.camera = frame
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.cycles.samples = 7
    scene.cycles.max_bounces = 5
    scene.cycles.transparent_max_bounces = 5
    scene.cycles.transmission_bounces = 4
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.sample_clamp_indirect = 7.
    scene.render.use_persistent_data = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False
    scene.view_layers[0].update()
    camera_state = {"name": frame.name, "eye": list(frame.matrix_world.translation), "lens": frame.data.lens,
                    "matrix_world": [list(row) for row in frame.matrix_world], "sensor_width": frame.data.sensor_width,
                    "shift": [frame.data.shift_x, frame.data.shift_y]}
    return camera_state, indoor, obstructions_note


def image(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return digest(path)


def inspect(code, width):
    signed = json.loads((LIBRARY / "回读" / (code + ".json")).read_text(encoding="utf-8"))
    original = LIBRARY / (code + ".blend")
    source_sha = digest(original)
    assert signed["library_sha256"] == source_sha
    config = VIEWS[code]
    view = config["key"]
    SHOT.mkdir(exist_ok=True)
    op = {"source_sha256": source_sha, "patch_sha256": digest(HERE / "finish_review17.py"),
          "glazing_controls_sha256": digest(HERE / "玻璃用途.json"), "code": code}
    bpy.ops.wm.open_mainfile(filepath=str(original), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    b, slots = invariants(s, code)
    state, indoor, note = setup(s, code, config, width)
    op.update(camera=state, indoor=indoor, scope=note)
    op["entry_ray_before"] = front_ray(s, s.camera, config["entrance_xy"])
    before = SHOT / f"{view}-原槽.png"
    after = SHOT / f"{view}-订正.png"
    op["before_image_sha256"] = image(s, before)
    changed = apply(s, code)
    stable = apply(s, code)
    a, slots_after = invariants(s, code)
    assert b == a and stable == changed and changed["passed"]
    assert len(slots) == len(slots_after)
    assert all(o[:2] == n[:2] for o, n in zip(slots, slots_after, strict=True))
    print(code, "face slots", changed["patched_slots"], "stable", b, flush=True)
    scratch = SHOT / f"{view}-局部回读.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(scratch), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    r, slots_reloaded = invariants(s, code)
    assert r == a and slots_reloaded == slots_after
    assert review(s, code) == changed
    assert [list(row) for row in s.camera.matrix_world] == state["matrix_world"]
    op["entry_ray_reopened"] = front_ray(s, s.camera, config["entrance_xy"])
    op["after_image_sha256"] = image(s, after)
    op["geometry_and_assignments"] = r
    op["patch_reopened"] = changed
    op["unchanged_other_slots"] = len(slots) - sum(o != n for o, n in zip(slots, slots_after, strict=True))
    op["passed"] = before.is_file() and after.is_file() and digest(original) == source_sha
    (SHOT / f"{view}-回读.json").write_text(json.dumps(op, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    scratch.unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--code", required=True, choices=sorted(VIEWS))
    cli.add_argument("--width", type=int, default=560)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    inspect(args.code, args.width)
