"""Independently reopen the material variant and verify the existing façade aperture rays."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit301 import SOURCE, arc_probe, load, save, sha
from xiong301 import APPLIED, CODE, apply, review


def open_file(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def mesh_signatures(scene):
    records = {}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        m = obj.data
        matrix = np.asarray(obj.matrix_world,dtype=np.float64)
        fingerprint = sha256(matrix.tobytes())
        attributes = [obj.get(key) for key in ("component_id","part_id","entity_id","geometry_revision","room_id")]
        fingerprint.update(repr(attributes+[obj.hide_render,obj.hide_viewport,sorted(c.name for c in obj.users_collection)]).encode("utf8"))
        for element,key,size,typ in ((m.vertices,"co",3,np.float32),(m.loops,"vertex_index",1,np.int32),
                                     (m.polygons,"loop_start",1,np.int32),(m.polygons,"loop_total",1,np.int32),
                                     (m.polygons,"material_index",1,np.int32)):
            a = np.empty(len(element)*size,dtype=typ)
            element.foreach_get(key,a)
            fingerprint.update(a.tobytes())
        records[obj.name] = fingerprint.hexdigest()
    return records


def material_mappings(scene):
    return {(obj.name,i):(slot.link,slot.material.name if slot.material else None) for obj in scene.objects
            if obj.type=="MESH" for i,slot in enumerate(obj.material_slots)}


def main():
    scene = open_file(SOURCE)
    reference = sha(SOURCE)
    geometry = mesh_signatures(scene)
    materials = material_mappings(scene)
    original = load(HERE/"保存场景原饰面与实洞.json")
    result = apply(scene,CODE)
    if not result["passed"]:
        raise AssertionError({k:v for k,v in result.items() if k!="bindings"})
    assert apply(scene,CODE)==result
    updated = material_mappings(scene)
    changed = [key for key,value in updated.items() if materials[key]!=value]
    assert len(changed)==result["slots"]
    temporary = HERE/"000295-独立回读临时保存.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary),compress=True)
    fingerprint = sha(temporary)
    scene = open_file(temporary)
    readback = review(scene,CODE)
    assert readback==result and mesh_signatures(scene)==geometry and material_mappings(scene)==updated
    assert sha(SOURCE)==reference
    paths = arc_probe(scene,{obj.name:obj for obj in scene.objects if obj.type=="MESH" and not obj.hide_render})
    # The effective material's original slot is resolved by the same probe on both opens.
    assert paths==original["radial_from_glass"]
    external_images = {node.image.filepath for m in bpy.data.materials if m.get(APPLIED)
                       for node in m.node_tree.nodes if node.type=="TEX_IMAGE" and node.image and not node.image.packed_file}
    assert not external_images
    result = {"passed":True,"source_sha256":reference,"entry_sha256":sha(HERE/"xiong301.py"),
              "verified_temporary_file_sha256":fingerprint,"geometry_unchanged_meshes":len(geometry),
              "geometry_sha256":sha256(json.dumps(geometry,sort_keys=True).encode()).hexdigest(),
              "unmodified_effective_slots":len(materials)-len(changed),"identical_radial_glazing_rays":len(paths),
              "new_external_images":sorted(external_images),"reopened":readback}
    save(HERE/"保存后材质与几何回读.json",result)
    temporary.unlink()
    print({k:v for k,v in readback.items() if k!="bindings"},flush=True)


if __name__=="__main__":
    main()
