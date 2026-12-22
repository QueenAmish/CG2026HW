"""Reopen the 161 local materials and test the separately mounted lights in the packed interior."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit161 import SOURCE,R17,cid,save,sha
import reception_light161 as light
from south161 import CODE, FINISH, apply, review

PACKED = R17/"实景精修/装配/实网格/000283.blend"


def open_file(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def geometry_digest(scene):
    h = sha256()
    count = 0
    for obj in sorted(scene.objects,key=lambda obj:obj.name):
        if obj.type!="MESH":
            continue
        count+=1
        m = obj.data
        h.update(obj.name.encode("utf8"))
        h.update(repr((cid(obj),obj.get("part_id"),obj.get("entity_id"),obj.get("geometry_revision"),
                       obj.hide_render,obj.hide_viewport,sorted(col.name for col in obj.users_collection))).encode("utf8"))
        h.update(np.asarray(obj.matrix_world).tobytes())
        for elements,k,n,dt in ((m.vertices,"co",3,np.float32),(m.loops,"vertex_index",1,np.int32),
                                (m.polygons,"loop_start",1,np.int32),(m.polygons,"loop_total",1,np.int32),
                                (m.polygons,"material_index",1,np.int32)):
            a = np.empty(len(elements)*n,dtype=dt)
            elements.foreach_get(k,a)
            h.update(a.tobytes())
    return count,h.hexdigest()


def threshold(scene):
    protected = {"L1-S-PORCH-DECK","161-SOUTH-PORCH-APRON","R171/161/SOUTH/TERRACE-RETURN","R171/161/SOUTH/FLUSH-STONE"}
    extents = {}
    for o in scene.objects:
        if o.type=="MESH" and cid(o) in protected:
            points = [xyz.z for v in o.bound_box if (xyz:=o.matrix_world@Vector(v)) is not None]
            extents[cid(o)] = [round(min(points),7),round(max(points),7)]
    assert set(extents)==protected and abs(extents["L1-S-PORCH-DECK"][-1]-10.62)<1e-5
    return extents


def finish_test():
    scene = open_file(SOURCE)
    old = geometry_digest(scene)
    extents = threshold(scene)
    result = apply(scene,CODE)
    if not result["passed"]:
        raise AssertionError(result)
    assert apply(scene,CODE)==result
    scratch = HERE/"161材质-本地复开临时保存.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch),compress=True)
    saved = sha(scratch)
    scene = open_file(scratch)
    readback = review(scene,CODE)
    assert readback==result and geometry_digest(scene)==old and threshold(scene)==extents
    assets = sorted({node.image.filepath for m in bpy.data.materials if m.get(FINISH) for node in m.node_tree.nodes
                     if node.type=="TEX_IMAGE" and node.image and not node.image.packed_file})
    assert not assets
    mounts, _ = light.fittings(scene,allow_editable=True)
    save(HERE/"南廊材质独立保存回读.json",{"passed":True,"signed_source_sha256":sha(SOURCE),"entry_sha256":sha(HERE/"south161.py"),
         "reopened_sha256":saved,"unchanged_scene_mesh_count":old[0],"geometry_digest_both":old[1],
         "saved_support_extents_z_m":extents,"new_image_dependencies":assets,"material_receipt":readback,
         "raw_fixture_faces":mounts})
    scratch.unlink()
    print("161 finishes",old[0],readback["components"],readback["slots"],flush=True)


def set_phase(scene,phase,gate):
    scene[light.CLOCK] = phase
    scene[light.USE_DAY] = gate
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    scene.view_layers[0].update()


def light_test():
    scene = open_file(PACKED)
    scene[light.indoor17.CAMERA_SWITCH] = 0
    old = geometry_digest(scene)
    result = light.apply(scene)
    if not result["passed"] or not result["applicable"]:
        raise AssertionError(result)
    mounts,mode = light.fittings(scene)
    assert mode=="packed" and len(mounts)==3 and light.apply(scene)==result
    scratch = HERE/"161门厅灯-本地复开临时保存.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch),compress=True)
    saved = sha(scratch)
    scene = open_file(scratch)
    controls=[]
    for phase,gate,expected in ((0,0,0.),(0,1,light.WATTS[0]),(1,0,light.WATTS[1]),(2,0,light.WATTS[2])):
        set_phase(scene,phase,gate)
        verify = light.review(scene)
        assert verify["passed"] and verify["lighting_instances"]==3
        assert all(abs(m["watts_in_active_phase"]-expected)<.001 for m in verify["mounts"])
        controls.append({"phase":phase,"daytime_gate":gate,"expected_watts_each":expected,"reopen_result":verify})
    assert geometry_digest(scene)==old
    scene[light.indoor17.ROOM_FILTER] = "L1-CORRIDOR"
    filtered = light.apply(scene)
    assert not filtered["applicable"] and filtered["lighting_instances"]==0
    save(HERE/"三处门厅灯独立保存回读.json",{"passed":True,"source_packed_sha256":sha(PACKED),
        "light_entry_sha256":sha(HERE/"reception_light161.py"),"reopened_sha256":saved,
        "plain_scene_geometry_digest":old[1],"locations_on_saved_equipment":mounts,"switch_proof":controls,
        "selection_guard":filtered,"no_field_lux_claim":True})
    scratch.unlink()
    print("161 lighting",mode,len(mounts),[r["expected_watts_each"] for r in controls],flush=True)


if __name__=="__main__":
    finish_test()
    light_test()
