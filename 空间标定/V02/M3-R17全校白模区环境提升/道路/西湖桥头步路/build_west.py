"""Write the separate white and material libraries from the signed bridge and grade."""

from hashlib import file_digest
import json
from math import sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import westwalk171 as walkway

STAGE = HERE.parents[1]
WORK = HERE / "工作"
SOURCE = STAGE / "工作/精修/两湖与校道.blend"
INDEX = STAGE / "工作/精修/显示计算/西湖园林周边地表.json"
PACKED = STAGE / "实景精修/装配/实网格"
LOCAL = WORK / "桥头实网局部复核.blend"
GEOMETRY = WORK / "桥头按实网三角生成.json"


def start(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def append_sources(scene):
    data = start(INDEX)
    if sha(SOURCE) != data["source"]:
        raise ValueError("The approved two-lakes grade has changed. Repeat the projection before authoring.")
    names = {record[1] for idx, record in enumerate(data["objects"]) if 6 <= idx <= 25 and idx != 12}
    with bpy.data.libraries.load(str(SOURCE), link=False) as (available, chosen):
        chosen.objects = sorted(names & set(available.objects))
    environment = bpy.data.collections.new("West Lake 609 · selected real source meshes")
    scene.collection.children.link(environment)
    for obj in chosen.objects:
        environment.objects.link(obj)
    buildings = []
    for code in ("000218", "000267"):
        group_name = f"R17_Out_{code}"
        with bpy.data.libraries.load(str(PACKED / f"{code}.blend"), link=False) as (available, chosen):
            if group_name not in available.collections:
                raise ValueError(f"Exterior missing: {group_name}")
            chosen.collections = [group_name]
        group = chosen.collections[0]
        scene.collection.children.link(group)
        buildings.extend(obj for obj in group.all_objects if obj.type == "MESH")
    scene.view_layers[0].update()
    return buildings


def check_clearance(buildings, rows):
    problems, count = [], 0
    for key, x, y, level, supporting_id, material in rows:
        count += 1
        for obj in buildings:
            point, face = walkway.ray(obj, (x, y), z=level + 2.18)
            if point is not None and point > level + .085:
                problems.append((key, x, y, point, walkway.cid(obj), face))
    if problems:
        raise ValueError(f"The path reaches an existing building: {problems[:10]}")
    return count


def mesh_obj(collection, key, info, materials, tallies):
    is_joint = key.endswith("/BED")
    north = key.startswith(walkway.NORTH)
    label = ("东北短接" if north else "西南站坪") + (" · 托底和灰缝" if is_joint else " · 旧式乱拼石板")
    origin = Vector((-456., -369., 13.)) if north else Vector((-473., -399., 13.))
    local = [tuple(row[i] - origin[i] for i in range(3)) for row in info["xyz"]]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(local, [], info["faces"])
    for material in materials:
        mesh.materials.append(material)
    for index, face in zip(info["slots"], mesh.polygons, strict=True):
        face.material_index = index
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if invalid := [e.index for e in bm.edges if not e.is_manifold]:
        raise ValueError(f"Unclosed stone or bed edge {label}: {invalid[:16]}")
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    if mesh.validate():
        raise ValueError(f"Invalid corner geometry in {label}")
    mesh.update()
    if not is_joint:
        wear = mesh.attributes.new("局部使用痕迹", "FLOAT", "FACE")
        values = [.43 + .15 * sin(face.center.x * 1.18 + face.center.y * 1.90) for face in mesh.polygons]
        wear.data.foreach_set("value", values)
    obj = bpy.data.objects.new("西湖石桥 · " + label, mesh)
    collection.objects.link(obj)
    obj.location = origin
    obj["component_id"] = key
    obj["geometry_revision"] = walkway.REVISION
    obj["entity_id"] = "SYSU-SC-DISPLAY-WEST-LAKE"
    obj["part_id"] = "SYSU-SC-DISPLAY-WESTLAKE-APPROACH"
    obj["r171_evidence_state"] = "photo_estimated" if north else "inferred"
    obj["r171_input"] = [walkway.BODY, walkway.TILE]
    obj["r171_flagstone_count"] = tallies if not is_joint else 0
    return obj


def mortar():
    material = bpy.data.materials.new("园西湖桥头 · 旧石灰缝与压实垫层")
    material.diffuse_color = (.184, .170, .145, 1.)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .83
    coords = nodes.new("ShaderNodeNewGeometry")
    coarse = nodes.new("ShaderNodeTexNoise")
    coarse.inputs["Scale"].default_value = 11.3
    coarse.inputs["Detail"].default_value = 3.1
    links.new(coords.outputs["Position"], coarse.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.078, .073, .059, 1.)
    ramp.color_ramp.elements[1].color = (.194, .177, .145, 1.)
    links.new(coarse.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    sand = nodes.new("ShaderNodeTexNoise")
    sand.inputs["Scale"].default_value = 380.
    links.new(coords.outputs["Position"], sand.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .29
    bump.inputs["Distance"].default_value = .0028
    links.new(sand.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def export_collection(collection, path):
    bpy.data.libraries.write(str(path), {collection}, compress=True, fake_user=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    buildings = append_sources(scene)
    model = walkway.active_originals(scene)
    geometry = start(GEOMETRY)
    checks = geometry["checks"]
    controls = walkway.verify_inputs(model, checks)
    if controls:
        raise ValueError(f"Bridge/source toe check failed: {controls}")
    clearance = check_clearance(buildings, checks["walk"])
    group = bpy.data.collections.new(walkway.GROUP)
    group["r171_westwalk"] = walkway.REVISION
    scene.collection.children.link(group)
    neutral = bpy.data.materials.new("园西湖桥头 · 中性构造预审")
    neutral.diffuse_color = (.46, .46, .445, 1.)
    for key, part in geometry["parts"].items():
        mesh_obj(group, key + "/BED", part["bed"], [neutral], part["stone_count"])
        mesh_obj(group, key + "/FLAGS", part["stones"], [neutral] * 5, part["stone_count"])
    scene.view_layers[0].update()
    report = walkway.evaluate(scene, checks, model)
    report["adjacent_signed_exterior_clearance_controls"] = clearance
    save(WORK / "桥头白模原件回读.json", report)
    if not report["passed"]:
        raise ValueError(f"White module did not pass: {report['failures'][:18]}")
    export_collection(group, WORK / "西湖桥头实铺白模.blend")
    save(walkway.CONTROL, checks)
    bed_material = mortar()
    bridge_materials = [slot.material for slot in model[walkway.CRAZY_PAVING].material_slots]
    if len(bridge_materials) != 5 or any(material is None for material in bridge_materials):
        raise ValueError("Missing the five matching stone tones already in the bridge")
    for obj in group.objects:
        materials = [bed_material] if walkway.cid(obj).endswith("/BED") else bridge_materials
        for index, material in enumerate(materials):
            obj.data.materials[index] = material
    export_collection(group, walkway.ASSET)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL), compress=True)
    print("WEST_WALK_PASS", clearance, [len(obj.data.polygons) for obj in group.objects], flush=True)


if __name__ == "__main__":
    main()
