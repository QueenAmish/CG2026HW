"""Reopen the road-edge patch and independently measure both real TIN seams."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_road_edges import COPY, HERE, WORK
from read_r13 import get, log_key, sha, world_xyz, write
from road_edges_r14 import ASPHALT, PALE, ZONE, apply, recipe
from verify_r14 import Roadbed, entities, load, mesh_token, protect, traverse
from road_r14 import CODE, faces


OUT=WORK/"R14道路收边独立复件.blend"
REPORT=HERE/"道路收边保存复验.json"


def footprints(scene,plan):
    objects=entities(scene)
    kept={}
    for r in plan["existing_carriers"]:
        obj=objects[r["id"]]
        a=faces(obj.data)
        keep=np.ones(len(a),dtype=bool)
        keep[np.array([int(x) for x in r["faces"]])]=False
        zones=obj.data.attributes.get(ZONE)
        codes=get(obj.data.attributes[CODE].data,"value",len(a),np.int32)
        tags=get(zones.data,"value",len(a),np.int32) if zones else np.zeros(len(a),dtype=np.int32)
        material=get(obj.data.polygons,"material_index",len(a),np.int32)
        kept[r["id"]]=(world_xyz(obj),keep,a[keep],codes[keep],tags[keep],material[keep])
    return kept


def compare(scene,old):
    people=entities(scene)
    out={}
    for k,(p,keep,a,c,tag,m) in old.items():
        o=people[k]
        n=len(keep)
        chosen=faces(o.data)
        now=get(o.data.attributes[CODE].data,"value",len(chosen),np.int32)
        zone=get(o.data.attributes[ZONE].data,"value",len(chosen),np.int32)
        mat=get(o.data.polygons,"material_index",len(chosen),np.int32)
        if not (np.array_equal(world_xyz(o)[:len(p)],p) and np.array_equal(chosen[:n][keep],a)
                and np.array_equal(now[:n][keep],c) and np.array_equal(zone[:n][keep],tag)
                and np.array_equal(mat[:n][keep],m)):
            raise ValueError(f"修边域外原控制或原道路标签漂移 {k}")
        out[k]={"fixed_original_points":len(p),"fixed_original_faces":int(keep.sum())}
    return out


def seam(before,after):
    definitions=[
        ("西 Y504.4 裁缝",504.4,1,np.linspace(370.7,377.8,72)),
        ("东 X489.8 裁缝",489.8,0,np.linspace(499.55,503.90,62)),
    ]
    rows=[]
    for label,coordinate,axis,station in definitions:
        points=[]
        for x in station:
            delta=.012
            q=np.array([x,x])
            q[axis]=coordinate
            d=np.array([0.,0.])
            d[axis]=delta
            values=[after.at(q+k*d) for k in (-2,-1,1,2)]
            if any(h[0] is None or h[2]!=ASPHALT for h in values):
                raise ValueError(f"接头跨缝未获连续沥青承托 {label} {q.tolist()} {values}")
            old_z=None
            if before is not None:
                old_inside=before.at(q-d)
                old_outside=before.at(q+d)
                if old_inside[0] is None or old_outside[0] is not None:
                    raise ValueError(f"给定裁缝不在实际原边界 {label} {q.tolist()}")
                old_z=old_inside[0]
            a,b,c,e=[h[0] for h in values]
            closure=abs((2*b-a)-(2*c-e))
            points.append({"xy_m":q.tolist(),"old_inside_grade_m":old_z,"reopened_inside_m":b,
                           "reopened_outside_m":c,"actual_step_at_seam_m":closure})
        high=max(r["actual_step_at_seam_m"] for r in points)
        if high>.004:
            raise ValueError(f"原地形与接头有显著接缝 {label} {high:.5f}")
        rows.append({"id":label,"seam_crossings":len(points),"max_seam_step_m":high,
                     "ray_station_distance_to_boundary_m":delta,"controls":points})
    return rows


def drives(before,after):
    lines=[
        ("西夹道至园北路节点",[(373.80,466.7),(376.22,504.34),(376.907583,515.583164)]),
        ("西接向园北路西接口",[(376.907583,515.583164),(369.72,516.396)]),
        ("西接向园北路东接口",[(376.907583,515.583164),(383.93,514.726)]),
        ("东夹道至园北路东接口",[(483.80,490.6),(484.539676,502.442280),(500.42,500.5025)]),
    ]
    out=[]
    for title,r in lines:
        controls=[]
        for xy in traverse(r,pitch=.18):
            prior=before.at(xy)[0] is not None if before is not None else None
            at=after.at(xy)
            if at[0] is None or at[2]!=ASPHALT:
                raise ValueError(f"园北路旧路网轴线断点 {title} {xy} {at}")
            controls.append({"xyz_m":[*xy,at[0]],"baseline_terrain_present":prior,
                             "zone":at[3]})
        grade=np.array([p["xyz_m"] for p in controls])
        slopes=np.diff(grade[:,2])/np.linalg.norm(np.diff(grade[:,:2],axis=0),axis=1)
        out.append({"id":title,"continuous_controls":len(controls),"roadbed_missing_before":sum(not p["baseline_terrain_present"] for p in controls) if before is not None else None,
                    "local_average_display_slope_pct":100.*float((grade[-1,2]-grade[0,2])/np.linalg.norm(np.diff(grade[:,:2],axis=0),axis=1).sum()),
                    "largest_absolute_display_slope_pct":100.*float(abs(slopes).max()),"records":controls})
    return out


def wedge(before,after):
    field_right=[(373.01,405.54),(373.19,405.82),(373.39,405.703),(373.1,405.9),(373.45,406.1),(374.05,406.7)]
    field_left=[(364.55,407.4),(364.8,406.67),(365.08,407.27),(365.79,406.5)]
    check=[]
    for xy in field_right:
        b=after.at(xy)
        a=before.at(xy) if before is not None else b
        if b[2]!=PALE or b[3]!=101 or before is not None and (a[1]!=10 or abs(a[0]-b[0])>.002):
            raise ValueError(f"前景草尖回读未恢复相邻浅硬带 {xy} {a} {b}")
        check.append({"xy_m":xy,"old_class":a[1] if before is not None else None,"current_class":b[1],
                      "height_change_m":abs(a[0]-b[0]) if before is not None else None})
    left=[]
    for xy in field_left:
        b=after.at(xy)
        a=before.at(xy) if before is not None else b
        if a[2]!=ASPHALT or b[2]!=ASPHALT:
            raise ValueError(f"左侧本已连续的前景有不同底面 {xy}")
        left.append({"xy_m":xy,"initial_asphalt":True,"reopened_asphalt":True,"height_m":b[0]})
    return {"road_right_shallow_paver":check,"road_left_already_asphalt":left}


def review_final(scene,original_roadbed=None):
    """Validate the recovered road, route stations and shoulder roles after reopening."""
    after=Roadbed(scene)
    receipt=json.loads(scene["r14_road_edges_receipt"])
    objmap=entities(scene)
    roles=[]
    for row in receipt["new_r09_stubs"]:
        o=objmap[row["component_id"]]
        attrs=o.data.attributes
        size=len(o.data.polygons)
        labels=get(attrs[ZONE].data,"value",size,np.int32)
        codes=get(attrs[CODE].data,"value",size,np.int32)
        ids=get(attrs["r14_r09_parent_face"].data,"value",size,np.int32)
        hard=np.isin(codes,[2,14])
        if not np.all(labels[hard]==row["zone"]) or not np.all(labels[~hard]==0) or not np.all(ids>=0) or not hard.any() or hard.all():
            raise ValueError("园北路标为 R14 硬地的面与 R09 原路肩范围不符。")
        roles.append({"component_id":row["component_id"],"native_faces":size,"hard_faces":int(hard.sum()),
                      "soft_faces_retaining_R09_class":int((~hard).sum())})
    return {"saved_seam_samples":seam(original_roadbed,after),"roadway_connection_tests":drives(original_roadbed,after),
            "west_foreground_wedge":wedge(original_roadbed,after),"original_soft_margin_exemption":roles}


def main():
    plan=recipe()
    if sha(COPY)!=plan["trial_R14_sha256"]:
        raise ValueError("收边原样板输入改变。")
    s=load(COPY)
    before=Roadbed(s)
    old=footprints(s,plan)
    protected=protect(s)
    if "--build" in sys.argv:
        evidence=apply(s)
        if evidence!=apply(s):
            raise ValueError("同一收边方案重复调用回执不一。")
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT),relative_remap=False,compress=True)
    s=load(OUT)
    if protected!=protect(s):
        raise ValueError("早期原几何保护件改变。")
    data={"source_R14_sha256":sha(COPY),"saved_sha256":sha(OUT),"patch_manifest":json.loads(s["r14_road_edges_receipt"]),
          "retained_nontarget_triangle_and_vertex_records":compare(s,old),"exact_protected_original_objects":len(protected),
          **review_final(s,before)}
    write(REPORT,data)
    print("R14 EDGE REOPEN",[(r["id"],r["seam_crossings"],r["max_seam_step_m"]) for r in data["saved_seam_samples"]],
          [(r["id"],r["continuous_controls"]) for r in data["roadway_connection_tests"]],flush=True)


if __name__=="__main__":
    main()
