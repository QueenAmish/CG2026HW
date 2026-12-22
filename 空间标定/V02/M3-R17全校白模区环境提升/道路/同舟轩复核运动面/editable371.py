"""Edit only the two native 371 path pieces before packing an exterior library."""

from collections import Counter
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit371 as base
from finish371 import END, NOTCH, ROOT, START

PART = "SYSU-SC-DRAFT-PART-000274"
REV = "R171-371-NATIVE-WALK-R01"
KEY = "r171_371_native_walk"
BACKUP = "r171_371_native_walk_original_mesh"
BACKUP_SLOT = "r171_371_native_walk_original_slot"
BACKUP_MATERIAL = "r171_371_native_walk_original_material"
MATKEY = "r171_371_native_walk_finish"
TARGETS = ("west-walk", "west-walk-joints")
STONE = "R17 同舟轩 · 继承松园湖水洗石"
JOINT = "R17 路水 · 板缝与承托 · 49e860a3d"


def target_objects(scene):
    picked = {cid: [obj for obj in scene.objects if obj.type == "MESH" and obj.get("part_id") == PART
                    and obj.get("component_id") == cid] for cid in TARGETS}
    if any(len(found) != 1 for found in picked.values()):
        raise ValueError("Use the local editable 000274 exterior before packing")
    objects = {key: found[0] for key, found in picked.items()}
    if any(obj.library or obj.data.library or obj.modifiers or len(obj.material_slots) != 1 for obj in objects.values()):
        raise ValueError("The two path meshes must be local and unmodified")
    return objects


def donors():
    group, joint = bpy.data.node_groups.get(STONE), bpy.data.materials.get(JOINT)
    if group is None or joint is None:
        with bpy.data.libraries.load(str(base.SOURCE), link=False) as (available, selected):
            if group is None:
                if STONE not in available.node_groups:
                    raise ValueError("Missing the signed same-site exposed-aggregate group")
                selected.node_groups = [STONE]
            if joint is None:
                if JOINT not in available.materials:
                    raise ValueError("Missing the signed adjacent bedding and joint finish")
                selected.materials = [JOINT]
        if group is None:
            group = selected.node_groups[0]
        if joint is None:
            joint = selected.materials[0]
    aggregate = next((m for m in bpy.data.materials if m.get(MATKEY) == REV), None)
    if aggregate is None:
        aggregate = bpy.data.materials.new("371 西引道 · 松园湖水洗石")
        aggregate.diffuse_color = (.38, .32, .24, 1.)
        aggregate.use_nodes = True
        graph = aggregate.node_tree
        graph.nodes.clear()
        donor = graph.nodes.new("ShaderNodeGroup")
        donor.node_tree = group
        donor.label = "保留松园湖原颗粒投影和使用状态"
        result = graph.nodes.new("ShaderNodeOutputMaterial")
        result.location.x = 265.
        graph.links.new(donor.outputs["Surface"], result.inputs["Surface"])
        aggregate[MATKEY] = REV
        aggregate["source_material"] = group.get("source_material", STONE)
    return dict(zip(TARGETS, (aggregate, joint), strict=True))


def cut_tool(scene):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=64,
                          radius1=NOTCH[1], radius2=NOTCH[1], depth=.72)
    mesh = bpy.data.meshes.new("371 disposable boolean tool")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(obj)
    obj.location = (*ROOT, 9.36)
    obj.hide_render = True
    return obj


def ray(obj, point):
    result = base.ray(obj, *point)
    return result[0] if result else None


def path_centres(obj):
    delta = Vector(END) - Vector(START)
    rows = []
    for index in range(31):
        distance = .45 + (delta.length - .9) * index / 30.
        xy = tuple(Vector(START) + delta.normalized() * distance)
        if (z := ray(obj, xy)) is not None:
            rows.append([*xy, z])
    return rows


def bake(scene, obj, cut, finish):
    modifier = obj.modifiers.new("371 precise open edge", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cut
    try:
        scene.view_layers[0].update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), preserve_all_data_layers=True,
                                              depsgraph=depsgraph)
    finally:
        obj.modifiers.remove(modifier)
    mesh.name = obj.data.name + " · 371敞边树脚及石作"
    mesh.materials.clear()
    mesh.materials.append(finish)
    for face in mesh.polygons:
        face.material_index = 0
    if mesh.validate():
        raise ValueError(f"Unexpected topology after 371 edit: {obj.name}")
    return mesh


def review(scene):
    try:
        objects = target_objects(scene)
        defects, meshes = [], {}
        for key, obj in objects.items():
            edges = Counter(edge for face in obj.data.polygons for edge in face.edge_keys)
            bad = sum(count != 2 for count in edges.values())
            finish = obj.material_slots[0].material if obj.material_slots else None
            authentic = (finish is not None and (finish.get(MATKEY) == REV if key == TARGETS[0]
                                                  else finish.name.startswith(JOINT)))
            data = {"faces": len(obj.data.polygons), "vertices": len(obj.data.vertices), "open_edges": bad,
                    "archived_source": obj.get(BACKUP) is not None, "new_finish": None if finish is None else finish.name,
                    "root_axis_hit": ray(obj, ROOT)}
            meshes[key] = data
            if bad or not authentic or data["root_axis_hit"] is not None or obj.get(KEY) != REV or not data["archived_source"]:
                defects.append((key, data))
        obj = objects[TARGETS[0]]
        expected = list(obj.get("r171_371_native_axis_xyz", ()))
        deltas = []
        for x, y, z in zip(expected[::3], expected[1::3], expected[2::3], strict=True):
            actual = ray(obj, (x, y))
            if actual is None:
                defects.append(("lost native passage", x, y, z))
            else:
                deltas.append(abs(actual - z))
        if len(deltas) < 26 or max(deltas) > .004:
            defects.append(("native axis match", len(deltas), max(deltas, default=0.)))
        return {"passed": not defects, "revision": REV, "objects": meshes, "root_open_radius_m": NOTCH[1],
                "unaltered_native_axis_points": len(deltas), "max_native_axis_error_m": max(deltas, default=0.),
                "exceptions": defects}
    except (AttributeError, ValueError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    try:
        objects = target_objects(scene)
        if all(obj.get(KEY) == REV for obj in objects.values()):
            return {"changed": 0, **review(scene)}
        if any(obj.get(KEY) for obj in objects.values()):
            raise ValueError("Archive or restore the incomplete prior edit first")
        if ray(objects[TARGETS[0]], ROOT) is None:
            raise ValueError("No measured native surface requires trimming at the stored root")
        control = path_centres(objects[TARGETS[0]])
        finishes = donors()
        cut = cut_tool(scene)
        source_mesh = cut.data
        try:
            new_meshes = {key: bake(scene, obj, cut, finishes[key]) for key, obj in objects.items()}
        finally:
            bpy.data.objects.remove(cut, do_unlink=True)
            bpy.data.meshes.remove(source_mesh)
        for key, obj in objects.items():
            obj[BACKUP] = obj.data
            obj[BACKUP_SLOT] = obj.material_slots[0].link
            obj[BACKUP_MATERIAL] = obj.material_slots[0].material
            obj.data = new_meshes[key]
            obj.material_slots[0].link = "DATA"
            obj[KEY] = REV
        objects[TARGETS[0]]["r171_371_native_axis_xyz"] = [v for xyz in control for v in xyz]
        scene.view_layers[0].update()
        result = review(scene)
        if not result["passed"]:
            rollback(scene)
        return {"changed": 2 if result["passed"] else 0, **result}
    except (AttributeError, ValueError) as error:
        return {"changed": 0, "passed": False, "error": str(error)}


def rollback(scene):
    objects = target_objects(scene)
    count = 0
    for obj in objects.values():
        if obj.get(KEY) == REV and obj.get(BACKUP) is not None:
            obj.data = obj[BACKUP]
            obj.material_slots[0].link = obj[BACKUP_SLOT]
            obj.material_slots[0].material = obj[BACKUP_MATERIAL]
            del obj[BACKUP]
            del obj[BACKUP_SLOT]
            del obj[BACKUP_MATERIAL]
            del obj[KEY]
            if "r171_371_native_axis_xyz" in obj:
                del obj["r171_371_native_axis_xyz"]
            count += 1
    scene.view_layers[0].update()
    return {"passed": not any(obj.get(KEY) for obj in objects.values()), "restored": count}
