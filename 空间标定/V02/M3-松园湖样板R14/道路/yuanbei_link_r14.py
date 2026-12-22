"""Join the two R14 Yuanbei stubs with the intervening R09 saved ground."""

import gzip
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r13 import get, log_key, visible
from road_r14 import CODE, ZONE, faces, form
from road_edges_r14 import native_stitch, keep_zone


REVISION="R14-YUANBEI-TRAVERSE-01"
PLAN=HERE/"园北路中段裁接.json.gz"
ASPHALT="R12 · 沥青 · 细粒密配"
COMPONENT="R14/ROAD/YUANBEI/MID"
HARD={1,2,7,8,9,14,15,47,100,123,201,203,204,213}
AREAS={1:{"destination_code":2,"destination_material":ASPHALT,"zone":111}}


def recipe():
    with gzip.open(PLAN,"rt",encoding="utf-8") as f:
        value=json.load(f)
    if value["revision"]!=REVISION:
        raise ValueError("园北路中段裁接方案版本异常。")
    return value


def native_mesh(plan):
    m={i:(c,role) for i,c,role,_ in plan["native_triangles"]}
    input_faces=[[i,2 if role=="asphalt" else 14 if role=="pale" else c,p]
                 for i,c,role,p in plan["native_triangles"]]
    mesh,num=native_stitch({"id":"园北路中段","zone":111,"faces":input_faces})
    original=get(mesh.attributes["r14_r09_parent_face"].data,"value",num,np.int32)
    code=np.array([m[i][0] for i in original],dtype=np.int32)
    labels=np.array([111 if m[i][1]=="asphalt" else 112 if m[i][1]=="pale" else 0 for i in original],dtype=np.int32)
    mesh.attributes[CODE].data.foreach_set("value",code)
    mesh.attributes[ZONE].data.foreach_set("value",labels)
    mesh.update()
    return mesh,{"actual_new_triangles":num,"native_asphalt_triangles":int((labels==111).sum()),
                 "native_shallow_hard_triangles":int((labels==112).sum()),"original_soil_triangles":int((labels==0).sum())}


def apply(scene):
    if scene.get("r14_yuanbei_revision")==REVISION:
        return json.loads(scene["r14_yuanbei_receipt"])
    if scene.get("r14_road_edges_revision")!="R14-ROAD-EDGES-02":
        raise ValueError("园北路中段接在两个已验收短接头之后。")
    by_id={log_key(o):o for o in scene.objects if visible(o)}
    plan=recipe()
    built=[]
    for r in plan["existing_ground_reclass"]:
        o=by_id[r["id"]]
        candidate,readout=form(o,r,AREAS)
        keep_zone(candidate,AREAS)
        built.append((o,candidate,readout))
    mesh,report=native_mesh(plan)
    receipt={"revision":REVISION,"component_id":COMPONENT,"native_r09_source_sha256":plan["R09_tin_sha256"],
             "existing_top_carrier_changes":[r[2] for r in built],"new_native_surface":report,"areas_m2":plan["areas"],
             "planting_exclusion":plan["planting_exclusion"],"original_soft_edge":plan["original_soft_edge"],
             "length_m":plan["length_m"],"source_way":plan["source_way"],"west_node_xy_m":plan["west_node_xy_m"],
             "east_node_xy_m":plan["east_node_xy_m"],"predicted_native_overlap_m2":plan["native_projected_overlap_m2"]}
    serialized=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    for obj,data,_ in built:
        obj.data=data
    carrier=bpy.data.objects.new("R14 · 园北路两接头之间的原面",mesh)
    collection=by_id["R14/ROAD/YUANBEI/W"].users_collection[0]
    collection.objects.link(carrier)
    carrier["component_id"]=COMPONENT
    carrier["part_id"]="SYSU-SC-R14-ROAD-CONNECTION"
    carrier["geometry_revision"]=REVISION
    carrier["source_status"]="R09 measured model geometry, photo-estimated road class"
    scene["r14_yuanbei_revision"]=REVISION
    scene["r14_yuanbei_receipt"]=serialized
    bpy.context.view_layer.update()
    return receipt


def seams(grade):
    paths=[("西原接头 X384.11",0,384.11,np.linspace(512.85,516.85,47)),
           ("东原北裁边 Y504.4",1,504.4,np.linspace(469.2,482.1,61))]
    checked=[]
    for name,axis,value_axis,stations in paths:
        readings=[]
        for s in stations:
            xy=np.array([s,s])
            xy[axis]=value_axis
            n=np.zeros(2)
            n[axis]=.012
            rows=[grade.at(xy+i*n) for i in (-2,-1,1,2)]
            if any(h[0] is None or h[1] not in HARD for h in rows):
                raise ValueError(f"园北路中段硬地跨缝不连续 {name} {xy.tolist()} {rows}")
            a,b,c,d=[h[0] for h in rows]
            step=abs((2*b-a)-(2*c-d))
            if step>.004:
                raise ValueError(f"园北路中段两侧高程衔接 {name} {step:.6f} m")
            readings.append({"xy_m":xy.tolist(),"north_or_east_z_m":c,"south_or_west_z_m":b,"calculated_step_m":step})
        checked.append({"name":name,"cross_seam_controls":len(readings),"max_step_m":max(x["calculated_step_m"] for x in readings),
                        "points":readings})
    return checked


def review_final(scene):
    """Read the current saved scene's continuous pavement, source grades and seams."""
    from verify_r14 import Roadbed
    plan=recipe()
    receipt=json.loads(scene["r14_yuanbei_receipt"])
    carrier=next(o for o in scene.objects if log_key(o)==COMPONENT)
    if carrier.type!="MESH" or carrier.hide_render:
        raise ValueError("园北路原面在总装中不可见。")
    count=len(carrier.data.polygons)
    code=get(carrier.data.attributes[CODE].data,"value",count,np.int32)
    zone=get(carrier.data.attributes[ZONE].data,"value",count,np.int32)
    parent=get(carrier.data.attributes["r14_r09_parent_face"].data,"value",count,np.int32)
    expected={idx:(code,111 if role=="asphalt" else 112 if role=="pale" else 0) for idx,code,role,_ in plan["native_triangles"]}
    if any((c,tag)!=expected[src] for c,tag,src in zip(code,zone,parent,strict=True)):
        raise ValueError("园北路原地表角色或植被保护编号在保存时漂移。")
    grade=Roadbed(scene)
    profile=plan["source_surface_and_road_profiles"]
    a,b=[np.asarray(k) for k in (plan["west_node_xy_m"],plan["east_node_xy_m"])]
    raster=np.linspace(a,b,profile["stations"])
    center=[]
    asphalt=[]
    for x,y in raster:
        z,kind,material,label,_=grade.at((x,y))
        if z is None or kind not in HARD:
            raise ValueError(f"园北路冻结线在已保存硬地中断 {x:.4f} {y:.4f}")
        center.append({"xyz_m":[float(x),float(y),z],"surface_code":kind,"zone":label})
    for x,y,original in profile["controls_xy_z_m"]:
        z,kind,material,label,_=grade.at((x,y))
        if z is None or material!=ASPHALT or abs(z-original)>.004:
            raise ValueError(f"园北路北侧原车行带无法贯通或偏离原抬坡 {x:.4f} {y:.4f} {z} {kind} {material}")
        asphalt.append({"xyz_m":[x,y,z],"source_height_delta_m":abs(z-original),"zone":label})
    return {"revision":receipt["revision"],"whole_frozen_alignment_m":plan["length_m"],
            "class_preserving_native_triangles":count,"soil_exempt_from_planting_mask":int((zone==0).sum()),
            "center_hard_surface_controls":len(center),"asphalt_strip_controls":len(asphalt),
            "max_existing_surface_grade_delta_m":max(a["source_height_delta_m"] for a in asphalt),
            "actual_join_seams":seams(grade),"center_probes":center,"asphalt_probes":asphalt}
