"""逐次从单栋已签库生成、再独立打开室内照明静态复验场景。"""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
BUILDINGS = HERE.parent
sys.path[:0] = [str(HERE), str(BUILDINGS)]
import indoor17
from fabric17 import local_objects, signature
from 抽查建筑材质 import LIBRARY_CAMERAS, view


OUTPUT = HERE / "复验"
PACKED = HERE.parents[1] / "装配" / "实网格"
FIXED = {
    "library_front": ("000288", ("porch-west",), "entry_west"),
    "library_electronic": ("000288", ("L1-E-READ",), None),
    "scholar_room": ("000288", ("L1-SCH-W", "L1-SCH-E"), "scholar_east"),
    "teaching_1308": ("000291", ("L3_308",), "1308"),
    "wu_portico": ("000011", ("porch-east",), "wuzhan_east"),
    "museum_entrance": ("000271", ("L1-FOYER", "L1-ELEPHANTS", "L2-GALLERY"), "museum_gallery"),
    "swasey_hall": ("000129", ("l1-hall",), "swasey_stage"),
    "fengsheng_a101": ("000037", ("A1-101",), "fengsheng_a101"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def library_indoor_camera():
    pose = read(LIBRARY_CAMERAS)["reading_panorama_west"]
    return Vector(pose["eye"]), Vector(pose["look"]), pose["lens"], None, True


def camera_for(scene, label, code, old_view):
    eye, target, lens, ortho, inside = view(code, old_view) if old_view else library_indoor_camera()
    spec = bpy.data.cameras.new(f"室内照明复核 · {label}")
    spec.lens = lens
    if ortho:
        spec.type = "ORTHO"
        spec.ortho_scale = ortho
    cam = bpy.data.objects.new(spec.name, spec)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return {"eye": list(eye), "target": list(target), "lens": lens, "inside": inside}


def evaluate_timing(scene):
    initial = scene[indoor17.TIMING]
    data = {}
    for stage in (0, 1, 2):
        scene[indoor17.TIMING] = stage
        scene.update_tag()
        scene.frame_set(scene.frame_current)
        bpy.context.view_layer.update()
        report = indoor17.review(scene)
        lamps = [obj for obj in scene.objects if obj.type == "LIGHT" and obj.get(indoor17.MARK) == indoor17.REVISION]
        evaluation = bpy.context.evaluated_depsgraph_get()
        actual = [round(light.data.evaluated_get(evaluation).energy, 5) for light in lamps]
        data[str(stage)] = {**report, "lights_on": sum(value > .005 for value in actual), "watts_sum": round(sum(actual), 4)}
    scene[indoor17.TIMING] = initial
    scene.update_tag()
    bpy.context.view_layer.update()
    return data


def original_signature(code, packed):
    groups = ("R17_Out_", "R17_In_") if packed else ("Exterior_", "Interior_")
    return signature([obj for name in groups
                      for obj in local_objects(bpy.data.collections[name + code])])


def limit_preview_geometry(scene, proof):
    if not proof["camera"]["inside"] or proof["code"] == "000288":
        return 0
    eye = Vector(proof["camera"]["eye"])
    target = Vector(proof["camera"]["target"])
    center = (eye + target) * .5
    extent = (14.4, 14.4, 7.)
    managed = {obj.get("source_component_id") for obj in scene.objects if obj.get(indoor17.MARK) == indoor17.REVISION}
    omitted = 0
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render or obj.get("component_id") in managed:
            continue
        corners = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
        if any(max(v[i] for v in corners) < center[i] - extent[i] or min(v[i] for v in corners) > center[i] + extent[i]
               for i in range(3)):
            obj.hide_render = True
            omitted += 1
    bpy.context.view_layer.update()
    return omitted


def load_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    return bpy.context.scene


def build(label, packed=False):
    code, rooms, old_view = FIXED[label]
    source = (PACKED if packed else BUILDINGS / "材质库") / f"{code}.blend"
    signed = read(BUILDINGS / "材质库" / "回读" / f"{code}.json")["library_sha256"]
    source_sha = digest(source)
    mapped = indoor17.packed_lookup(code) if packed else None
    if (not packed and source_sha != signed) or (packed and (mapped is None or mapped.get("source_sha") != signed)):
        raise ValueError(f"源库指纹不符 {code}")
    scene = load_scene(source)
    if packed and scene.get("source") != signed:
        raise ValueError(f"展示合批缓存指向其他母件 {code}")
    original = original_signature(code, packed)
    pose = camera_for(scene, label, code, old_view)
    scene[indoor17.ROOM_FILTER] = ",".join(rooms)
    scene[indoor17.TIMING] = 0
    applied = indoor17.apply(scene, [code])
    first = {x.name for x in scene.objects if x.get(indoor17.MARK) == indoor17.REVISION}
    repeated = indoor17.apply(scene, [code])
    second = {x.name for x in scene.objects if x.get(indoor17.MARK) == indoor17.REVISION}
    path = OUTPUT / (label + "_合批" if packed else label) / "室内照明独立样本.blend"
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
    scene = load_scene(path)
    control = evaluate_timing(scene)
    valid = (bool(first) and applied["passed"] and repeated == applied and first == second and
             original_signature(code, packed) == original and digest(source) == source_sha and
             (not packed or applied["parts"][code]["anchor_modes"].get("packed_face", 0) > 0) and
             all(result["passed"] for result in control.values()))
    result = {"passed": valid, "code": code, "packed": packed, "source_sha256": signed, "source_input_sha256": source_sha,
              "saved_sha256": digest(path), "camera": pose,
              "apply": applied, "script_autorun": bpy.context.preferences.filepaths.use_scripts_auto_execute,
              "three_states_reopened": control, "building_geometry_and_slot_before_after": original}
    write(path.parent / "独立回读.json", result)
    print(f"{label} {code} {applied['lights']} 盏，独立时段回读 {valid}", flush=True)
    if not valid:
        raise RuntimeError(f"室内照明独立回读须复查 {label}")


def preview(label, stage, packed=False):
    path = OUTPUT / (label + "_合批" if packed else label) / "室内照明独立样本.blend"
    proof = read(path.parent / "独立回读.json")
    if not proof["passed"] or digest(path) != proof["saved_sha256"]:
        raise ValueError(f"静态小样需要通过的独立样本 {label}")
    scene = load_scene(path)
    scene[indoor17.TIMING] = stage
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    # Controlled sky for a one-building check. There are no additional lights in the interior.
    scene.world = bpy.data.worlds.new("室内复验临时天光")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    tint, strength = (((.58, .64, .72, 1.), .68), ((.36, .41, .52, 1.), .20), ((.24, .28, .39, 1.), .07))[stage]
    bg.inputs["Color"].default_value = tint
    bg.inputs["Strength"].default_value = strength
    hidden = limit_preview_geometry(scene, proof)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 760
    scene.render.resolution_y = 545
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.image_settings.file_format = "PNG"
    if proof["camera"]["inside"]:
        scene.view_settings.exposure = .70 if label == "library_electronic" else .48
    names = ("日间", "傍晚", "夜晚")
    output = path.parent / f"{names[stage]}.png"
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    write(path.parent / f"{names[stage]}.json", {"saved_sha256": proof["saved_sha256"], "preview_sha256": digest(output),
                                                  "phase": stage, "camera": proof["camera"], "out_of_preview_meshes": hidden,
                                                  "source_lighting": indoor17.review(scene)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=tuple(FIXED))
    parser.add_argument("--phase", type=int, choices=(0, 1, 2))
    parser.add_argument("--packed", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.phase is None:
        build(args.label, args.packed)
    else:
        preview(args.label, args.phase, args.packed)


if __name__ == "__main__":
    main()
