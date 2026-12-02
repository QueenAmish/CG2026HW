"""Inspect the actual saved meshes behind the 503 model and all named approach paths."""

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


def dump(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def obstacle_tree(objects):
    vert,faces,owner=[],[],[]
    for ob in objects:
        start=len(vert)
        vert.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        faces.extend(tuple(start+i for i in f.vertices) for f in ob.data.polygons)
        owner.extend([ob["component_id"]]*len(ob.data.polygons))
    return BVHTree.FromPolygons(vert,faces),owner


def support_hits(component_tree, xyz, reach=.24):
    origin=Vector(xyz)+Vector((0,0,.08))
    hits=[]
    for key,tree in component_tree.items():
        point,_,_,_=tree.ray_cast(origin,Vector((0,0,-1)),reach)
        if point is not None:
            hits.append((key,point.z))
    return sorted(hits,key=lambda a:-a[1])


def inspect(strict=False):
    model=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    collection=bpy.data.collections[model["collection"]]
    items={ob["component_id"]:ob for ob in collection.all_objects if ob.type=="MESH"}
    obstacles,owner=obstacle_tree([ob for ob in items.values() if ob.get("walk_role") in ("obstacle","both")])
    supports=make_tree([ob for ob in items.values() if ob.get("walk_role") in ("support","both")],
                       bpy.context.evaluated_depsgraph_get())
    surf={ob["component_id"]:BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
                                                 [tuple(f.vertices) for f in ob.data.polygons])
          for ob in items.values() if ob.get("walk_role")=="support" and ob["component_id"].startswith(("floor.L1","site."))}
    problems=[]; threshold=[]
    for route in model["paths"]:
        coords=[Vector(p) for p in route["points"]]
        for i,p in enumerate(coords):
            err=point_z_error(supports,p)
            if err is None or err>.03:
                problems.append({"id":route["id"],"station":i+1,"xyz":list(p),"support_error_m":err})
        for i,(a,b) in enumerate(zip(coords,coords[1:])):
            d=b-a
            if d.length<1e-6:
                continue
            side=Vector((-d.y,d.x,0))
            if side.length:
                side.normalize()
            hits=Counter()
            for width in (-route["clearance_m"],0.,route["clearance_m"]):
                for dz in (.64,1.48):
                    p,_,idx,dist=obstacles.ray_cast(a+side*width+Vector((0,0,dz)),d.normalized(),d.length)
                    if p is not None:
                        hits[owner[idx]]+=1
            if hits:
                problems.append({"id":route["id"],"segment":i+1,"xy":list(b)[:2],"hit":dict(hits)})
            if abs(d.z) < .024 and route["id"].startswith(("plaza_to","south_lane")) and i>=len(coords)-7:
                for j in range(1,max(3,int(d.length/.045))):
                    p=a.lerp(b,j/max(3,int(d.length/.045)))
                    hits=support_hits(surf,p)
                    matches=[row for row in hits if abs(p.z-row[1])<=.014]
                    threshold.append({"route":route["id"],"xyz":list(p),"level_match":len(matches)})
    roof_surface=make_tree([ob for ob in items.values() if ob.get("role")=="roof"],
                          bpy.context.evaluated_depsgraph_get())
    input_data=json.loads((HERE/"campus_input.json").read_text(encoding="utf-8"))
    ring=input_data["frozen_plan"]["coordinates"][0]
    pivot=[sum(p[i] for p in ring[1:12])/11 for i in range(2)]
    direction=[ring[1][i]-ring[4][i] for i in range(2)]
    length=math.hypot(*direction)
    ax,ay=[v/length for v in direction]
    roof_junctions=[]
    for u in (31.00,31.25,31.50,31.75):
        for v in (-9.75,-7.8,-3.4,0.25,4.6,6.25,7.65):
            p=(pivot[0]+ax*u-ay*v,pivot[1]+ay*u+ax*v,42.0)
            hit=roof_surface.ray_cast(Vector(p),Vector((0,0,-1)),9.4)[0]
            roof_junctions.append({"architectural_xy":[u,v],"roof_z_m":None if hit is None else hit.z})
            if hit is None:
                problems.append({"uncovered_roof_connection":[u,v]})
    expected_base=json.loads((HERE/"几何对照与接地.json").read_text(encoding="utf-8"))
    base_record=expected_base["site"]
    names={ob["component_id"].split("/")[0] for ob in items.values() if ob["component_id"].startswith("lecture.233.seat.row")}
    movable={ob["component_id"].split("/")[0] for ob in items.values() if ob["component_id"].startswith("lecture.433.seat.place")}
    if len(names)!=190:
        problems.append({"seat_components":len(names),"expected":190})
    if len(movable)!=70:
        problems.append({"433_seat_components":len(movable),"expected":70})
    if strict:
        for t in threshold:
            if t["level_match"]!=1:
                problems.append(t)
    result={"passed":not problems,"locked_positions":[r["expected_xyz"] for r in model["control_points"]],
            "actual_233_seats":len(names),"actual_433_seats":len(movable),"portal_threshold_sampling":threshold,
            "portal_threshold_counts":dict(Counter(row["level_match"] for row in threshold)),
            "roof_junctions":roof_junctions,"display_site_earthwork":base_record,"issues":problems}
    dump(HERE/"专项实读.json",result)
    print(json.dumps({"thresholds":result["portal_threshold_counts"],"issues":problems},ensure_ascii=False))
    if strict and problems:
        raise ValueError("永芳堂专项复验有未通过的检查")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    inspect(args.strict)
