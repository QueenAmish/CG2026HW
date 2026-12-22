"""Read small sets of actual road, contact, and neighboring meshes from the signed display."""

from pathlib import Path
import sys
import re

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_detail_data import BASELINE, SCOUT, SIGNATURE, SMALL, SOURCE, TERRAIN, WORK, cid, read, sha, write


def array(seq,key,shape,dtype):
    values=np.empty(shape,dtype)
    seq.foreach_get(key,values.ravel())
    return values


def world(obj):
    points=array(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    matrix=np.asarray(obj.matrix_world,dtype=float)
    return points@matrix[:3,:3].T+matrix[:3,3]


def append(scene,plan):
    names={r["name"] for r in plan["candidate_names"]}
    guard_names=[]
    with bpy.data.libraries.load(str(SOURCE),link=False) as (available,loaded):
        options=set(available.objects)
        # Roots are read as spatial exclusions; the actual vegetation remains in its source library.
        guard_names=sorted(n for n in options if any(k in n for k in ("老榕根颈","伏根实形","伏根段","树池实体")))
        additions=sorted(n for n in options if re.search(r"R17\.1.*(北接缝|南接缝|接地拓面|铺砖|门前|台基)",n))
        loaded.objects=sorted((names&options)|set(additions)|set(guard_names))
        eligible=sorted(n for n in options if "伏根" in n or "根颈" in n or "树实例" in n or "R17.1" in n)
    collection=bpy.data.collections.new("R17.1 工作 · 四路原地表")
    scene.collection.children.link(collection)
    for obj in loaded.objects:
        if obj is not None:
            collection.objects.link(obj)
    scene.view_layers[0].update()
    return collection,{"missing_expected_names":sorted(names-options),"root_guard_names":guard_names,
                       "other_names_to_check":eligible[:180],"header_extras":additions}


def crop_mesh(obj,roi):
    geom=obj.data
    if not len(geom.vertices):
        return None
    xyz=world(obj)
    geom.calc_loop_triangles()
    tris=array(geom.loop_triangles,"vertices",(len(geom.loop_triangles),3),"i4")
    pid=array(geom.loop_triangles,"polygon_index",len(geom.loop_triangles),"i4")
    mat=array(geom.polygons,"material_index",len(geom.polygons),"i4")
    xyz=xyz[tris]
    lo,hi=xyz.min(1),xyz.max(1)
    select=np.zeros(len(tris),dtype=bool)
    for a,b,c,d in roi:
        select|=(lo[:,0]<=c)&(hi[:,0]>=a)&(lo[:,1]<=d)&(hi[:,1]>=b)
    if not select.any():
        return None
    if (src:=geom.attributes.get("source_surface_code")) and src.domain=="FACE" and src.data_type=="INT":
        code=array(src.data,"value",len(geom.polygons),"i4")
    else:
        code=np.full(len(geom.polygons),-1,dtype="i4")
    return xyz[select],pid[select],mat[pid[select]],code[pid[select]]


def prop(obj,key):
    value=obj.get(key)
    if hasattr(value,"to_list"):
        return value.to_list()
    return value


def main():
    initial=sha(SOURCE)
    prior=read(SCOUT)
    # Prevent a partially replaced assembly from becoming the numerical base.
    if initial!=BASELINE:
        raise ValueError(f"输入底库已变更，需同步接收指纹 {initial}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    collection,register=append(scene,prior)
    bboxes=[p["bounds"] for p in prior["studies"]]
    report=[]
    records={}
    for obj in collection.objects:
        if obj.type!="MESH" or obj.hide_render or not obj.data.polygons:
            continue
        data=crop_mesh(obj,bboxes)
        if data is None:
            continue
        key=f"c{len(report):04d}"
        for part,values in zip(("xyz","faces","slots","codes"),data):
            records[f"{key}_{part}"]=values
        slots=[]
        for slot in obj.material_slots:
            m=slot.material
            slots.append({"name":m.name if m else "",
                          "category":m.get("r17_road_family","") if m else "",
                          "finish":m.get("r17_soft_surface_source","") if m else "",
                          "display":list(m.diffuse_color) if m else []})
        report.append({"id":cid(obj),"key":key,"name":obj.name,
                       "role":prop(obj,"environment_role") or prop(obj,"r17_sport_role") or "",
                       "source":prop(obj,"source_ids_json"),"triangles":len(data[0]),"materials":slots,
                       "root_controls":prop(obj,"r17_root_support_controls"),
                       "properties":sorted(obj.keys())})
    if sha(SOURCE)!=initial:
        raise ValueError("提取道路时签名底库发生变更")
    WORK.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(TERRAIN,**records)
    write(SIGNATURE,dict(register,source_sha=initial,objects=report,triangles=sum(r["triangles"] for r in report)))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SMALL),compress=True)
    print("ROAD_DETAIL_CAPTURE",len(report),len(collection.objects),sum(r["triangles"] for r in report),
          "missing",len(register["missing_expected_names"]),"bytes",SMALL.stat().st_size,flush=True)


if __name__=="__main__":
    main()
