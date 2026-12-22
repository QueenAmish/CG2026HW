"""在 Blender 后台构建怀士堂北门补件小库，重开检查原网格、接点与同机位。"""

import argparse
import array
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from supplement129 import (BEAM_FRONT, GROUP, PARENT, BuildingAxes, apply, component_map, hit, local_tree)


R09 = HERE.parents[1] / "M3-核心区步行接合R09"
SOURCE = R09 / "建筑库" / "000129.blend"
OUTPUT = HERE / "怀士堂北门构造"


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def original_signature(collection):
    digest = hashlib.sha256()
    child_names = sorted(c.name for c in collection.children if c.name != GROUP)
    digest.update(json.dumps(child_names, ensure_ascii=False).encode())
    for cid, obj in sorted(component_map(collection).items()):
        if cid.startswith("R17-000129-N-"):
            continue
        data = [obj.name, obj.data.name, [list(row) for row in obj.matrix_world],
                [(key, str(obj[key])) for key in sorted(obj.keys())],
                [(ms.link, ms.material.name if ms.material else None) for ms in obj.material_slots]]
        digest.update(json.dumps(data, ensure_ascii=False).encode())
        for source, key, count, field in ((obj.data.vertices, "co", 3, "f"),
                                          (obj.data.edges, "vertices", 2, "i"),
                                          (obj.data.loops, "vertex_index", 1, "i"),
                                          (obj.data.polygons, "loop_total", 1, "i"),
                                          (obj.data.polygons, "material_index", 1, "i")):
            buffer = array.array(field, [0]) * (len(source) * count)
            source.foreach_get(key, buffer)
            digest.update(buffer.tobytes())
    return digest.hexdigest()


def mesh_rows(group):
    checks = []
    for obj in sorted(group.objects, key=lambda item: item.name):
        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            checks.append({
                "component_id": obj["component_id"],
                "faces": len(bm.faces),
                "closed": all(edge.is_manifold for edge in bm.edges),
                "volume_m3": round(bm.calc_volume(signed=True), 6),
            })
        finally:
            bm.free()
    return checks


def read_contacts(exterior, group):
    axes = BuildingAxes()
    old = component_map(exterior)
    new = component_map(group)
    roof = local_tree(axes, old["roof-portico"])
    beam = local_tree(axes, new["R17-000129-N-PORTICO-BEAM"])
    columns = local_tree(axes, old["portico-columns"])
    values = []

    def overlap(label, x, y, target, host_top, start_z, direction=(0, 0, -1)):
        top = hit(target, (x, y, start_z), direction)
        if top is None or host_top is None:
            raise ValueError(f"未命中接点 {label} {(x, y, start_z)}")
        delta = top.z - host_top.z
        values.append({"contact": label, "sample_local": [x, y], "overlap_m": round(delta, 5)})

    for x in (-4.10, -1.90, 0.0, 1.90, 4.10):
        for y in (-0.391, 0.13, BEAM_FRONT - 0.026):
            underside = hit(roof, (x, y, 26.33), (0, 0, 1))
            overlap("beam_into_eave", x, y, beam, underside, 27.64)
    for polarity, side in ((-1, "W"), (1, "E")):
        x = polarity * 1.90
        cap = local_tree(axes, new[f"R17-000129-N-PORTICO-CAP-{side}"])
        for y in (-0.44, -0.17, 0.10):
            seat = hit(cap, (x, y, 25.40), (0, 0, 1))
            overlap(f"shaft_into_cap_{side}", x, y, columns, seat, 26.49)
            lower = hit(beam, (x, y + 0.045, 26.25), (0, 0, 1))
            overlap(f"cap_into_beam_{side}", x, y + 0.045, cap, lower, 26.57)

        wing = local_tree(axes, new[f"R17-000129-N-TOWER-WALL-CAP-{side}"])
        wall = local_tree(axes, old[f"tower-{side.lower()}-inner"])
        for y, z in ((-0.28, 26.08), (-0.16, 26.18), (-0.065, 26.22)):
            support = hit(wall, (polarity * 3.4, y, z), (polarity, 0, 0))
            outer = hit(wing, (polarity * 4.3, y, z), (-polarity, 0, 0))
            if support is None or outer is None:
                raise ValueError(f"靠墙半托座未命中 {side} {y}")
            values.append({"contact": f"wall_cap_into_return_{side}", "sample_local": [y, z],
                           "overlap_m": round(polarity * (outer.x - support.x), 5)})

        relief = local_tree(axes, new[f"R17-000129-N-GABLE-RING-{side}"])
        front_wall = local_tree(axes, old[f"north-tower-{side.lower()}"])
        for dx, z in ((0.06, 29.37), (-0.14, 29.38), (0.24, 31.325), (1.28, 29.82)):
            test_x = 7.15 * polarity + dx
            wall_front = hit(front_wall, (test_x, 0.2, z), (0, -1, 0))
            # Test the real added front face and the baked back plane separately. The wall fills the gap behind it.
            new_front = hit(relief, (test_x, 0.21, z), (0, -1, 0))
            if wall_front is None or new_front is None:
                raise ValueError(f"塔券未命中 {side} {(dx, z)}")
            values.append({"contact": f"ring_into_brick_wall_{side}", "sample_local": [test_x, z],
                           "overlap_m": round(wall_front.y + 0.018, 5),
                           "front_projection_m": round(new_front.y - wall_front.y, 5)})
    return values


def stage_views(scene):
    axes = BuildingAxes()
    light_collection = bpy.data.collections.new("R17 · 仅北门比较相机与灯光")
    scene.collection.children.link(light_collection)
    for name, point, target, size in (
        ("north", (0, 37, 26.95), (0, 0.06, 26.95), 18.65),
        ("porch", (7.0, 14.2, 24.3), (0.15, 0.20, 26.03), 9.70),
    ):
        data = bpy.data.cameras.new(name)
        data.type = "ORTHO"
        data.ortho_scale = size
        camera = bpy.data.objects.new(name, data)
        light_collection.objects.link(camera)
        camera.location = axes.world(point)
        camera.rotation_euler = (axes.world(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = camera
    for name, point, power, size in (("key", (-11, 18, 35), 4200, 14.0),
                                     ("fill", (9, 9, 31), 2100, 10.0)):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = size
        obj = bpy.data.objects.new(name, data)
        light_collection.objects.link(obj)
        obj.location = axes.world(point)
        obj.rotation_euler = (axes.world((0, 0, 26.0)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("R17 北门中性天光")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.38, .38, .38, 1.0)
    background.inputs["Strength"].default_value = .57
    material = bpy.data.materials.new("R17 北门中性诊断")
    material.diffuse_color = (.65, .65, .65, 1.0)
    material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = material.diffuse_color
    material.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = .83
    scene.view_layers[0].material_override = material
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 6
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    scene.render.resolution_x = 900
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3


def render_views(scene):
    group = bpy.data.collections[GROUP]
    images = []
    for camera in ("north", "porch"):
        scene.camera = bpy.data.objects[camera]
        for stage in ("before", "after"):
            group.hide_render = stage == "before"
            relative = f"{camera}_{stage}.png"
            scene.render.filepath = str(OUTPUT / relative)
            bpy.ops.render.render(write_still=True)
            images.append(relative)
    group.hide_render = False
    return images


def main():
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--draw", action="store_true", help="小库 CPU 诊断出图")
    args = options.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source_hash = sha256(SOURCE)
    expected = json.loads((R09 / "建筑库指纹.json").read_text(encoding="utf-8"))["建筑库/000129.blend"]
    if source_hash != expected:
        raise ValueError("R09 000129 母件指纹不符")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(SOURCE), link=False) as (_, dst):
        dst.collections = [PARENT]
    exterior = dst.collections[0]
    scene = bpy.context.scene
    scene.collection.children.link(exterior)
    bpy.context.view_layer.update()
    before = original_signature(exterior)
    group = apply(scene)
    if args.draw:
        stage_views(scene)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    trial = OUTPUT / "怀士堂北门_独立试件.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(trial), compress=True)
    patch = OUTPUT / "怀士堂北门_补件.blend"
    bpy.data.libraries.write(str(patch), {group}, compress=True, fake_user=True)

    bpy.ops.wm.open_mainfile(filepath=str(trial), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    exterior = bpy.data.collections[PARENT]
    group = bpy.data.collections[GROUP]
    after = original_signature(exterior)
    meshes = mesh_rows(group)
    contacts = read_contacts(exterior, group)
    unchanged = source_hash == sha256(SOURCE) and before == after
    passes = (unchanged and len(meshes) == 7 and all(m["closed"] and m["volume_m3"] > 0 for m in meshes)
              and all(c["overlap_m"] >= 0.006 for c in contacts)
              and all(c.get("front_projection_m", .1) >= 0.015 for c in contacts))
    report = {"passed": passes, "status": "独立试件保存回读", "source_sha256": source_hash,
              "original_geometry_before": before, "original_geometry_after": after,
              "trial_sha256": sha256(trial), "patch_sha256": sha256(patch), "source_unchanged": unchanged,
              "geometry": meshes, "contacts": contacts, "views": []}
    if args.draw and passes:
        report["views"] = render_views(scene)
    (OUTPUT / "保存回读.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not passes:
        raise RuntimeError("怀士堂接点或保存网格核验未通过")


if __name__ == "__main__":
    main()
