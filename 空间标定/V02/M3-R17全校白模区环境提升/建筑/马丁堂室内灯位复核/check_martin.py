"""Independently reopen and verify Martin Hall lighting with automatic scripts disabled."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit_martin import digest,export
from martin_mounts import CODE,INDEX,PACKED,PRIMARY,RAW
from martin_light17 import ACTIVITY,CLOCK,MARK,RESEARCH,STAIR_USE,apply,review


def open_file(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def signed_meshes(scene):
    h = sha256()
    original = sorted((obj for obj in scene.objects if obj.type=="MESH" and not obj.get(MARK)),key=lambda o:o.name)
    for obj in original:
        mesh = obj.data
        h.update(obj.name.encode("utf8"))
        h.update(repr((obj.get("component_id"),obj.get("part_id"),obj.get("entity_id"),obj.get("geometry_revision"),
                       obj.hide_render,obj.hide_viewport,sorted(g.name for g in obj.users_collection),
                       tuple(s.material.name if s.material else None for s in obj.material_slots))).encode("utf8"))
        h.update(np.asarray(obj.matrix_world).tobytes())
        for data,field,scale,kind in ((mesh.vertices,"co",3,np.float32),(mesh.loops,"vertex_index",1,np.int32),
                                     (mesh.polygons,"loop_start",1,np.int32),(mesh.polygons,"material_index",1,np.int32)):
            values = np.empty(len(data)*scale,dtype=kind)
            data.foreach_get(field,values)
            h.update(values.tobytes())
    return len(original),h.hexdigest()


def inspect_added_meshes(scene):
    fixtures = []
    for obj in scene.objects:
        if obj.type!="MESH" or not obj.get(MARK):
            continue
        edges = Counter(e for p in obj.data.polygons for e in p.edge_keys)
        assert edges and all(n==2 for n in edges.values()),obj.name
        assert all(p.area>1e-9 for p in obj.data.polygons),obj.name
        fixtures.append({"component_id":obj["component_id"],"faces":len(obj.data.polygons),"verts":len(obj.data.vertices)})
    return fixtures


def stage(scene, phase, activity=0, stair=0):
    scene[CLOCK]=phase
    scene[ACTIVITY]=activity
    scene[STAIR_USE]=stair
    scene[RESEARCH]=0
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    scene.view_layers[0].update()


def verified_state(scene,phase,activity,stair,expect):
    stage(scene,phase,activity,stair)
    status = review(scene)
    assert status["passed"] and status["lighting_instances"]==10
    live = [row for row in status["registered"] if row["watts"]>.001]
    assert len(live)==expect,(phase,activity,stair,len(live),expect,status)
    return {"stage":phase,"activity":activity,"stair_day_gate":stair,"active":len(live),
            "active_rooms":sorted({row["room"] for row in live}),"areas":status["registered"]}


def main():
    plan = open_file(RAW)
    before_raw = signed_meshes(plan)
    raw = apply(plan,CODE,rooms=PRIMARY)
    if not raw["passed"] or raw["lighting_instances"]!=10:
        raise AssertionError(raw)
    assert signed_meshes(plan)==before_raw
    scene = open_file(PACKED)
    before = signed_meshes(scene)
    result = apply(scene,CODE,rooms=PRIMARY)
    if not result["passed"] or result["lighting_instances"]!=10:
        raise AssertionError(result)
    assert apply(scene,CODE,rooms=PRIMARY)==result
    assert signed_meshes(scene)==before
    fixtures = inspect_added_meshes(scene)
    bpy.context.preferences.filepaths.save_version = 0
    stage(scene,0)
    scratch = HERE/"马丁堂室内照明-独立复开暂存.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch),compress=True)
    reopened_sha = digest(scratch)
    scene = open_file(scratch)
    assert signed_meshes(scene)==before and inspect_added_meshes(scene)==fixtures
    checks = [verified_state(scene,*setting) for setting in ((0,0,0,0),(0,1,1,4),(1,2,0,8),(2,0,0,3),(2,2,0,7))]
    assert {m["key"] for m in raw["registered"]}=={m["key"] for m in result["registered"]}
    export(HERE/"禁脚本独立回读.json",{"passed":True,"editable_sha256":digest(RAW),"packed_sha256":digest(PACKED),
           "component_map_sha256":digest(INDEX),"lighting_entry_sha256":digest(HERE/"martin_light17.py"),
           "temporary_reopened_sha256":reopened_sha,"original_editable_meshes":before_raw[0],
           "original_packed_meshes":before[0],"original_packed_geometry_signature":before[1],
           "closed_local_fittings":fixtures,"paired_native_and_packed_anchor_records":result["registered"],
           "control_states":checks,"actual_in_situ_lamp_count_claim":False})
    scratch.unlink()
    print("Martin Hall intact saved geometry",before_raw[0],before[0],"new meshes",len(fixtures),
          "active scenes",[row["active"] for row in checks],flush=True)


if __name__=="__main__":
    main()
