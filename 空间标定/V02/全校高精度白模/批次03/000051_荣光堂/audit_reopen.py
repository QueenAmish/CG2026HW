"""Inspect the generated Blender geometry after an independent reopen."""

import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
from build_model import DETAIL, MAIN, basis_of

GUEST_EXPECTED={"guest_bed","nightstand","work_desk","chair","wardrobe","toilet","shower","vanity","tv","refrigerator"}


def tree_for(objects):
    verts=[]
    faces=[]
    keys=[]
    for obj in objects:
        start=len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([start+k for k in p.vertices] for p in obj.data.polygons)
        keys.extend([obj.get("component_id")]*len(obj.data.polygons))
    if not faces:
        raise ValueError("No polygons for BVH")
    return BVHTree.FromPolygons(verts,faces),keys


def ray_height(tree,q,up=False,distance=1.):
    return tree.ray_cast(q,Vector((0.,0.,1. if up else -1.)),distance)[0]


def bound(obj):
    return [(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]


def inspect_routes(data,support,obstacles,labels,exceptions):
    issues=[]
    tested={}
    max_error=0.
    for record in data["paths"]:
        points=[Vector(q) for q in record["points"]]
        selected=record["clearance_m"]
        for i,xyz in enumerate(points,1):
            location=ray_height(support,xyz+Vector((0.,0.,.08)),distance=.25)
            miss=None if location is None else abs(location.z-xyz.z)
            if miss is None or miss>.030:
                issues.append({"path":record["id"],"station":i,"missing_or_offset_m":miss})
            else:
                max_error=max(max_error,miss)
        for i,(a,b) in enumerate(zip(points[:-1],points[1:],strict=True),1):
            delta=b-a
            if delta.length<=1e-5:
                continue
            side=Vector((-delta.y,delta.x,0.)).normalized()
            for offset in (0.,-selected,selected):
                for rise in (.64,1.48):
                    point=a+offset*side+Vector((0.,0.,rise))
                    loc,normal,idx,dist=obstacles.ray_cast(point,delta.normalized(),delta.length)
                    if loc is not None:
                        issues.append({"path":record["id"],"segment":i,"height_m":rise,"side_m":offset,
                                       "component":labels[idx],"world_point":[round(float(v),6) for v in loc]})
        tested[record["id"]]=len(points)
    exceptions.extend(issues)
    return {"paths":len(tested),"stations":sum(tested.values()),"segments":sum(n-1 for n in tested.values()),
            "max_support_error_m":max_error,"path_issue_count":len(issues)}


def inspect_guest(data,objects,problems):
    distribution=Counter()
    rooms=[]
    route_types={}
    for p in data["paths"]:
        if p.get("target_room"):
            route_types.setdefault(p["target_room"],set()).add(p["path_kind"])
    for spec in data["rooms"]:
        if spec["use"]!="guest_room":
            continue
        key=spec["id"]
        parts=[objects[id] for id in spec["fixture_ids"]]
        categories={p.get("asset_type") for p in parts}
        beds={p.get("fixture_id") for p in parts if p.get("asset_type")=="guest_bed"}
        rooms.append({"id":key,"type":spec["room_type"],"geometry_components":len(parts),"beds":sorted(beds),
                      "categories":sorted(categories),"routes":sorted(route_types[key])})
        distribution[spec["level"]]+=1
        needed={"guest_bath","guest_bedside"}|({"twin_aisle"} if spec["room_type"]=="twin" else set())
        if len(beds)!=spec["bed_count"] or not GUEST_EXPECTED<=categories or route_types[key]!=needed:
            problems.append({"guest_room":key,"fixture_or_route_mismatch":True})
        x0,y0,x1,y1=spec["local_bounds_m"]
        for part in parts:
            (a,b),(c,d),(z0,z1)=bound(part)
            if a<x0-.052 or b>x1+.052 or c<y0-.052 or d>y1+.052:
                problems.append({"guest_room":key,"escaped_fixture":part["component_id"],"bounds":[a,c,b,d]})
            if z0<spec["floor_z_m"]-.028 or z1>spec["floor_z_m"]+2.68:
                problems.append({"guest_room":key,"fixture_z_outside":part["component_id"]})
    if dict(distribution)!={"L2":11,"L3":11,"L4":11}:
        problems.append({"guest_distribution_invalid":dict(distribution)})
    return rooms


def inspect_thresholds(data,objects,basis,issues):
    values=[]
    for row in data["thresholds"]:
        a,b=[tree_for([objects[row[key]]])[0] for key in ("outer_component","inner_component")]
        seam=row["seam_local_y_m"]
        deltas=[]
        for x in (-.76,-.39,0.,.394,.768):
            for iy,(mesh,against,k) in enumerate(((a,b,"outer_z_m"),(b,a,"inner_z_m"))):
                dy=.004 if iy==0 else -.004
                z=row[k]
                query=basis@Vector((x,seam+dy,z+.049))
                intended=ray_height(mesh,query,distance=.10)
                overlap=ray_height(against,query,distance=.10)
                offset=None if intended is None else abs(intended.z-z)
                if offset is None or offset>.023 or overlap is not None:
                    issues.append({"threshold":row["name"],"x_local":x,"side":k,"offset":offset,"overlap":overlap is not None})
                deltas.append(offset)
        values.append({"threshold":row["name"],"target_z_m":[row["outer_z_m"],row["inner_z_m"]],
                       "max_contact_error_m":max([v for v in deltas if v is not None],default=None),
                       "close_side_tests":len(deltas),"intent":"two touching faces, sampled 4 mm on either side"})
    return values


def check_roof(data,objects,basis,issues):
    values=[]
    for item in data["roof_ports"]:
        key=item["main_cut_surface"]
        roof=tree_for([objects[key]])[0]
        details=tree_for([obj for id,obj in objects.items() if id.startswith(item["contact_component_prefix"])])[0]
        x,y=item["hole_center_local"]
        query=basis@Vector((x,y,34.))
        a=ray_height(roof,query,distance=7.)
        b=ray_height(details,query,distance=7.)
        after=ray_height(roof,basis@Vector((item["footprint_bounds_local"][2]+.145,y,34.)),distance=7.)
        if a is not None or b is None or after is None:
            issues.append({"roof_port":item["id"],"roof_across_aperture":a is not None,
                           "no_dormer_cover":b is None,"joined_roof_missing":after is None})
        values.append({"id":item["id"],"main_deck_omitted":a is None,"dormer_cover_z_m":float(b.z) if b else None,
                       "adjacent_deck_z_m":float(after.z) if after else None})
    return values


def arch_apertures(objects,basis,issues):
    stations=[("envelope.north.mortar",(0.,-.664,14.23),(0.,-1.,0.),.84,False)]
    for y in (-14.22,-11.43,-8.58,-5.78,-2.78):
        stations.append(("envelope.annex_west.mortar",(-20.5,y,14.47),(1.,0.,0.),.82,False))
    stations.append(("envelope.annex_west.mortar",(-20.52,-12.84,14.46),(1.,0.,0.),.84,True))
    stations.append(("envelope.east.mortar",(18.,-12.25,17.72),(-1.,0.,0.),.79,False))
    lookup={}
    results=[]
    for key,p,d,distance,solid in stations:
        if key not in lookup:
            lookup[key]=tree_for([objects[key]])[0]
        hit=lookup[key].ray_cast(basis@Vector(p),basis.to_3x3()@Vector(d),distance)[0]
        if (hit is not None)!=solid:
            issues.append({"masonry_opening_fail":key,"sample":p,"expected_solid":solid})
        results.append({"component":key,"local_probe":p,"masonry_present":hit is not None,"expected_solid":solid})
    return results


def supports(data,objects,basis,issues):
    mesh=tree_for([objects["site.context"]])[0]
    result=[]
    for note in data["landmarks"]:
        x,y,z=note["point_local"]
        if note["type"]=="portrait_support":
            b=[obj for id,obj in objects.items() if id.startswith("L1-HISTORY.zhong_rongguang.")]
            p=[obj for id,obj in objects.items() if id.startswith("L1-HISTORY.zhong_portrait_pedestal.")]
            bust=tree_for(b)[0]
            plinth=tree_for(p)[0]
            base=note["display_statue_z_m"][0]
            gaps=[]
            for dx in (-.176,-.108,-.037,.039,.111,.179):
                lower=ray_height(bust,basis@Vector((x+dx,y+.009,base-.089)),up=True,distance=.25)
                top=ray_height(plinth,basis@Vector((x+dx,y+.009,base+.083)),distance=.34)
                gap=None if lower is None or top is None else float(lower.z-top.z)
                gaps.append(gap)
                if gap is None or not -.028<=gap<=.006:
                    issues.append({"portrait_contact":dx,"gap":gap})
            result.append({"id":note["id"],"base_contact_gap_m":gaps})
        elif note["type"] in {"historic_support","grade_support"}:
            ground=ray_height(mesh,basis@Vector((x,y,z+.17)),distance=.48)
            if ground is None or abs(ground.z-z)>.018:
                issues.append({"missing_terrain_contact":note["id"],"position":note["point_local"]})
            if note["type"]=="historic_support":
                side=note["id"].split("_")[-1]
                base=tree_for([objects["historic.plinth."+side+".stone"]])[0]
                figurine=tree_for([o for k,o in objects.items() if k.startswith("historic.lion."+side+".")])[0]
                a=ray_height(base,basis@Vector((x,y,z+.78)),distance=.09)
                b=ray_height(figurine,basis@Vector((x,y,z+.700)),up=True,distance=.12)
                gap=None if a is None or b is None else float(b.z-a.z)
                if gap is None or not -.042<=gap<=.005:
                    issues.append({"historic_plinth_contact":side,"gap":gap})
                result.append({"id":note["id"],"base_contact_gap_m":[gap]})
    for i,y in enumerate((-14.22,-11.43,-8.58,-5.78,-2.78),1):
        id="annex.west_planter_"+str(i)+".granite"
        shape=objects[id]
        z=min(v.co.z for v in shape.data.vertices)
        ground=ray_height(mesh,basis@Vector((-20.46,y,z+1.07)),distance=3.)
        gap=None if ground is None else float(z-ground.z)
        if gap is None or gap>.025:
            issues.append({"planter_foundation":id,"gap":gap})
        result.append({"id":id,"base_contact_gap_m":[gap]})
    return result


def views():
    checked=[]
    for stem in MAIN+DETAIL:
        file=HERE/"visual"/(stem+".png")
        if file.is_file():
            with file.open("rb") as f:
                head=f.read(24)
            if head[:8]==b"\x89PNG\r\n\x1a\n":
                dims=struct.unpack(">II",head[16:24])
                checked.append({"name":stem,"size":[*dims],"fresh":file.stat().st_mtime>=
                    (HERE/"model.blend").stat().st_mtime and dims[0]>=700 and dims[1]>=480})
    return checked


def main(check_images):
    data=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    basis=basis_of(data)
    mesh={o["component_id"]:o for o in bpy.data.collections[data["collection"]].all_objects if o.type=="MESH"}
    problems=[]
    historical=bpy.data.collections["Historical_2021_Courtyard"]
    if not historical.hide_render or not historical.hide_viewport:
        problems.append({"historic_courtyard_default_active":True})
    historical.hide_viewport=False
    bpy.context.view_layer.update()
    if data["true_height_m"] is not None or data["true_base_H_m"] is not None or data["display_profile_approved"]:
        problems.append({"display_promoted_to_approved_or_measurement":True})
    support,_=tree_for([o for o in mesh.values() if o.get("walk_role") in {"both","support"}])
    obstacles,labels=tree_for([o for o in mesh.values() if o.get("walk_role") in {"both","obstacle"}])
    summary=inspect_routes(data,support,obstacles,labels,problems)
    check={
      "status":"pass","scene":data["scene"],"rooms":inspect_guest(data,mesh,problems),
      "thresholds":inspect_thresholds(data,mesh,basis,problems),"roof":check_roof(data,mesh,basis,problems),
      "arch_openings":arch_apertures(mesh,basis,problems),"site_and_statue_support":supports(data,mesh,basis,problems),
      "route_statistics":summary,"view_checks":[],"issues":problems}
    if check_images:
        check["view_checks"]=views()
        if len(MAIN+DETAIL)!=len(check["view_checks"]) or not all(v["fresh"] for v in check["view_checks"]):
            problems.append({"missing_or_stale_final_images":True})
    check["status"]="fail" if problems else "pass"
    (HERE/"专项复核.json").write_text(json.dumps(check,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Rongguang round-trip",check["status"],summary,"issues",len(problems),flush=True)
    if problems:
        raise ValueError(problems[:9])


if __name__=="__main__":
    main("--images" in sys.argv)
