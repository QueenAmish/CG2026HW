"""Save and independently verify the localized grate-joint patch on a locked merged copy."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey_r12 import HERE, WORK, digest, keys, native, visible, world
from grate_joint import PATH, apply, attribute, loops, TONE, Support
from verify_r12 import check_units, drains, mesh_fingerprint, original_fingerprints, protected
from grate_snapshot import snapshot


BASE=WORK/"合成试样格栅输入副本.blend"
PIN="85efb82e023ed7fd4ea1b2ad6b080a7a9c8e12c881f508d65432152d2ac05858"
OUTPUT=WORK/"格栅直缝复件.blend"
BEFORE=WORK/"格栅直缝初始保存网格.npz"
REOPENED=WORK/"格栅直缝改后保存网格.npz"
REPORT=HERE/"格栅直缝保存回读.json"


def source():
    if digest(BASE)!=PIN:
        raise ValueError("格栅改前合成试样的锁定指纹不符。")
    return load(BASE)


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    return scene


def identity_map(scene):
    return {keys(o)[0]:o for o in scene.objects if visible(o)}


def outside_digest(obj,retiring):
    old=obj.data
    keep=~np.isin(attribute(old,"r12_road_unit",np.int32),retiring)
    used,selected,faces=loops(old,keep)
    h=sha256(world(obj)[used].astype("<f4").tobytes())
    h.update(json.dumps(faces,separators=(",",":")).encode())
    for name,dtype in (("r12_road_unit",np.int32),("r12_road_edging",np.int32),(TONE,np.float32)):
        h.update(attribute(old,name,dtype)[keep].tobytes())
    for layer in old.uv_layers:
        h.update(native(layer.uv,"vector",len(old.loops)*2,np.float32).reshape(-1,2)[selected].tobytes())
    h.update(native(old.polygons,"material_index",len(old.polygons),np.int32)[keep].tobytes())
    return h.hexdigest()


def fingerprints(scene,remove_ids):
    objects=identity_map(scene)
    slots={r:mesh_fingerprint(obj) for r,obj in objects.items() if r.startswith("R12/ROAD/") and r not in {"R12/ROAD/N01","R12/ROAD/D01-JOINT","R12/ROAD/D02-JOINT"}}
    slots.update({r:mesh_fingerprint(obj) for r,obj in objects.items() if r.startswith("R10.GARDEN.songtao.north.drain.")})
    support=Support(scene)
    data=json.loads(PATH.read_text(encoding="utf-8"))
    profile=[]
    for row in data["source_grade_profiles"]:
        xy=np.asarray(row["profile_xyz_m"])[:,:2]
        grade=[support.tap(x)[0] for x in xy]
        profile.append({"meaning":row["meaning"],"grade_xyz_m":np.column_stack((xy,grade)).tolist()})
    return {"existing_r11":protected(scene),"fixed_terrain":original_fingerprints(scene),"old_R12_road_parts":slots,
            "untouched_N01_stones":outside_digest(objects["R12/ROAD/N01"],remove_ids),"actual_grade_profiles":profile}


def collect(scene):
    captured=snapshot(scene)
    objects=identity_map(scene)
    for place in ("D01","D02"):
        index=f"R12/ROAD/{place}-JOINT"
        if index not in objects:
            continue
        obj=objects[index]
        p=world(obj)
        ids=np.zeros(len(p),dtype=np.int32)
        loops_vertex=native(obj.data.loops,"vertex_index",len(obj.data.loops),np.int32)
        counts=native(obj.data.polygons,"loop_total",len(obj.data.polygons),np.int32)
        ids[loops_vertex]=np.repeat(attribute(obj.data,"r12_road_unit",np.int32),counts)
        captured[place+"_new_xyz"]=p
        captured[place+"_new_ids"]=ids
    return captured


def main():
    scene=source()
    recipe=json.loads(PATH.read_text(encoding="utf-8"))
    to_retire=[n for item in recipe["drains"] for n in item["old_units"]]
    before=fingerprints(scene,to_retire)
    d_before=drains(scene)
    np.savez_compressed(BEFORE,**collect(scene))
    result=apply(scene)
    if result!=apply(scene):
        raise ValueError("格栅拼缝模块重入时回执不同。")
    print("R12 GRATE FIT",[(r["id"],len(r["removed_triangle_offcut_units"]),r["closed_replacement_units"]) for r in result["areas"]],flush=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT),compress=True,relative_remap=False)
    scene=load(OUTPUT)
    if before!=fingerprints(scene,[]):
        raise ValueError("局部格栅修正以外的石材、建筑保护件、格栅体或显示标高发生改变。")
    dictionary=identity_map(scene)
    added=[dictionary[row["component_id"]] for row in result["areas"]]
    support=Support(scene)
    read=[check_units(o,entry,support) for o,entry in zip(added,result["areas"],strict=True)]
    d_after=drains(scene,added)
    if d_before!=d_after:
        raise ValueError("保存版重开后，局部板材改变原格栅通缝。")
    np.savez_compressed(REOPENED,**collect(scene))
    evidence={"immutable_source_sha256":PIN,"saved_sha256":digest(OUTPUT),
              "unchanged_geometry_and_grade":before,"reopened_new_closed_panels":read,
              "iron_and_collars_exact":True,"apertures_before_and_after":d_after,"apply_receipt":result}
    REPORT.write_text(json.dumps(evidence,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("R12 GRATE READBACK",[(r["id"],r["closed_units"],r["top_probe_for_each_unit_m"],r["bottom_anchor_for_each_unit_m"]) for r in read],flush=True)


if __name__=="__main__":
    main()
