"""Read only the R15 campus-road paving roles and material preparation data."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r15 import WORK, digest, key, load, take, triangles, visible, write, xyz
from road_r15 import CODE, GROUND


MASTER=HERE.parent/"园北路与北门滨江_连续白模R15.blend"
REPORT=HERE/"校园道路材质准备清单.json"


def array(mesh,name,default=0):
    field=mesh.attributes.get(name)
    if field and field.domain=="FACE":
        return take(field.data,"value",len(mesh.polygons),np.int32)
    return np.full(len(mesh.polygons),default,dtype=np.int32)


def samples(values):
    a=np.asarray(values)
    return {"min":float(a.min()),"p10":float(np.quantile(a,.10)),"median":float(np.median(a)),
            "p90":float(np.quantile(a,.90)),"max":float(a.max())}


def stone_units(data,p):
    if "r15_paver_unit" not in data.attributes:
        return {}
    s=array(data,"r15_paver_unit")
    role=array(data,"r15_flush_edge").astype(bool)
    loops=take(data.loops,"vertex_index",len(data.loops),np.int32)
    counts=take(data.polygons,"loop_total",len(data.polygons),np.int32)
    unit=np.zeros(len(p),dtype=np.int32)
    unit[loops]=np.repeat(s,counts)
    edge=np.unique(s[role])
    lengths={"stone":[[],[],[]],"curb":[[],[],[]]}
    for k in np.unique(unit):
        chosen=p[unit==k]
        if not k or len(chosen)%4:
            raise ValueError(f"无法按铺石单元读取真实分缝尺度 {data.name} {k}")
        n=len(chosen)//4
        crown=chosen[:n]
        heel=chosen[3*n:]
        local=heel[:,:2]-heel[:,:2].mean(axis=0)
        _,basis=np.linalg.eigh(local.T@local)
        sides=sorted(np.ptp(local@basis,axis=0))
        zfit=np.linalg.lstsq(np.column_stack((crown[:,:2],np.ones(n))),crown[:,2],rcond=None)[0]
        thickness=float(np.median(np.column_stack((heel[:,:2],np.ones(n)))@zfit-heel[:,2]))
        values=lengths["curb" if k in edge else "stone"]
        for col,v in zip(values,[*sides,thickness],strict=True):
            col.append(v)
    return {r:{"units":len(v[0]),"small_side_m":samples(v[0]),"large_side_m":samples(v[1]),
               "vertical_thickness_m":samples(v[2])} for r,v in lengths.items() if v[0]}


def elements(scene):
    rows=[]
    for o in scene.objects:
        cid=key(o)
        if not visible(o) or not cid.startswith("R15/ROAD/") or not len(o.data.polygons):
            continue
        mesh=o.data
        p=xyz(o)
        f,src=triangles(o)
        role=array(mesh,"r15_road_zone",-1)
        codes=array(mesh,CODE,-1)
        material=take(mesh.polygons,"material_index",len(mesh.polygons),np.int32)
        projected=p[f][:,:,:2]
        a=projected[:,1]-projected[:,0]
        b=projected[:,2]-projected[:,0]
        ar=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
        semantic=[]
        for zone,code,slot in np.unique(np.column_stack([role,codes,material]),axis=0):
            use=(role==zone)&(codes==code)&(material==slot)
            semantic.append({"r15_road_zone":int(zone),"source_surface_code":int(code),"material_slot":int(slot),
                             "polygons":int(use.sum()),"summed_projected_triangles_m2":float(ar[use[src]].sum())})
        fp=sha256(p.astype("<f4").tobytes())
        fp.update(f.astype("<i4").tobytes())
        rows.append({"component_id":cid,"geometry_revision":str(o.get("geometry_revision","")),"feature_id":str(o.get("feature_id","")),
                     "vertices":len(p),"polygons":len(mesh.polygons),"world_mesh_sha256":fp.hexdigest(),
                     "UV_layers":[v.name for v in mesh.uv_layers],"mesh_data_users":int(mesh.users),
                     "slots":[s.material.name if s.material else None for s in o.material_slots],
                     "semantics":semantic,"solid_units":stone_units(mesh,p),"xyz_bounds_m":[p.min(0).tolist(),p.max(0).tolist()]})
    if GROUND not in {r["component_id"] for r in rows}:
        raise ValueError("候选白模缺少 R15 校园道路原承托。")
    return sorted(rows,key=lambda r:r["component_id"])


def existing_templates():
    records=[]
    for m in bpy.data.materials:
        if not m.name.startswith("R12 · ") or not m.get("surface_kind") or m.node_tree is None:
            continue
        n=m.node_tree.nodes
        s=next((x for x in n if x.type=="BSDF_PRINCIPLED"),None)
        if s is None:
            continue
        records.append({"material":m.name,"role":m.get("surface_kind"),"users":int(m.users),
                        "scales_m":list(m.get("pbr_scale_m",[])),
                        "principled_linked_channels":[k for k in ("Base Color","Roughness","Normal") if s.inputs[k].is_linked],
                        "per_face_attributes":[x.attribute_name for x in n if x.type=="ATTRIBUTE"],
                        "bumps":[{"strength":float(x.inputs["Strength"].default_value),
                                  "distance_m":float(x.inputs["Distance"].default_value)} for x in n if x.type=="BUMP"]})
    return sorted(records,key=lambda a:a["material"])


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=MASTER)
    parser.add_argument("--report",type=Path,default=REPORT)
    opts=parser.parse_args(args)
    base=opts.input.resolve()
    pin=digest(base)
    copy=WORK/("道路材质准备只读取证_"+pin[:12]+".blend")
    if not copy.exists():
        copyfile(base,copy)
    if digest(copy)!=pin:
        raise ValueError("道路材质只读盘点期间白模文件变化。")
    scene=load(copy)
    data=elements(scene)
    out={"phase":"read_only_preparation","candidate_white_input":base.name,"candidate_input_sha256":pin,
         "candidate_blend_units":scene.unit_settings.system,"route_components":data,
         "material_reference_graphs_already_present_in_input":existing_templates(),
         "existing_classes":dict(Counter(r["component_id"].split("/")[-1] for r in data)),
         "source_crossfall_phase":str(scene.get("r15_crossfall_revision","")),
         "north_lake_turn_phase":str(scene.get("r15_north_lake_turn_revision",""))}
    write(opts.report,out)
    print("R15 ROAD FINISH READONLY INVENTORY",pin,
          [(x["component_id"],x["polygons"],[(k,v["units"]) for k,v in x["solid_units"].items()]) for x in data],
          len(out["material_reference_graphs_already_present_in_input"]),flush=True)


if __name__=="__main__":
    main()
