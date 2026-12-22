"""Inspect original, derived, and script-disabled 496 files independently."""

import json
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit496 import open_scene
import light496 as lights
import mount496 as mounts


def original_hash(scene, omitted=None):
    omitted=omitted or {}
    digest=sha256()
    for obj in sorted(scene.objects,key=lambda item:item.name):
        if obj.type!="MESH" or obj.get(mounts.TAG) or obj.get(lights.MARK):
            continue
        mesh=obj.data
        record=[obj.name,obj.get("component_id"),obj.get("part_id"),obj.get("geometry_revision"),obj.hide_render,
                [slot.material.name if slot.material else None for slot in obj.material_slots],
                sorted(group.name for group in obj.users_collection)]
        digest.update(repr(record).encode("utf-8"))
        for data,key,count,kind in ((mesh.vertices,"co",3,np.float32),(mesh.loops,"vertex_index",1,np.int32),
                                    (mesh.polygons,"loop_start",1,np.int32),(mesh.polygons,"material_index",1,np.int32)):
            values=np.empty(len(data)*count,dtype=kind)
            data.foreach_get(key,values)
            if key=="co" and obj.name in omitted:
                values.reshape(-1,3)[list(omitted[obj.name])]=0
            digest.update(values.tobytes())
    return digest.hexdigest()


def controls(scene,stage,inside,outside):
    scene[lights.CLOCK]=stage
    scene[lights.INDOOR_USE]=inside
    scene[lights.CANOPY_USE]=outside
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    report=lights.review_lighting(scene)
    assert report["passed"],report["errors"]
    review={room:s["watts"] for room,s in report["rooms"].items()}
    if not inside:
        assert all(w==0. for room,w in review.items() if room!=mounts.NORTH)
    if stage==0 or not outside:
        assert review.get(mounts.NORTH,0.)==0.
    return {"stage":stage,"use_dining_room":inside,"use_north_canopy":outside,"watts_by_room":review,"areas":report["areas"]}


def station(scene):
    _,pieces,units,_=mounts.plan(scene)
    affected=next(u for u in units if u.uid=="L1-29")
    supports=mounts.index_by_object(pieces)
    evaluated=bpy.context.evaluated_depsgraph_get()
    point=mounts.xyz(*affected.old_center,affected.old_bottom-.005)
    old_above=mounts.ray(scene,evaluated,supports,point,mounts.UP,.17)
    assert not old_above or old_above[0]!=mounts.OBS_L1, old_above
    at=mounts.xyz(*affected.center,affected.underside-.016)
    new_below=mounts.ray(scene,evaluated,supports,at,-mounts.UP,5.)
    assert new_below and "Stair" not in new_below[0]
    return {"component":affected.native_component,"original_fixture_index":affected.native_index,
            "original_aperture_local_m":mounts.rounded(mounts.local(point)),
            "moved_aperture_local_m":mounts.rounded(mounts.local(at)),"new_clearance_m":round(at.z-new_below[1].z,6),
            "remaining_original_housing_near_old_position":False,"floor_below_new_mount":new_below[0]}


def exercise(path,out):
    scene=open_scene(path)
    mode,pieces,units,_=mounts.plan(scene)
    _,moves=mounts.vertex_plan(pieces,units)
    assert sum(len(v) for v in moves.values())==47*8
    old=original_hash(scene)
    protected=original_hash(scene,moves)
    scene[lights.indoor17.CAMERA_SWITCH]=0
    fixed=lights.apply(scene)
    assert fixed["passed"],fixed["geometry"]["errors"] or fixed["lighting"]["errors"]
    assert fixed["geometry"]["mounts"]==56 and fixed["geometry"]["relocated_original_box_islands"]==47
    assert original_hash(scene,moves)==protected
    assert fixed["lighting"]["areas"]==56 and not any(s["watts"] for s in fixed["lighting"]["rooms"].values())
    assert lights.apply(scene)==fixed
    first_station=station(scene)
    scene.view_layers[0].update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    saved=mounts.sha(out)
    scene=open_scene(out)
    assert original_hash(scene,moves)==protected
    assert first_station==station(scene)
    assert lights.review(scene)["passed"]
    cases=[controls(scene,*phase) for phase in ((0,0,0),(0,1,1),(1,1,1),(2,1,0),(2,0,1),(2,0,0))]
    hall=lights.apply_lighting(scene,rooms=(mounts.MAIN,))
    assert hall["passed"] and hall["areas"]==11 and set(hall["rooms"])=={mounts.MAIN}
    assert lights.restore(scene)["passed"] and original_hash(scene)==old
    print(mode, "reopened",len(controls_summary:=cases),"scenes",[s["watts_by_room"] for s in controls_summary],flush=True)
    return {"code":mounts.PART,"mode":mode,"passed":True,"source_sha256":mounts.sha(path),"saved_sha256":saved,
            "original_sha256_after_exact_undo":old,"unchanged_except_original_lamp_vertex_coordinates":protected,
            "geometry_with_scripts_disabled":fixed["geometry"],"stair_mount":first_station,"stages":cases,
            "room_test":hall,"restored_exact_original_vertices":True}


def main():
    native=HERE/"496-可编辑复验临时.blend"
    packed=HERE/"000272-局部照明复验.blend"
    left=exercise(mounts.SOURCE,native)
    native.unlink()
    right=exercise(mounts.PACKED,packed)
    assert left["stages"]==right["stages"]
    report={"passed":True,"code":mounts.PART,"native":left,"packed":right,
            "mount_sha256":mounts.sha(HERE/"mount496.py"),"light_sha256":mounts.sha(HERE/"light496.py")}
    (HERE/"双库禁脚本回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
