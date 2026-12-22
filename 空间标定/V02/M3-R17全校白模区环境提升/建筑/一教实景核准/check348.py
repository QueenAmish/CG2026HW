"""Apply both finish readings to the signed 348, save and read its real mesh back."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit348 import cid, sha, SOURCE
from teaching348 import ARCHIVE, BEARING, CODE, COLUMNS, CONTACT, FINISH, NEUTRAL, PROFILE, RISERS, apply, review


def open_file(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def get_array(elements, key, array_type, n=1):
    values = np.empty(len(elements) * n, dtype=array_type)
    elements.foreach_get(key, values)
    return values.tobytes()


def signature(scene):
    rows = {}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        h = sha256(np.asarray(obj.matrix_world, dtype="float64").tobytes())
        h.update(str([cid(obj),obj.get("part_id"),obj.get("entity_id"),obj.get("geometry_revision"),
                      obj.hide_render,obj.hide_viewport,sorted(c.name for c in obj.users_collection)]).encode("utf8"))
        h.update(get_array(mesh.vertices,"co",np.float32,3))
        h.update(get_array(mesh.loops,"vertex_index",np.int32))
        h.update(get_array(mesh.polygons,"loop_start",np.int32))
        h.update(get_array(mesh.polygons,"loop_total",np.int32))
        h.update(get_array(mesh.polygons,"material_index",np.int32))
        rows[obj.name] = h.hexdigest()
    return rows


def contacts(scene):
    points = {}
    picked = {RISERS, BEARING, COLUMNS, "west_shallow_portico_deep_footing_deck",
              "west_portico_floor_plinths_beneath_all_four_piers"}
    for obj in scene.objects:
        component = cid(obj)
        if component not in picked:
            continue
        xyz = np.asarray([tuple(obj.matrix_world @ Vector(v.co)) for v in obj.data.vertices])
        extrema = [np.argmin(xyz[:, 0]), np.argmax(xyz[:, 1]), np.argmax(xyz[:, 2])]
        points[component] = {"controls_egm2008_m": xyz[extrema].round(8).tolist(),
                             "z_range_egm2008_m": [round(float(xyz[:, 2].min()), 8), round(float(xyz[:, 2].max()), 8)],
                             "marker": obj.get(CONTACT)}
    return points


def material_locations(scene):
    return {(obj.name,i): (slot.link,slot.material.name if slot.material else None)
            for obj in scene.objects if obj.type == "MESH" for i,slot in enumerate(obj.material_slots)}


def aggregate(rows):
    return sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode("utf8")).hexdigest()


def main():
    scene = open_file(SOURCE)
    original_hash = sha(SOURCE)
    before = signature(scene)
    proof = contacts(scene)
    materials = material_locations(scene)
    assert len(proof) == 5 and abs(proof[RISERS]["z_range_egm2008_m"][-1] - 17.77) < .00001
    assert proof[RISERS]["marker"] and abs(proof[BEARING]["z_range_egm2008_m"][-1] - 17.77) < .00001

    expected = apply(scene,CODE)
    if not expected["passed"]:
        raise AssertionError({key:value for key,value in expected.items() if key!="bindings"})
    assert apply(scene,CODE) == expected
    original_assignments = material_locations(scene)
    tweaked = {key for key,value in original_assignments.items() if value != materials[key]}
    assert len(tweaked) == expected["slots"]
    scene[PROFILE] = NEUTRAL
    neutral = apply(scene,CODE)
    assert neutral["passed"] and apply(scene,CODE) == neutral and neutral["slots"] == expected["slots"]
    neutral_assignments = material_locations(scene)
    assert sum(value != original_assignments[key] for key,value in neutral_assignments.items()) == 2
    scene[PROFILE] = ARCHIVE
    assert apply(scene,CODE) == expected

    stage_file = HERE / "000291-独立复开临时保存.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(stage_file),compress=True)
    stage_hash = sha(stage_file)
    scene = open_file(stage_file)
    restored = review(scene,CODE)
    assert restored == expected
    assert signature(scene) == before and contacts(scene) == proof
    assert material_locations(scene) == original_assignments
    applied_images = sorted({node.image.filepath for mat in bpy.data.materials if mat.get(FINISH)
                             for node in mat.node_tree.nodes if node.type == "TEX_IMAGE" and node.image
                             and not node.image.packed_file})
    assert not applied_images and sha(SOURCE) == original_hash
    result = {"passed": True, "source_sha256": original_hash, "entry_sha256": sha(HERE/"teaching348.py"),
              "reopened_sha256": stage_hash, "geometry_and_slot_index_sha256_both": aggregate(before),
              "scene_meshes_unchanged": len(before), "effective_slots_unchanged": len(materials)-len(tweaked),
              "unaltered_control_points": proof, "neutral_slots_different_from_archive": 2,
              "new_external_textures": applied_images, "reopened": restored}
    (HERE/"保存回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    stage_file.unlink()
    print({key:value for key,value in restored.items() if key!="bindings"},flush=True)
    print("Geometry",len(before),aggregate(before),len(materials)-len(tweaked),flush=True)


if __name__ == "__main__":
    main()
