"""Reopen the R16 entrance test fixture and measure its original stair soles and approach grades."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from building_r16 import apply_entry_support, entry_mesh, ground_component, Surface
from verify_building_r16 import digest, load, open_scene, write


SCRATCH = HERE / "取证暂存"
FIXTURE = SCRATCH / "四栋白模独立保存复验.blend"
NATIVE = SCRATCH / "011入口实射母地.npz"
AFTER = SCRATCH / "011入口修后独立保存.blend"
PART = "SYSU-SC-DRAFT-PART-000011"
CAMERAS = {
    "东入口": ((107.8, 458.5, 8.93), (100.5, 464.0, 7.65), 32.),
    "西入口": ((64.2, 474.2, 8.96), (70.8, 469.1, 7.72), 34.),
}
COLORS = {"main": (.57,.57,.57,1), "sky": (.58,.60,.63,1)}


def fixture_terrain(scene, data, style):
    key = "R16/SITE/NATIVE"
    mesh, _ = entry_mesh(key, {"triangles": data})
    ground = bpy.data.objects.new(key, mesh)
    scene.collection.objects.link(ground)
    ground["component_id"] = key
    mesh.materials.append(style)
    bpy.context.view_layer.update()
    return ground


def z_down(tree, xy):
    hit, key = tree.ray((float(xy[0]), float(xy[1]), 22.), (0,0,-1), 30.)
    return (float(hit.z), key) if hit is not None else (None, None)


def measure(scene, origin, axes):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    supported = Surface([o for o in scene.objects if ground_component(o)], graph)
    source = load(HERE / "011入口承托几何与断面.json")["repair"]
    result = {}
    for code, route in source.items():
        cfg = route["local_domain"]
        stair = next(o for o in scene.objects if o.get("part_id") == PART and o.get("component_id") == route["stairs"])
        stair_body = Surface([stair], graph)
        u0, u1 = cfg["walk"]
        vlo, vhi = sorted((cfg["rear"], cfg["toe"]))
        ux, vy = np.meshgrid(np.arange(u0 + .07, u1 - .07, .155), np.arange(vlo + .07, vhi - .07, .155))
        xy = np.column_stack((ux.ravel(), vy.ravel())) @ axes + origin
        bottom_rows = []
        for point in xy:
            base, key = z_down(supported, point)
            sole, _ = stair_body.ray((*point, 3.), (0,0,1), 15.)
            crown, _ = z_down(stair_body, point)
            if sole is None or crown is None:
                continue
            bottom_rows.append({"xy_m":point.tolist(), "surface_z_m":base, "stairs_soffit_z_m":sole.z,
                                "stairs_tread_z_m":crown, "surface_owner":key,
                                "sole_gap_m":None if base is None else max(sole.z - base, 0.),
                                "tread_buried_m":None if base is None else max(base - crown, 0.)})
        toe_points = []
        for ref in route["verified_station_samples"]:
            z, key = z_down(supported, ref["xy_m"])
            toe_points.append({"station":ref["station"], "xy_m":ref["xy_m"], "actual_z_m":z, "owner":key,
                               "original_walk_z_m":ref["authored_route_z"]})
        v_list = np.arange(abs(cfg["join"] - cfg["toe"]) + .045, -.025, -.13)
        slopes, misses = [], 0
        for shift in (-.85, 0., .85):
            uv = np.column_stack((np.repeat((u0 + u1) * .5 + shift, len(v_list)),
                                  cfg["toe"] + v_list * cfg["outward"]))
            surface = [z_down(supported, p)[0] for p in uv @ axes + origin]
            misses += sum(z is None for z in surface)
            slopes.extend(abs(a - b) / .13 for a, b in zip(surface, surface[1:]) if a is not None and b is not None)
        gap = max(bottom_rows, key=lambda x: x["sole_gap_m"] or 0., default={})
        buried = max(bottom_rows, key=lambda x: x["tread_buried_m"] or 0., default={})
        result[code] = {"direct_stair_sole_samples": len(bottom_rows),
                        "missing_stair_underlay": sum(r["surface_z_m"] is None for r in bottom_rows),
                        "maximum_stair_sole_gap":gap, "maximum_tread_occlusion":buried,
                        "underlay_points_with_sole_gap_over_30mm":sum((r["sole_gap_m"] or 0.) > .03 for r in bottom_rows),
                        "underlay_points_above_tread_over_30mm":sum((r["tread_buried_m"] or 0.) > .03 for r in bottom_rows),
                        "approach_route_sample_failures":misses, "approach_three_trace_max_slope_ratio":max(slopes,default=None),
                        "individual_section_stations":toe_points}
    return result


def render(scene, stage):
    outputs = HERE / "白模近景"
    outputs.mkdir(exist_ok=True)
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 900, 570
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("独立白模背景")
    scene.world.use_nodes = True
    node = scene.world.node_tree.nodes["Background"]
    node.inputs["Color"].default_value = COLORS["sky"]
    node.inputs["Strength"].default_value = .55
    sun = bpy.data.lights.new("独立白模斜光", "SUN")
    sun.energy = 2.
    sun.angle = .16
    light = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(light)
    light.rotation_euler = (.36, -.54, -.46)
    camera_data = bpy.data.cameras.new("独立白模局部相机")
    obj = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(obj)
    scene.camera = obj
    for other in scene.objects:
        if other.type == "MESH" and other.get("part_id") not in {None, PART}:
            other.hide_render = True
    for label,(eye,target,lens) in CAMERAS.items():
        obj.location = eye
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = lens
        camera_data.clip_start = .04
        scene.render.filepath = str(outputs / f"011_{label}_{stage}.png")
        bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    with np.load(NATIVE) as data:
        origin, axes = data["origin"], data["axes"]
        if args.scene:
            before = digest(args.scene)
            result = measure(open_scene(args.scene), origin, axes)
            assert digest(args.scene) == before
            write(HERE / "011现场入口保存复验.json", {"candidate_sha256":before,"route":result})
            return
        original = open_scene(FIXTURE)
        style = bpy.data.materials.new("白模原母地")
        style.diffuse_color = COLORS["main"]
        old = fixture_terrain(original, data["prior"], style)
        before = measure(original, origin, axes)
        if args.render:
            render(original, "修前")
            original = open_scene(FIXTURE)
            style = bpy.data.materials.new("白模原母地")
            style.diffuse_color = COLORS["main"]
        else:
            bpy.data.objects.remove(old, do_unlink=True)
        fixture_terrain(original, data["cut"], style)
    first = apply_entry_support(original)
    again = apply_entry_support(original)
    assert all(not r["placed_now"] for r in again.values())
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(AFTER), compress=True,relative_remap=False)
    pin = digest(AFTER)
    reopened = open_scene(AFTER)
    results = measure(reopened, origin, axes)
    for key, measured in results.items():
        print(key, "soffit samples", measured["direct_stair_sole_samples"], "gap over .03", measured["underlay_points_with_sole_gap_over_30mm"],
              "tread coverage over .03", measured["underlay_points_above_tread_over_30mm"],
              "approach slope", measured["approach_three_trace_max_slope_ratio"], flush=True)
    write(HERE / "011入口独立保存复验.json", {"saved_scene_sha256":pin,"assembly":first,"before":before,"after":results,
                                           "verification_poses":CAMERAS})
    if args.render:
        render(reopened, "修后")


if __name__ == "__main__":
    main()
