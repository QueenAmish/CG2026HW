from pathlib import Path
from itertools import pairwise
import gzip
import hashlib
import json
import math
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from exterior_415 import ENTRY, facet

def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))
plan=read("开工图坐标.json")
model=read("model.json")
frame=plan["frame_world"]
parts=bpy.data.collections["Campus_Model"]
objects={o["component_id"]:o for o in parts.all_objects if o.type=="MESH"}
coords=frame["xy0_m"]
U=frame["positive_u"]
V=frame["positive_v"]

def xyz(x,y,z):
    return Vector((coords[0]+U[0]*x+V[0]*y,coords[1]+U[1]*x+V[1]*y,z))

def tree(objects):
    vs=[]
    fs=[]
    names=[]
    for o in objects:
        start=len(vs)
        vs.extend(o.matrix_world @ v.co for v in o.data.vertices)
        fs.extend(tuple(i+start for i in p.vertices) for p in o.data.polygons)
        names.extend([o.get("component_id",o.name)]*len(o.data.polygons))
    return BVHTree.FromPolygons(vs,fs),names

def vertical(o,u,v,top=20):
    if o is None:
        return None
    b,n=o
    p,_,i,_=b.ray_cast(xyz(u,v,top),Vector((0,0,-1)),20)
    return (round(p.z,6),n[i]) if p is not None else None

obstacles,ids=tree(o for o in objects.values() if o.get("walk_role") in ("obstacle","both"))
supports,support_ids=tree(o for o in objects.values() if o.get("walk_role") in ("support","both"))
shell,_=tree(o for o in objects.values() if o.name.startswith("A.") and o.name.endswith(".MASONRY"))
levels={r["id"]:r["floor_z_m"] for r in model["levels"]}
gate_issues=[]
for r in model["room_gates"]:
    u,v=r["xy_uv_m"]
    z=levels[r["level"]]
    sign=r["inward_sign"]
    for h in (.62,1.43):
        for off in (0,-.145,.145):
            start=xyz(u+off,v-.42*sign,z+h)
            end=xyz(u+off,v+.31*sign,z+h)
            hit,_,i,_=obstacles.ray_cast(start,(end-start).normalized(),(end-start).length)
            if hit is not None:
                gate_issues.append({"id":r["id"],"obstruction":ids[i],"height":h,"side":off})
    for yy in [v-.41*sign,v+.31*sign]:
        p,_,i,_=supports.ray_cast(xyz(u,yy,z+.06),Vector((0,0,-1)),.22)
        if p is None or abs(p.z-z)>.029:
            gate_issues.append({"id":r["id"],"surface":support_ids[i] if p is not None else None})

overhead,overhead_ids=tree(o for o in objects.values()
                           if o.get("walk_role") in ("support","obstacle","both")
                           and o.get("display_group")!="Site")
overhead_close=[]
for route in model["paths"]:
    for i,v in enumerate(route["points"]):
        uv=Vector(v)
        h,_,j,_=overhead.ray_cast(uv+Vector((0,0,.11)),Vector((0,0,1)),1.90)
        if h is not None:
            overhead_close.append({"route":route["id"],"station":i+1,"headroom_m":round(h.z-uv.z,5),
                                   "component":overhead_ids[j]})

poly=plan["candidate_wall_uv_m"]
window_groups={"N":"north","E":"east","S":"south","W":"west"}
apertures=[]
for a,b in zip(poly,poly[1:]+poly[:1]):
    side,length,point,along=facet(a,b)
    if length < (13 if side in "EW" else 4.35):
        continue
    for center in plan["bays_uv_m"][window_groups[side]]:
        spot=along(center)
        if .95 < spot < length-.95:
            for level,z in levels.items():
                start,end=xyz(*point(spot,z+1.90,.096)),xyz(*point(spot,z+1.90,-.54))
                h,_,_,_=shell.ray_cast(start,(end-start).normalized(),(end-start).length)
                apertures.append((side,level,center,h is None))
door_holes=[]
for a,b in zip(poly,poly[1:]+poly[:1]):
    side,length,p,along=facet(a,b)
    raw,width,height=ENTRY[side]
    spot=along(raw)
    if width/2+.20<spot<length-width/2-.20 and (length>=8 or side in "EW"):
        start,end=xyz(*p(spot,levels["L1"]+1.06,.12)),xyz(*p(spot,levels["L1"]+1.06,-.61))
        h,_,_,_=shell.ray_cast(start,(end-start).normalized(),(end-start).length)
        door_holes.append({"direction":side,"clear_shell_opening":h is None})

bust_key=next(k for k in ("DARWIN.BUST.TRIPO","DARWIN.BUST.HAND_SCULPTED") if k in objects)
sculpt,sculpt_name=tree([objects[bust_key]])
base,base_name=tree([objects["DARWIN.PEDESTAL.CARVED_SUPPORT"]])
statue=[]
bearing_file=ROOT/"Tripo达尔文像_处理与落座.json"
registered=read(bearing_file.name)["registered_bearing_samples"] if bearing_file.exists() and bust_key.endswith(".TRIPO") else []
points=[x["uv"] for x in registered] or [(47.35,24.08),(47.53,24.12),(47.17,24.06),(47.61,24.10),(47.31,24.21)]
for u,v in points:
    plinth=vertical((base,base_name),u,v)
    contact=sculpt.ray_cast(xyz(u,v,15.5),Vector((0,0,1)),3.3)[0]
    if plinth and contact is not None:
        statue.append({"uv":[u,v],"pedestal_top_m":plinth[0],"bust_underside_m":round(contact.z,6),
                        "signed_clearance_m":round(contact.z-plinth[0],6)})
if registered and (len(statue)!=len(registered) or any(not -.03<=x["signed_clearance_m"]<=0 for x in statue)):
    raise ValueError(f"Final bust bearing samples outside registered tolerance: {statue}")
mesh=objects[bust_key].data
material_check=all(mat and not any(node.type=="TEX_IMAGE" for node in mat.node_tree.nodes)
                   for mat in mesh.materials)
bust_geometry={"vertices":len(mesh.vertices),"faces":len(mesh.polygons),"materials":len(mesh.materials),
               "neutral_no_image_textures":material_check,"bearing_points":len(statue),
               "maximum_absolute_bearing_difference_m":max(abs(x["signed_clearance_m"]) for x in statue)}

def other(p):
    with bpy.data.libraries.load(str(p),link=False) as (src,dst):
        dst.collections=["Campus_Model"]
    return dst.collections[0]

def site_for(coll):
    return tree(o for o in coll.all_objects if o.type=="MESH" and
                o.get("walk_role") in ("support","both") and o.get("role") in ("site","stair","plaza"))
ours=site_for(parts)
with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as src:
    terrain=json.load(src)
frozen=BVHTree.FromPolygons(terrain["vertices"],terrain["faces"],all_triangles=True),["V01 冻结地形"]*len(terrain["faces"])
args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
joins={}
if len(args)==2:
    nearby408=site_for(other(Path(args[0])))
    nearby427=site_for(other(Path(args[1])))
    def check_join(coll,points):
        result=[]
        for u,v in points:
            here=vertical(ours,u,v,20)
            there=vertical(coll,u,v,20)
            original=vertical(frozen,u,v,20)
            result.append({"uv_415":[u,v],"415":here,"neighbor":there,"baseline":original,
                           "walk_z_m":(here or there or original or (None,))[0]})
        hits=[round(row["415"][0]-row["neighbor"][0],6) for row in result if row["415"] and row["neighbor"]]
        borders=[abs(row["415"][0]-row["baseline"][0]) for row in result
                 if row["415"] and row["baseline"] and (abs(row["uv_415"][0]+8.5)<.26 or abs(row["uv_415"][1]+29)<.11)]
        jumps=[abs(q["walk_z_m"]-p["walk_z_m"]) for p,q in pairwise(result)
               if p["walk_z_m"] is not None and q["walk_z_m"] is not None]
        return {"readback":result,"sample_count":len(result),
                "uncovered_count":sum(row["walk_z_m"] is None for row in result),"direct_overlap_count":len(hits),
                "overlap_disagreement_m":max(map(abs,hits),default=0),
                "own_boundary_to_baseline_max_m":round(max(borders,default=0),6),
                "largest_vertical_change_sampling_m":round(max(jumps,default=0),6)}
    joins["408_South_Path"]=check_join(nearby408,[(30.069,round(-27.0-.25*i,4)) for i in range(49)])
    joins["427_West_Shared_Road"]=check_join(nearby427,[(round(-3.75-.25*i,4),-5.8) for i in range(56)])
    joins["neighbor_files"]={n:{"file":Path(a).name,"sha256":hashlib.sha256(Path(a).read_bytes()).hexdigest()}
                             for n,a in zip(("408","427"),args)}
data={
   "saved_blend_sha256":hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest(),
      "room_gate_count":len(model["room_gates"]),"gate_issues":gate_issues,
   "ceiling_clearance_under_2_01m":overhead_close,
   "facade_mesh_clearance":{
      "window_axis_clearance_count":sum(t[3] for t in apertures),"considered":len(apertures),
      "blocked": [t for t in apertures if not t[3]],"entrance_axis_shell_cutout":door_holes,
   },
   "same_object_bust_component":bust_key,
   "same_object_bust_geometry":bust_geometry,
   "same_object_bust_plinth_survey":statue,
   "neighbor_join":joins,
}
(ROOT/"415保存网格专项回读.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Gate issues",gate_issues); print("Overhead low",overhead_close)
print("Facades",data["facade_mesh_clearance"])
print("Statue",statue)
for tag,item in joins.items():
    if "sample_count" in item:
        print(tag,{k:v for k,v in item.items() if k!="readback"})
