"""Read the final Blender mesh, test portals, capacity and the skylight interfaces."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"共享"))
from check_model import make_tree, point_z_error


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def attributed_tree(items):
    vertices,faces,owner=[],[],[]
    for ob in items:
        offset=len(vertices)
        vertices.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        faces.extend(tuple(offset+i for i in f.vertices) for f in ob.data.polygons)
        owner.extend([ob["component_id"]]*len(ob.data.polygons))
    return BVHTree.FromPolygons(vertices,faces),owner


def inspect(strict=True):
    manifest=read("model.json");base=read("campus_input.json");design=read("平面高程与房间对照.json")
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    meshes={ob["component_id"]:ob for ob in bpy.data.collections[manifest["collection"]].all_objects if ob.type=="MESH"}
    obstacles,names=attributed_tree([ob for ob in meshes.values() if ob.get("walk_role") in ("obstacle","both")])
    supports=make_tree([ob for ob in meshes.values() if ob.get("walk_role") in ("support","both")],
                       bpy.context.evaluated_depsgraph_get())
    polygon=base["frozen_plan"]["coordinates"][0][:-1]
    area=0.;xx=0.;yy=0.
    for (a,b),(c,d) in zip(polygon,polygon[1:]+polygon[:1]):
        k=a*d-b*c
        area+=k;xx+=(a+c)*k;yy+=(b+d)*k
    ox=xx/(3*area);oy=yy/(3*area)
    eu,ev=[polygon[2][i]-polygon[0][i] for i in range(2)]
    norm=math.hypot(eu,ev);eu/=norm;ev/=norm
    z=manifest["levels"][0]["floor_z_m"]
    def xyz(x,y,q):return Vector((ox+eu*x-ev*y,oy+ev*x+eu*y,q))

    tasks=[]
    for route in manifest["paths"]:
        coords=[Vector(pt) for pt in route["points"]]
        for i,p in enumerate(coords,1):
            error=point_z_error(supports,p)
            if error is None or error>.03:
                tasks.append({"path":route["id"],"station":i,"error_m":error})
        for i,(a,b) in enumerate(zip(coords,coords[1:]),1):
            diff=b-a
            if diff.length<1e-5:continue
            side=Vector((-diff.y,diff.x,0))
            if side.length:side.normalize()
            failures=Counter()
            for x in (0.,-route["clearance_m"],route["clearance_m"]):
                for tall in (.64,1.48):
                    pt,_,idx,_=obstacles.ray_cast(a+side*x+Vector((0,0,tall)),diff.normalized(),diff.length)
                    if pt is not None:failures[names[idx]]+=1
            if failures:tasks.append({"path":route["id"],"segment":i,"collision":dict(failures)})

    count_record={}
    for room,ref in design["capacity_records"].items():
        groups={c.split("/")[0] for c in meshes if c.startswith(f"room.{room}.seat.") and c.endswith("/upholstery")}
        count_record[room]={"seats":len(groups),"expected":ref["count"]}
        if len(groups)!=ref["count"]:
            tasks.append({"room":room,"seat_count":len(groups),"expected":ref["count"]})
    led=meshes["lecture.302.visible_fittings/display"]
    p=[led.matrix_world@v.co for v in led.data.vertices]
    u=[-ev*(v.x-ox)+eu*(v.y-oy) for v in p]
    meter=[max(u)-min(u),max(v.z for v in p)-min(v.z for v in p)]
    if max(abs(a-b) for a,b in zip(meter,(6.6,2.3625)))>.0005:
        tasks.append({"LED_screen_m":meter})

    bounds={c:attributed_tree([o])[0] for c,o in meshes.items() if c.startswith(("slab.L1","site.stair"))}
    gates=[]
    for name,sign in (("north",1),("south",-1)):
        samples=[]
        for x in (-.96,-.48,0.,.48,.96):
            for y in (14.48,14.55,14.585,14.595,14.64,14.88,15.214,15.40,15.62):
                tip=xyz(x,sign*y,z+.055)
                hits=[]
                for key,path in bounds.items():
                    hit=path.ray_cast(tip,Vector((0,0,-1)),.099)[0]
                    if hit is not None and abs(hit.z-z)<.018:hits.append(key)
                samples.append({"xy_local_m":[x,sign*y],"matching_parts":hits})
                if strict and len(hits)!=1:tasks.append({"entry":name,"samples":[x,sign*y],"support":hits})
        gates.append({"entrance":name,"count":len(samples),"points":samples})
    sculptures=[]
    for label,x in (("east",3.98),("west",-3.98)):
        rear=meshes["guardian."+label+".pedestal/limestone"]
        proud=max((rear.matrix_world@v.co).z for v in rear.data.vertices)
        relief=meshes["guardian."+label+".body/sculpture"]
        body=attributed_tree([relief])[0]
        checked=[]
        for dx,dy in ((-.158,.229),(.159,.229),(.167,-.134),(-.167,-.134)):
            hit=body.ray_cast(xyz(x+dx,18.91+dy,proud-.045),Vector((0,0,1)),.16)[0]
            gap=None if not hit else hit.z-proud
            checked.append(gap)
        if len([x for x in checked if x is not None and x<=.018])<3:
            tasks.append({"guardian":label,"contact_gaps_m":checked})
        sculptures.append({"guardian":label,"body_to_plinth_m":checked})
    wheels=attributed_tree([meshes["atrium.grand_piano/metal"]])[0]
    wheel_heights=[]
    for x,y in ((-.593,-.56),(.595,-.56),(-.37,1.08)):
        for offset in (-.025,.023):
            point=wheels.ray_cast(xyz(1.87+x+offset,1.82+y,z-.03),Vector((0,0,1)),.052)[0]
            wheel_heights.append(None if point is None else point.z-z)
    if any(v is None or abs(v)>.004 for v in wheel_heights):
        tasks.append({"piano_wheel_contact_m":wheel_heights})
    cover=attributed_tree([meshes["atrium.grand_piano/mullion"]])[0]
    lid_heights=[]
    for x in (-.50,.29):
        point=cover.ray_cast(xyz(1.87+x,1.87,z+2.2),Vector((0,0,-1)),1.5)[0]
        lid_heights.append(None if point is None else point.z-z)
    if None in lid_heights or lid_heights[1]-lid_heights[0]<.43:
        tasks.append({"piano_lid_height_m":lid_heights})
    ring=attributed_tree([ob for ob in meshes.values() if ob.get("role")=="roof"])[0]
    roof=[]
    for r in (.5,5.,8.20,8.38,8.47,9.,13.8):
        for a in (0.,.785,1.5708,2.356,3.14159,3.92699,4.71238,5.4978):
            p=ring.ray_cast(xyz(r*math.cos(a),r*math.sin(a),27.),Vector((0,0,-1)),4.0)[0]
            if p is None:tasks.append({"roof_gap":{"r":r,"rad":a}})
            roof.append(None if p is None else p.z)
    result={"passed":not tasks,"source_model":manifest["design_id"],"capacity":count_record,
            "LED_net_size_m":meter,"thresholds":gates,"guardian_plinth_connections":sculptures,
            "piano_floor_contact_m":wheel_heights,"piano_lid_cross_section_m":lid_heights,
            "roof_rays":len(roof),"missing_roof_rays":sum(p is None for p in roof),"issues":tasks}
    (HERE/"场馆专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"screen":meter,"issues":tasks},ensure_ascii=False))
    if strict and tasks: raise RuntimeError("场馆专项测试尚有未解决点")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--diagnose",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    inspect(not args.diagnose)
