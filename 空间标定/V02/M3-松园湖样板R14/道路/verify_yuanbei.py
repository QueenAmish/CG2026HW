"""Independently reopen the inter-stub connection and compare against both source meshes."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r13 import HERE, V02, WORK, get, sha, world_xyz, write
from read_yuanbei import COPY, PIN
from verify_r14 import Roadbed, entities, load, mesh_token, protect
from yuanbei_link_r14 import CODE, ZONE, COMPONENT, HARD, ASPHALT, apply, faces, recipe, review_final


OUT=WORK/"R14园北路中段独立复件.blend"
REPORT=HERE/"园北路中段保存复验.json"
TIN=V02/"M3-核心区步行接合R09/接地网格/精修后连续地表.npz"


def grade_samples(scene,plan):
    grade=Roadbed(scene)
    stations=plan["source_surface_and_road_profiles"]
    a,b=np.asarray([plan["west_node_xy_m"],plan["east_node_xy_m"]])
    hard=[grade.at(xy) for xy in np.linspace(a,b,stations["stations"])]
    road=[grade.at(xy[:2]) for xy in stations["controls_xy_z_m"]]
    return {"available_center_planes":sum(r[0] is not None for r in hard),
            "centerline_hard_support":sum(r[0] is not None and r[1] in HARD for r in hard),
            "north_asphalt_planes":sum(r[0] is not None and r[2]==ASPHALT for r in road),"sample_count":len(hard)}


def old_surface(scene,plan):
    objects=entities(scene)
    relevant={}
    for stage in plan["existing_ground_reclass"]:
        o=objects[stage["id"]]
        f=faces(o.data)
        keep=np.ones(len(f),dtype=bool)
        keep[np.array([int(i) for i in stage["faces"]])]=False
        p=world_xyz(o)
        slots=get(o.data.polygons,"material_index",len(f),np.int32)
        codes=get(o.data.attributes[CODE].data,"value",len(f),np.int32)
        zone=get(o.data.attributes[ZONE].data,"value",len(f),np.int32)
        relevant[stage["id"]]=(p,f[keep],keep,slots[keep],codes[keep],zone[keep])
    return relevant


def retained(scene,inherited):
    objects=entities(scene)
    storage={}
    for key,(p,tri,keep,slots,codes,zone) in inherited.items():
        o=objects[key]
        size=len(o.data.polygons)
        mask=len(keep)
        require=(
            np.array_equal(p,world_xyz(o)[:len(p)]),
            np.array_equal(tri,faces(o.data)[:mask][keep]),
            np.array_equal(slots,get(o.data.polygons,"material_index",size,np.int32)[:mask][keep]),
            np.array_equal(codes,get(o.data.attributes[CODE].data,"value",size,np.int32)[:mask][keep]),
            np.array_equal(zone,get(o.data.attributes[ZONE].data,"value",size,np.int32)[:mask][keep]),
        )
        if not all(require):
            raise ValueError(f"旧北角原材质或域外三角的面数据不一致 {key} {require}")
        storage[key]={"retained_xyz_existing":len(p),"retained_triangles_and_classifications":len(tri)}
    return storage


def r09_witness(scene,plan):
    if sha(TIN)!=plan["R09_tin_sha256"]:
        raise ValueError("R09 保存承托源变化。")
    obj=entities(scene)[COMPONENT]
    f=faces(obj.data)
    ref=get(obj.data.attributes["r14_r09_parent_face"].data,"value",len(f),np.int32)
    with np.load(TIN) as data:
        directory=data["faces"][ref]
        original=data["vertices"][directory[:,:3]]
    face=world_xyz(obj)[f]
    plane=np.cross(original[:,1]-original[:,0],original[:,2]-original[:,0])
    if np.any(abs(plane[:,2])<1.e-10):
        raise ValueError("原 R09 承托存在无实际投影的母三角。")
    local=face[:,:,:2]-original[:,:1,:2]
    z=original[:,:1,2]-np.einsum("fij,fj->fi",local,plane[:,:2])/plane[:,2:3]
    delta=float(abs(face[:,:,2]-z).max())
    ids=get(obj.data.attributes[CODE].data,"value",len(f),np.int32)
    if not np.array_equal(ids,directory[:,3]) or delta>.001:
        raise ValueError("跨接面原始 R09 三角高度或原硬软标签不一致。")
    return {"all_inherited_parent_classes_identical":True,"source_triangle_anchors":len(f)*3,
            "max_saved_vertex_Z_delta_to_original_triangle_plane_m":delta}


def main():
    source=recipe()
    prior=load(COPY)
    if sha(COPY)!=PIN:
        raise ValueError("园北路中段验证输入已变化。")
    samples=grade_samples(prior,source)
    original=old_surface(prior,source)
    keys=entities(prior)
    end={k:mesh_token(keys[k]) for k in ("R14/ROAD/YUANBEI/W","R14/ROAD/YUANBEI/E")}
    old_protected=protect(prior)
    if "--build" in sys.argv:
        p=apply(prior)
        if p!=apply(prior):
            raise ValueError("园北路中段重复调用回执不一致。")
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT),relative_remap=False,compress=True)
    scene=load(OUT)
    if old_protected!=protect(scene) or end!={k:mesh_token(entities(scene)[k]) for k in end}:
        raise ValueError("前一轮两短接头、标线或已验台阶改变。")
    current=review_final(scene)
    report={"baseline_sha256":PIN,"new_saved_sha256":sha(OUT),
            "prior_control_counts":samples,"retained_existing_end_stubs_geometry_sha256":end,
            "protected_other_existing_objects":len(old_protected),"retained_existing_layer":retained(scene,original),
            "r09_parent_triangle_checks":r09_witness(scene,source),"reopened":current,
            "apply_receipt":json.loads(scene["r14_yuanbei_receipt"])}
    write(REPORT,report)
    print("YUANBEI SAVED",samples,current["center_hard_surface_controls"],current["asphalt_strip_controls"],
          [(q["name"],q["cross_seam_controls"],q["max_step_m"]) for q in current["actual_join_seams"]],
          report["r09_parent_triangle_checks"],flush=True)


if __name__=="__main__":
    main()
