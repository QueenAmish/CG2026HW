"""Read the saved 277 mesh to audit apertures, footings, fine connections and footprint."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT.parents[1]/"共享"))
from build124 import ENTRY_E_Y, ENTRY_X, PROJECTING, PX1, Z, edge_basis, local, world
from check_model import make_tree


def edge_loop(obj,z):
    edges=Counter()
    for face in obj.data.polygons:
        ids=list(face.vertices)
        if all(abs((obj.matrix_world@obj.data.vertices[i].co).z-z)<.0001 for i in ids):
            edges.update(tuple(sorted((a,b))) for a,b in zip(ids,ids[1:]+ids[:1]))
    boundary=[pair for pair,n in edges.items() if n==1]
    neighbors={}
    for a,b in boundary:
        neighbors.setdefault(a,[]).append(b)
        neighbors.setdefault(b,[]).append(a)
    start=min(neighbors)
    vertex,prev=start,None
    ordered=[]
    while vertex not in ordered:
        ordered.append(vertex)
        nxt=next(v for v in neighbors[vertex] if v!=prev)
        prev,vertex=vertex,nxt
    return [list(obj.matrix_world@obj.data.vertices[i].co)[:2] for i in ordered]


def area(poly):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))/2


def boundary_edges(obj):
    edges=Counter()
    for p in obj.data.polygons:
        ids=list(p.vertices)
        edges.update(tuple(sorted((a,b))) for a,b in zip(ids,ids[1:]+ids[:1]))
    return sum(count!=2 for count in edges.values())


def direct_ray(tree,a,b):
    a,b=Vector(a),Vector(b)
    d=b-a
    return tree.ray_cast(a,d.normalized(),d.length)[0]


def datum_tree():
    with np.load(ROOT/"site_context.npz") as n:
        arr=n["tri"].reshape(-1,3).tolist()
    return BVHTree.FromPolygons(arr,[tuple(range(j,j+3)) for j in range(0,len(arr),3)],all_triangles=True)


def read_z(tree,x,y,z=33.):
    a=Vector(world((x,y,z)))
    hit=tree.ray_cast(a,Vector((0,0,-1)),40)[0]
    return None if hit is None else hit.z


def audit():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    manifest=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
    objs={ob["component_id"]:ob for ob in bpy.data.collections["Campus_Model"].all_objects}
    dg=bpy.context.evaluated_depsgraph_get()
    walls=make_tree([ob for ob in objs.values() if ob["role"]=="wall"],dg)
    support=make_tree([ob for ob in objs.values() if ob.get("walk_role")=="support"],dg)
    foot=make_tree([ob for ob in objs.values() if ob["role"]=="foundation"],dg)
    orig=datum_tree()

    blocked_windows=[]
    sash_count=0
    for cid,obj in objs.items():
        if not cid.endswith("-sash"):
            continue
        sash_count+=1
        span=[local(obj.matrix_world@v.co) for v in obj.data.vertices]
        aa=np.min(span,axis=0)
        bb=np.max(span,axis=0)
        mid=(aa+bb)/2
        cross=0 if bb[0]-aa[0]<bb[1]-aa[1] else 1
        width=bb[1-cross]-aa[1-cross]
        for u in np.linspace(-.39,.39,13)*width:
            a=mid.copy()
            a[1-cross]+=u
            s,e=a.copy(),a.copy()
            s[cross]-=.43
            e[cross]+=.43
            s[2]+=.19
            e[2]+=.19
            if direct_ray(walls,world(s),world(e)) is not None:
                blocked_windows.append(cid)
                break

    tested_doors,blocked_doors=0,[]
    for d in manifest["doors"]:
        tested_doors+=1
        a,b = (Vector(p) for p in d["sides_xyz"])
        for h in (.69,1.65):
            z=Vector((0,0,h))
            if direct_ray(walls,a+z,b+z) is not None:
                blocked_doors.append(d["id"])
                break

    sections=[]
    sidewalk_error=[]
    plinth_embed=[]
    for i,(a,b) in enumerate(zip(PROJECTING,PROJECTING[1:]+PROJECTING[:1])):
        length,frame=edge_basis(a,b)
        count=max(2,math.ceil(length/.91))
        for j in range(count):
            u=(j+.5)*length/count
            if i==6 and abs(u-(PX1-ENTRY_X))<1.64 or i==1 and abs(u-ENTRY_E_Y)<1.32:
                continue
            x,y,_=frame((u,-.34,0))
            base=read_z(orig,x,y)
            patch=read_z(support,x,y,base+.14)
            xi,yi,_=frame((u,.15,0))
            body_ground=read_z(orig,xi,yi)
            actual_foot_top=read_z(foot,xi,yi)
            underside=foot.ray_cast(Vector(world((xi,yi,17.))),Vector((0,0,1)),3.)[0]
            expected_floor=read_z(support,xi,yi)
            if patch is None or actual_foot_top is None or underside is None:
                raise ValueError(f"boundary section missing physical support {i} {u:.4f}")
            z_delta=patch-base
            sidewalk_error.append((z_delta,list(world((x,y,patch)))))
            plinth_embed.append((body_ground-underside.z,list(world((xi,yi,body_ground)))))
            sections.append({"edge":i,"station_m":round(u,4),"x_y":list(world((x,y,patch)))[:2],
                             "far_ground_z":base,"saved_strip_z":patch,"adjacent_floor_z":expected_floor,
                             "footing_top_z":actual_foot_top,"footing_bottom_z":underside.z,
                             "ground_inside_z":body_ground})

    rail_gaps=[]
    for cid,obj in objs.items():
        if "-L" not in cid or "-posts-" not in cid:
            continue
        rail_id=cid.replace("-posts-","-rail-")
        if rail_id not in objs:
            continue
        tree=make_tree([objs[rail_id]],dg)
        v=[obj.matrix_world@v.co for v in obj.data.vertices]
        for j in range(0,len(v),36):
            ring=v[j+24:j+36]
            if len(ring)!=12:
                raise ValueError(f"unexpected railing section {cid}")
            c=sum(ring,Vector())/len(ring)
            hits=[tree.find_nearest(p) for p in ring]
            if any(r[0] is None for r in hits):
                raise ValueError(f"missing rail {rail_id}")
            along=[float(r[3]) for r in hits]
            signed=[float((p-r[0]).dot(r[1])) for p,r in zip(ring,hits)]
            rail_gaps.append({"post":cid,"sample_no":j//36,"section_center":list(c),
                              "nearest_rim_to_rail_m":min(along),"farthest_rim_to_rail_m":max(along),
                              "rim_signed_distance_range_m":[min(signed),max(signed)]})

    pier_contacts=[]
    for cid in sorted(objs):
        if not cid.startswith("entry-pier-foot-"):
            continue
        foot_obj=objs[cid]
        db=local(foot_obj.matrix_world@foot_obj.data.vertices[1].co)
        dt=local(foot_obj.matrix_world@foot_obj.data.vertices[6].co)
        x=(db[0]+local(foot_obj.matrix_world@foot_obj.data.vertices[0].co)[0])/2
        y=db[1]+.60*(dt[1]-db[1])
        under=read_z(orig,x,y)-db[2]
        shoe=objs[cid.replace("-foot-","-shoe-")]
        shoe_min=min((shoe.matrix_world@v.co).z for v in shoe.data.vertices)
        overlap=dt[2]-shoe_min
        pier_contacts.append({"component":cid,"soil_embed_m":under,"shoe_overlap_m":overlap})

    closed=[(cid,boundary_edges(o)) for cid,o in objs.items()
            if o["role"] in {"roof","foundation","floor","wall","stair"}]
    bad=[(cid,n) for cid,n in closed if n]
    face=objs["L1-slab"]
    footprint=edge_loop(face,Z[0])
    frozen=manifest["frozen_plan_xy"][:-1]
    report={"part_id":manifest["part_id"],
            "model_sha256":hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest(),
            "saved_slab_outline_world_xy":footprint,"frozen_outline_world_xy":frozen,
            "frozen_outline_area_m2":area(frozen),"saved_outline_area_m2":area(footprint),
            "tested_wall_only_clear_window_apertures":sash_count,"blocked_windows":blocked_windows,
            "tested_wall_only_clear_door_apertures":tested_doors,"blocked_doors":blocked_doors,
            "closed_envelope_objects_checked":len(closed),"objects_with_non_two_face_edges":bad,
            "saved_footing_sections_checked":len(sections),
            "worst_strip_offset_m_and_point":max(sidewalk_error,key=lambda p:abs(p[0])),
            "least_footing_overlap_m_and_point":min(plinth_embed,key=lambda p:p[0]),
            "site_checks":sections,"stair_rail_post_end_sections":rail_gaps,
            "entry_pier_foot_and_shoe_contacts":pier_contacts}
    report["passed"]=(not blocked_windows and not blocked_doors and not bad
                     and abs(report["worst_strip_offset_m_and_point"][0])<.032
                     and report["least_footing_overlap_m_and_point"][0]>.0
                     and all(p["shoe_overlap_m"]>.005 and p["soil_embed_m"]>.03 for p in pier_contacts)
                     and all(p["rim_signed_distance_range_m"][1]<.001 for p in rail_gaps))
    (ROOT/"保存网格专项回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in report.items() if k not in {"site_checks","saved_slab_outline_world_xy",
                "frozen_outline_world_xy","stair_rail_post_end_sections"}},ensure_ascii=False))
    if not report["passed"]:
        raise RuntimeError("Saved 277 mesh has unresolved aperture or connection checks")


if __name__=="__main__":
    audit()
