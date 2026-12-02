"""Reopen saved 583 and report every route fault with the actual hit component."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def namespace():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=ROOT/"专项回读.json")
    return p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])


def build_tree(objects,basis):
    pts=[]
    faces=[]
    names=[]
    indices=[]
    for o in objects:
        data=o.data
        index=len(pts)
        coords=[o.matrix_world@v.co for v in data.vertices]
        for row in coords:
            delta=row-basis[0]
            pts.append((delta.dot(basis[1]),delta.dot(basis[2]),row.z))
        for f in data.polygons:
            faces.append(tuple(i+index for i in f.vertices))
        names.append(o["component_id"])
        indices.extend([len(names)-1]*len(data.polygons))
    tree=BVHTree.FromPolygons(pts,faces,all_triangles=False,epsilon=0.)
    return tree,names,indices


def query(tree,o,d,dist):
    b,ids,ix=tree
    p,n,i,l=b.ray_cast(o,d,dist)
    return None if p is None else {"hit":[float(q) for q in p],"id":ids[ix[i]],"distance":float(l)}


def inspect(model,objects):
    basis=model["design_representation"]["basis"]
    axes=(Vector((*basis["origin"],0)),Vector((*basis["x_hat"],0)),Vector((*basis["y_hat"],0)))
    solid=build_tree([x for x in objects if x.get("walk_role") in {"obstacle","both"}],axes)
    floor=build_tree([x for x in objects if x.get("walk_role") in {"support","both"}],axes)
    faults=[]
    misses=[]
    surveyed=[]
    support_count=sweeps=0
    max_error=0.
    for route in model["paths"]:
        k=route["id"]
        points=[Vector(t) for t in route["local_geometry_points"]]
        for i,p in enumerate(points):
            q=query(floor,p+Vector((0,0,.08)),Vector((0,0,-1.)),.25)
            err=None if q is None else p.z-q["hit"][2]
            if err is None or abs(err)>.03:
                misses.append({"route":k,"at":i,"local_xyz":list(p),"offset":err,"target":q})
            else:
                max_error=max(max_error,abs(err))
            support_count+=1
        for i,(a,b) in enumerate(zip(points[:-1],points[1:])):
            d=b-a
            if d.length<1.e-5:
                continue
            side=Vector((-d.y,d.x,0))
            if side.length:
                side.normalize()
            found=[]
            for shoulder in (-route["clearance_m"],0.,route["clearance_m"]):
                for h in (.64,1.48):
                    o=a+shoulder*side+Vector((0.,0.,h))
                    k2=query(solid,o,d.normalized(),d.length)
                    if k2:
                        found.append({"clearance_z":h,"side":shoulder,"target":k2})
                    sweeps+=1
            if found:
                faults.append({"route":k,"segment":i,"start":list(a),"end":list(b),"hits":found})
    for row in model["site_contacts"]:
        p=Vector(row["local_xyz_m"])
        q=query(floor,p+Vector((0,0,.08)),Vector((0,0,-1.)),.25)
        err=None if q is None else p.z-q["hit"][2]
        if err is None or abs(err)>.03:
            misses.append({"route":row["id"],"at":0,"local_xyz":list(p),"offset":err,"target":q})
        surveyed.append({"id":row["id"],"expected":list(p),"hit":q,"offset_m":err})
    return {"foot_probe_count":support_count,"path_obstruction_rays":sweeps,"maximum_good_foot_difference_m":max_error,
            "support_faults":misses,"clearance_faults":faults,"wall_site_contacts":surveyed}


def geometry_review(objects,model):
    all_o={o.get("component_id"):o for o in objects}
    counts=Counter(o.get("role") for o in objects)
    all_volume={}
    for cid in ["A101-tiered-floor","A1-up-stairs","B1-up-stairs","C1-up-stairs","portico-columns",
                "portico-vault-and-band","B-roof-primary","C-roof-primary","B-skylight","C-skylight",
                "east-grand-stairs","A-B-south-connection","A-C-north-connection"]:
        o=all_o[cid]
        bm=bmesh.new()
        bm.from_mesh(o.data)
        health=sum(not e.is_manifold for e in bm.edges)
        all_volume[cid]={"nonmanifold_saved_edges":health,"verts":len(bm.verts),"faces":len(bm.faces)}
        bm.free()
    return {
        "objects":len(objects),"faces":sum(len(o.data.polygons) for o in objects),
        "verts":sum(len(o.data.vertices) for o in objects),"roles":dict(counts),
        "levels":len(model["levels"]),"room_count":len(model["rooms"]),"selected_solid_shells":all_volume,
        "window_apertures":["A1 east main","B1 south","B south round","C west","C north round"],
        "inspected_materials_without_images":not any(n.type=="TEX_IMAGE" for m in bpy.data.materials
                    if m.node_tree for n in m.node_tree.nodes),
    }


def check_special(objects,model):
    all_o={o["component_id"]:o for o in objects}
    basis=model["design_representation"]["basis"]
    axes=(Vector((*basis["origin"],0)),Vector((*basis["x_hat"],0)),Vector((*basis["y_hat"],0)))
    down=Vector((0.,0.,-1.))
    deck=build_tree([all_o["A101-tiered-floor"]],axes)
    east=build_tree([all_o["east-grand-stairs"]],axes)
    columns=build_tree([all_o["portico-columns"]],axes)
    chair_errors=[]
    z0=model["levels"][0]["floor_z_m"]
    for i in range(12):
        y=-29.96+1.095*i
        xdata=[6.73+(15.54-6.73)*k/13 for k in range(14)]+[17.55+(23.54-17.55)*k/9 for k in range(10)]
        expected=z0-.113*min(11,max(0,math.floor((-y-16.70)/1.17)+1))
        for x in xdata:
            for du in [-.227,.227]:
                q=query(deck,Vector((x+du,y,expected+.052)),down,.18)
                chair_errors.append(None if q is None else abs(q["hit"][2]-expected))
    contact=[]
    for y in (-13.25,-4.31,4.71,13.41):
        x=29.50+3.02*(1.-(y/20.65)**2)-.79
        for radius in (0.,.19,.45):
            for angle in (0.,1.57079633,3.14159265,4.71238898) if radius else (0.,):
                a=x+radius*math.cos(angle)
                b=y+radius*math.sin(angle)
                q=query(east,Vector((a,b,z0+.09)),down,.27)
                p=query(columns,Vector((a,b,z0-.12)),Vector((0.,0.,1.)),.27)
                contact.append(None if q is None or p is None else p["hit"][2]-q["hit"][2])
    terrain=all_o["site-locally-graded"]
    terrain_points=[]
    for vertex in terrain.data.vertices:
        row=terrain.matrix_world@vertex.co
        spot=row-axes[0]
        if spot.dot(axes[1])>37:
            terrain_points.append((spot.dot(axes[1]),spot.dot(axes[2]),row.z))
    peer_load=read(ROOT/"邻栋场地接口.json")["records"]
    peers=[]
    for peer in peer_load:
        pts=[tuple(p) for t in peer["neighbor_support_triangles_local_xyz"] if len(t)==3 for p in t]
        tree=BVHTree.FromPolygons(pts,[(i,i+1,i+2) for i in range(0,len(pts),3)],all_triangles=True)
        dif=[]
        for x,y,z in terrain_points:
            if not (y>14 if peer["campus_number"]=="586" else y<-14):
                continue
            spot=(x,y,z+.78)
            if tree.ray_cast(spot,down,1.6)[0] is not None:
                # Source and independently saved float32 vertices can straddle the micrometre clip guard.
                continue
            candidates=[]
            for i in range(12):
                ang=i*math.tau/12
                q=tree.ray_cast((x+.0012*math.cos(ang),y+.0012*math.sin(ang),z+.78),down,1.6)[0]
                if q is not None:
                    candidates.append(abs(float(q.z)-z))
            if candidates:
                dif.append(min(candidates))
        peers.append({"campus_number":peer["campus_number"],"samples_just_outside_clipped_edge":len(dif),
                      "max_display_z_difference_m":max(dif) if dif else None})
    return {
        "A101_seat_count":len(chair_errors)//2,
        "A101_both_feet_probes":len(chair_errors),"A101_unsupported_feet":chair_errors.count(None),
        "A101_foot_z_max_difference_m":max((x for x in chair_errors if x is not None),default=None),
        "four_column_base_checks":len(contact),"unseated_column_probes":contact.count(None),
        "column_base_to_walking_surface_m":[min(x for x in contact if x is not None),max(x for x in contact if x is not None)],
        "peer_model_terrain_contact":peers
    }


def main():
    args=namespace()
    model=read(ROOT/"model.json")
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    o=[p for p in bpy.data.collections["Campus_Model"].all_objects if p.type=="MESH"]
    routes=inspect(model,o)
    outcome={"passed":not routes["support_faults"] and not routes["clearance_faults"],
             "blend_sha256":hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest(),
             "geometry":geometry_review(o,model),"special_features":check_special(o,model),"analysis":routes}
    args.output.write_text(json.dumps(outcome,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SUPPORT",len(routes["support_faults"]),"CLEARANCE",len(routes["clearance_faults"]),"RESULT",args.output)


if __name__=="__main__":
    main()
