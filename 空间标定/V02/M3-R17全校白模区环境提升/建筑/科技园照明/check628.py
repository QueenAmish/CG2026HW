"""Validate the untouched packed library, zone gating, saved mounts and schedule."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import park628 as park

REOPEN=HERE/"628-合批后临时复开.blend"


def file_sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def original_signature(scene):
    a=sha256()
    count=0
    for obj in sorted(scene.objects,key=lambda item:item.name):
        if obj.type!="MESH" or obj.get(park.MARK):
            continue
        count+=1
        info=[obj.name,obj.get("component_id"),obj.hide_render,sorted(c.name for c in obj.users_collection),
              [slot.material.name if slot.material else None for slot in obj.material_slots]]
        a.update(repr(info).encode("utf-8"))
        a.update(np.asarray(obj.matrix_world).tobytes())
        for group,attribute,size,dtype in ((obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
                                           (obj.data.polygons,"loop_total",1,np.int32),(obj.data.polygons,"material_index",1,np.int32)):
            values=np.empty(len(group)*size,dtype=dtype)
            group.foreach_get(attribute,values)
            a.update(values.tobytes())
    return count,a.hexdigest()


def power_state(scene,t,meeting,passage):
    scene[park.CLOCK]=t
    scene[park.MEETING]=meeting
    scene[park.PUBLIC]=passage
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    read=park.review(scene)
    assert read["passed"],read["errors"]
    levels={room:record["watts"] for room,record in read["rooms"].items()}
    if not meeting or t==2:
        assert levels.get(park.HALL,0.)==0.
    if not passage:
        assert all(watts==0. for room,watts in levels.items() if room!=park.HALL)
    return {"phase":t,"meeting":meeting,"public_circulation":passage,"watts_by_room":levels}


def main():
    scene=load(park.PACKED)
    scene[park.indoor17.CAMERA_SWITCH]=0
    before=original_signature(scene)
    before_library=file_sha(park.PACKED)
    assert not [o for o in scene.objects if o.type=="LIGHT"]
    for code,group in ((park.CODE,"east_lake_hill"),("000103",park.ZONE),(park.CODE,None)):
        rejected=park.apply(scene,code,section=group)
        assert rejected["passed"] and not rejected["applicable"] and rejected["areas"]==0
        assert park.existing(scene) is None
    original_camera=scene.camera
    camera_data=bpy.data.cameras.new("628 自动房间筛选测试")
    camera=bpy.data.objects.new(camera_data.name,camera_data)
    scene.collection.objects.link(camera)
    camera.location=park.xyz(1.20,13.20,15.69)
    camera.rotation_euler=(park.xyz(1.28,18.75,16.12)-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    scene[park.indoor17.CAMERA_SWITCH]=1
    bpy.context.view_layer.update()
    camera_only=park.apply(scene,park.CODE,section=park.ZONE)
    assert camera_only["passed"] and park.LOBBY in camera_only["rooms"]
    assert park.restore(scene)["passed"]
    scene.camera=original_camera
    bpy.data.objects.remove(camera,do_unlink=True)
    bpy.data.cameras.remove(camera_data)
    scene[park.indoor17.CAMERA_SWITCH]=0
    on=park.apply(scene,park.CODE,section=park.ZONE)
    assert on["passed"] and on["areas"]==31,on
    assert original_signature(scene)==before and park.apply(scene,park.CODE,section=park.ZONE)==on
    assert all(room["watts"]==0. for room in on["rooms"].values())
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(REOPEN),compress=True)
    saved_sha=file_sha(REOPEN)
    scene=load(REOPEN)
    assert original_signature(scene)==before
    assert park.review(scene)["original_support"]==on["original_support"]
    tests=[power_state(scene,*state) for state in ((0,0,0),(0,1,0),(0,0,1),(1,1,1),(2,1,1),(2,0,0))]
    selected=park.apply(scene,park.CODE,section=park.ZONE,rooms=(park.HALL,))
    assert selected["passed"] and selected["areas"]==20 and set(selected["rooms"])=={park.HALL}
    assert park.restore(scene)["passed"] and original_signature(scene)==before and park.existing(scene) is None
    assert file_sha(park.PACKED)==before_library
    report={"code":park.CODE,"passed":True,"section":park.ZONE,"source_sha256":before_library,
            "entry_sha256":file_sha(HERE/"park628.py"),"working_reopen_sha256":saved_sha,"protected_original_meshes":before[0],
            "protected_geometry_and_materials_sha256":before[1],"first_attachment":on,"stages":tests,
            "single_room_recheck":sorted(selected["rooms"]),"camera_recheck":sorted(camera_only["rooms"]),
            "restore_verified":True,"gates_default_off":True,
            "old_registered_light_count":0,"current_fixture_layout_is_inferred":True}
    (HERE/"实网支承与禁脚本重开.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("628 reopened",
          {room:row["area_count"] for room,row in on["rooms"].items()},
          [t["watts_by_room"] for t in tests],flush=True)


if __name__=="__main__":
    main()
