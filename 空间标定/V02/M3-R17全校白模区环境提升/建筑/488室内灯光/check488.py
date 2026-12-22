"""Read back 488 with automatic script execution disabled, including the original fan."""

import json
from hashlib import file_digest,sha256
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect488 import PACKED,PART,Saved,load,xyz
import dorm488 as dorm

TEMP=HERE/"488-局部照明复开.blend"
SELECTION=(dorm.LOBBY,dorm.GROUND_PATH,"L02-HALL-E","L02-HALL-W",dorm.ROOM)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def protect(scene):
    hash_=sha256()
    count=0
    for obj in sorted(scene.objects,key=lambda o:o.name):
        if obj.type!="MESH" or obj.get(dorm.MARK):
            continue
        count+=1
        value=[obj.name,obj.get("component_id"),obj.hide_render,[s.material.name if s.material else None for s in obj.material_slots],
               sorted(c.name for c in obj.users_collection)]
        hash_.update(repr(value).encode("utf-8"))
        hash_.update(np.asarray(obj.matrix_world).tobytes())
        for group,field,n,dtype in ((obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
                                    (obj.data.polygons,"loop_start",1,np.int32),(obj.data.polygons,"material_index",1,np.int32)):
            data=np.empty(len(group)*n,dtype=dtype)
            group.foreach_get(field,data)
            hash_.update(data.tobytes())
    return count,hash_.hexdigest()


def watts(scene,phase,public,private):
    scene[dorm.CLOCK]=phase
    scene[dorm.PUBLIC]=public
    scene[dorm.DORM]=private
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    result=dorm.review(scene)
    assert result["passed"],result["errors"]
    values={room:v["watts"] for room,v in result["rooms"].items()}
    if phase==2 or not private:
        assert values.get(dorm.ROOM,0.)==0.
    if not public:
        assert all(w==0. for k,w in values.items() if k!=dorm.ROOM)
    return {"phase":phase,"public_occupied":public,"representative_room_occupied":private,"room_watts":values}


def main():
    scene=load(PACKED)
    original=protect(scene)
    fingerprint=sha(PACKED)
    assert not [o for o in scene.objects if o.type=="LIGHT"]
    for group in (None,"east_residences","southern_academic"):
        rejected=dorm.apply(scene,PART,section=group)
        assert rejected["passed"] and not rejected["applicable"] and dorm.existing(scene) is None
    saved=Saved(scene)
    plan=[dorm.seat(saved,u) for u in dorm.layout()]
    bad=[r for r in plan if not r["passed"]]
    if bad:
        print(json.dumps(bad,ensure_ascii=False),flush=True)
        raise ValueError("Some planned lights are outside the actual 488 roof or stair clearance")
    assert len(plan)==129
    before=dorm.apply(scene,PART,section=dorm.ZONE,rooms=SELECTION)
    assert before["passed"] and set(before["rooms"])==set(SELECTION) and before["areas"]==19,before
    assert protect(scene)==original and dorm.apply(scene,PART,section=dorm.ZONE,rooms=SELECTION)==before
    assert not any(r["watts"] for r in before["rooms"].values())
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(TEMP),compress=True)
    temporary_sha=sha(TEMP)
    scene=load(TEMP)
    after=dorm.review(scene,PART)
    assert after["passed"] and after["mount_proofs"]==before["mount_proofs"]
    assert protect(scene)==original
    records=[watts(scene,*state) for state in ((0,0,0),(0,1,0),(0,0,1),(1,1,1),(2,1,1),(2,0,0))]
    top=dorm.apply(scene,PART,section=dorm.ZONE,rooms=("L12-HALL-E","L12-HALL-W"))
    assert top["passed"] and top["areas"]==11
    camera_data=bpy.data.cameras.new("488 自动楼层筛选自检")
    camera=bpy.data.objects.new(camera_data.name,camera_data)
    scene.collection.objects.link(camera)
    camera.location=xyz(28.01,10.55,20.81)
    camera.rotation_euler=(xyz(27.94,7.15,20.72)-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene[dorm.indoor17.CAMERA_SWITCH]=1
    bpy.context.view_layer.update()
    camera_test=dorm.apply(scene,PART,section=dorm.ZONE)
    assert camera_test["passed"] and dorm.ROOM in camera_test["rooms"] and not any(r.startswith("L12") for r in camera_test["rooms"])
    bpy.data.objects.remove(camera,do_unlink=True)
    bpy.data.cameras.remove(camera_data)
    assert dorm.restore(scene)["passed"] and protect(scene)==original and sha(PACKED)==fingerprint
    report={"passed":True,"code":PART,"section":dorm.ZONE,"source_sha256":fingerprint,"entry_sha256":sha(HERE/"dorm488.py"),
            "independently_reopened_sha256":temporary_sha,"original_mesh_count":original[0],"original_geometry_sha256":original[1],
            "unchanged_sources":True,"full_public_route_planned_mounts":plan,"saved_visual_rooms":before["rooms"],
            "active_zone_and_gate_tests":records,"representative_dorm":dorm.ROOM,"original_light_inventory":0,
            "camera_active_rooms":sorted(camera_test["rooms"]),"top_corridor_recheck":sorted(top["rooms"]),"restored":True}
    (HERE/"保存支承与禁脚本回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(PART,"reopened",len(plan),"candidate mounts and",after["areas"],"selected",[t["room_watts"] for t in records],flush=True)


if __name__=="__main__":
    main()
