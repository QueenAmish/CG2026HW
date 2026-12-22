"""Read the saved additions and check their physical mounts and joints."""

from itertools import product
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT.parents[1]/"共享")]

import build124 as b
from audit124 import boundary_edges, datum_tree, read_z
from check_model import make_tree
from elevation32 import SOUTH_DOOR_SILL, SOUTH_DOOR_X


def geometry(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def envelope(pts):
    loc=np.array([b.local(v) for v in pts])
    return np.array((np.min(loc,axis=0),np.max(loc,axis=0)))


def midpoint(bounds):
    return (bounds[0]+bounds[1])/2


def station_hits(tree,x,y,z0,z1):
    direction=1 if z1>z0 else -1
    hit=tree.ray_cast(Vector(b.world((x,y,z0))),Vector((0,0,direction)),abs(z1-z0))[0]
    return hit.z if hit is not None else None


def sleeve_distance(points,tree):
    distances=[]
    for p in points:
        foot,normal,_,distance=tree.find_nearest(p)
        if foot is None or distance is None:
            raise RuntimeError("Receiver mesh has no nearby surface")
        distances.append(float((p-foot).dot(normal)))
    return [min(distances),max(distances)]


def case_checks(objs,walls,dg):
    mount_results=[]
    for cid,case in sorted(objs.items()):
        if not cid.endswith("-case") or "-condenser-unit-" not in cid:
            continue
        key=cid.removesuffix("-case")
        bounds=envelope(geometry(case))
        center=midpoint(bounds)
        normal=int(np.argmin(bounds[1,:2]-bounds[0,:2]))
        tang=1-normal
        pad_obj=objs[key+"-base-seats"]
        pads=geometry(pad_obj)
        struts=geometry(objs[key+"-angle-struts"])
        for leg,offset in enumerate(("-0.27","+0.27")):
            bracket=objs[f"{key}-bracket-{offset}"]
            points=geometry(bracket)
            cantilever=envelope(points[:8])
            wall_plate=envelope(points[8:])
            pad=envelope(pads[leg*8:leg*8+8])
            seat_tree=make_tree([pad_obj],dg)
            bracket_tree=make_tree([bracket],dg)
            lo=np.maximum(pad[0,:2],cantilever[0,:2])
            hi=np.minimum(pad[1,:2],cantilever[1,:2])
            if np.any(hi-lo < .016):
                raise ValueError(f"Empty mount overlap {cid} {offset}")
            overlap=[]
            for f,g in product((.22,.5,.78),repeat=2):
                x,y=lo+(hi-lo)*np.array((f,g))
                bottom=station_hits(seat_tree,x,y,pad[0,2]-.065,pad[1,2]+.015)
                top=station_hits(bracket_tree,x,y,cantilever[1,2]+.10,cantilever[0,2]-.01)
                overlap.append(top-bottom if top is not None and bottom is not None else None)
            plate_p=midpoint(wall_plate)
            direction=math.copysign(1,float(plate_p[normal]-center[normal]))
            penetration=[]
            for shift in (-.024,0,.024):
                for z in (wall_plate[0,2]+.073,wall_plate[1,2]-.108):
                    pos=plate_p.copy()
                    pos[tang]+=shift
                    pos[2]=z
                    a,c=pos.copy(),pos.copy()
                    a[normal]-=.111*direction
                    c[normal]+=.182*direction
                    a,c=Vector(b.world(a)),Vector(b.world(c))
                    diff=c-a
                    hit=walls.ray_cast(a,diff.normalized(),diff.length)[0]
                    if hit is None:
                        penetration.append(None)
                    else:
                        hit_normal=b.local(hit)[normal]
                        stop=wall_plate[1,normal] if direction>0 else wall_plate[0,normal]
                        penetration.append(float((stop-hit_normal)*direction))
            end_a=sleeve_distance(struts[20*leg:20*leg+10],bracket_tree)
            end_b=sleeve_distance(struts[20*leg+10:20*leg+20],bracket_tree)
            mount_results.append({"component":bracket["component_id"],
                                  "world_center_xyz":list(b.world(plate_p)),
                                  "pad_overlap_m":overlap,"wall_anchorage_m":penetration,
                                  "strut_end_signed_ranges_m":[end_a,end_b]})
    return mount_results


def balconies(objs,dg):
    floor=make_tree([objs["L2-slab"]],dg)
    contacts=[]
    for side,x,nodes in (("east",b.W-.069,(6.57,8.01,9.56,11.36)),
                         ("west",.069,(5.47,6.29,7.53,8.73))):
        deck=make_tree([objs[side+"-terrace-deck"]],dg)
        heights=[]
        for y in nodes:
            deck_top=station_hits(deck,x,y,b.Z[1]+.108,b.Z[1]-.21)
            internal_top=station_hits(floor,x,y,b.Z[1]+.108,b.Z[1]-.21)
            heights.append({"sample_xyz":list(b.world((x,y,b.Z[1]))),"deck_tie_top_z":deck_top,
                            "interior_slab_top_z":internal_top,
                            "embed_below_slab_top_m":None if deck_top is None or internal_top is None else
                                internal_top-deck_top})
        contacts.append({"balcony":side,"samples":heights})
    return contacts


def main():
    saved=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False)
    objs={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects}
    dg=bpy.context.evaluated_depsgraph_get()
    walls=make_tree([o for o in objs.values() if o["role"] in {"wall","foundation"}],dg)
    mounts=case_checks(objs,walls,dg)
    decks=balconies(objs,dg)
    cill=objs["south-service-stone-cill"]
    f=datum_tree()
    cill_bb=envelope(geometry(cill))
    a,zground=SOUTH_DOOR_SILL,read_z(f,SOUTH_DOOR_X,-.13)
    capat=station_hits(make_tree([cill],dg),SOUTH_DOOR_X,-.13,a+.091,a-.11)
    integration={"ground_z_m":zground,"saved_cill_top_z_m":capat,
                 "cill_embed_below_grade_m":float(zground-cill_bb[0,2]),"original_interior_slab_z_m":b.Z[0]}

    structural=[o for k,o in objs.items() if k.startswith(("porch-hip-","east-terrace-","west-terrace-",
                       "northwest-condenser","south-middle-condenser","southeast-condenser","east-terrace-condenser",
                       "east-end-condenser","west-corner-condenser"))]
    bad=[o["component_id"] for o in structural if boundary_edges(o)>0]
    mount_bad=[]
    for row in mounts:
        if (any(x is None or x<.007 for x in row["pad_overlap_m"]+row["wall_anchorage_m"])
                or any(r[1]>.001 for r in row["strut_end_signed_ranges_m"])):
            mount_bad.append(row["component"])
    decks_bad=[k["balcony"] for k in decks
               if any(p["embed_below_slab_top_m"] is None or not .026<=p["embed_below_slab_top_m"]<=.07
                      for p in k["samples"])]
    report={"model_sha256":hashlib.sha256(saved.read_bytes()).hexdigest(),
            "condensers_checked":len(mounts)//2,"brackets_checked":len(mounts),"condensers":mounts,
            "closed_meshes_checked":len(structural),"open_or_nonmanifold_components":bad,
            "unseated_brackets":mount_bad,"balcony_anchorage":decks,"invalid_balcony_ties":decks_bad,
            "south_service_cill":integration}
    ok=bool(not bad and not mount_bad and not decks_bad and integration["cill_embed_below_grade_m"]>.02)
    report["passed"]=ok
    (ROOT/"立面装配专项回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in {"condensers","balcony_anchorage"}},ensure_ascii=False))
    if not ok:
        raise RuntimeError("A saved exterior assembly failed its contact or closed-mesh review")


if __name__=="__main__":
    main()
