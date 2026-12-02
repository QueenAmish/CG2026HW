"""Read the five guest-room bedside paths and the rear communicating door."""

import bpy
import gzip
import json
import math
import sys
from mathutils import Vector
from pathlib import Path


ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parents[1]/"共享"))
from check_model import make_tree,point_z_error


ROUTES={
    "room_1_door_and_bedside":"F2-room1","room_2_door_and_bedside":"F2-room2",
    "room_3_door_and_bedside":"F2-room3","room_4_door_and_bedside":"F2-room4",
    "room_5_door_bedside_and_rear_door":"F3-room5",
}


def model_points(ob):
    return [ob.matrix_world@v.co for v in ob.data.vertices]


def sample(point, foot, forward, radius, obstacle, local, bounds, details):
    error=point_z_error(foot, point)
    if error is None or error>.030:
        details["conflicts"].append({"kind":"unsupported","local":local(point),"error_m":error})
    else:
        details["max_support_error_m"]=max(details["max_support_error_m"],error)
    d=Vector((-forward.y,forward.x,0)).normalized()
    for h in (.328,.64,1.48):
        offsets=[]
        for heading in (d,-d):
            x=obstacle.ray_cast(point+Vector((0,0,h)),heading,1.38)[3]
            offsets.append(float(x) if x is not None else 1.38)
        details["smallest_cross_section_sample_m"]=min(details["smallest_cross_section_sample_m"],sum(offsets))
        if min(offsets)<radius-.002:
            details["conflicts"].append({"kind":"insufficient_actual_clearance","local":local(point),
                                         "height":h,"sides_m":offsets,"required_half_width_m":radius})
            return
    xy=local(point)
    (u0,u1),(v0,v1)=bounds
    if u1-u0>v1-v0:
        on_side=u0+.25<xy[0]<u1-.25 and (0.09 < v0-xy[1] < .67 or .09 < xy[1]-v1 < .67)
    else:
        on_side=v0+.25<xy[1]<v1-.25 and (.09 < u0-xy[0] < .67 or .09 < xy[0]-u1 < .67)
    if on_side:
        details["bedside_probes"]+=1
    details["samples"]+=1


def run():
    saved=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    with gzip.open(ROOT/"site_model_input.json.gz","rt",encoding="utf-8") as src:
        transform=json.load(src)["transformation"]
    U,V,T=map(Vector,(transform["u"],transform["v"],transform["translation"]))

    def local(p):
        t=p.xy-T
        return [float(t.dot(U)),float(t.dot(V)),float(p.z)]

    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    bpy.context.window.scene=bpy.data.scenes[saved["scene"]]
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    objs=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    support=make_tree([o for o in objs if o.get("walk_role") in {"support","both"}],deps)
    all_obs=[o for o in objs if o.get("walk_role") in {"obstacle","both"} or o.get("role")=="door"]
    obstacle=make_tree(all_obs,deps)
    index={r["id"]:r for r in saved["paths"]}
    beds={obj["component_id"]:obj for obj in objs if obj["component_id"].endswith("-bed")}
    details={}
    for name,rid in ROUTES.items():
        r=index[name]
        coordinates=list(map(Vector,r["points"]))
        bed_coords=[local(v) for v in model_points(beds["BS-"+rid+"-bed"])]
        bounds=tuple((min(v[i] for v in bed_coords),max(v[i] for v in bed_coords)) for i in range(2))
        row={"room_id":rid,"path":name,"tested_half_width_m":r["clearance_m"],"bed_bounds_local":bounds,
             "conflicts":[],"bedside_probes":0,"max_probe_interval_m":.085,"samples":0,
             "smallest_cross_section_sample_m":2.76,"max_support_error_m":0}
        for a,b in zip(coordinates,coordinates[1:]):
            vec=b-a
            n=max(1,math.ceil(vec.length/.085))
            for j in range(n+1):
                sample(a+vec*j/n,support,vec,r["clearance_m"],obstacle,local,bounds,row)
        row["passed"]=not row["conflicts"] and row["bedside_probes"]>0
        details[rid]=row
    result={"passed":all(o["passed"] for o in details.values()),
            "status":"tested on the saved design candidate, not on the real guest accommodation",
            "f3_rear_portal_use":"communication with independently furnished F3-lobby wardrobe vestibule",
            "doors_in_clearance_geometry":True,
            "rooms":details}
    out=ROOT/"五间客房净空复核.json"
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for row in details.values():
        print(json.dumps(row,ensure_ascii=False))
    if not result["passed"]:
        raise ValueError("File has guest-room conflict or inaccessible bedside")


if __name__=="__main__":
    run()
