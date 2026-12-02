"""Reopen the saved file and check actual stairs, room fixtures, apertures and roof mounts."""

import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build_model import DETAIL, PRIMARY, tools


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def tree(items):
    pts=[]
    rings=[]
    ids=[]
    for obj in items:
        start=len(pts)
        pts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        rings.extend(tuple(start+i for i in p.vertices) for p in obj.data.polygons)
        ids.extend([obj["component_id"]]*len(obj.data.polygons))
    if not rings:
        raise ValueError("BVH missing faces")
    return BVHTree.FromPolygons(pts,rings),ids


def local_bounds(obj):
    return [(min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)) for i in range(3)]


def down(tree,q,distance):
    return tree.ray_cast(q,Vector((0.,0.,-1.)),distance)[0]


def verify_paths(paths,support,obstacles,names,problems):
    worst=0.
    total=segments=0
    categories=Counter()
    for p in paths:
        categories[p.get("path_kind","other")]+=1
        points=[Vector(q) for q in p["points"]]
        for i,point in enumerate(points,1):
            hit=down(support,point+Vector((0.,0.,.075)),.25)
            gap=None if hit is None else abs(hit.z-point.z)
            if gap is None or gap>.030:
                problems.append({"path":p["id"],"point":i,"support_error":gap})
            else:
                worst=max(worst,gap)
            total+=1
        for i,(a,b) in enumerate(zip(points,points[1:]),1):
            v=b-a
            if v.length<1e-6:
                continue
            normal=Vector((-v.y,v.x,0.)).normalized()
            segments+=1
            for width in (0.,-p["clearance_m"],p["clearance_m"]):
                for h in (.235,.64,.91,1.48,1.805):
                    xyz,n,idx,t=obstacles.ray_cast(a+width*normal+Vector((0,0,h)),v.normalized(),v.length)
                    if xyz is not None:
                        problems.append({"path":p["id"],"segment":i,"shoulder_m":width,"height_m":h,
                            "blocked_by":names[idx],"world_xyz":[round(float(q),6) for q in xyz]})
    return {"paths":len(paths),"support_stations":total,"segments":segments,"rays":segments*15,
            "route_kinds":dict(categories),"largest_support_difference_m":worst}


def rooms(data,objects,problems):
    report=[]
    aliases={}
    for p in data["paths"]:
        if p.get("room_id"):
            aliases.setdefault(p["room_id"],[]).append(p)
    for room in data["rooms"]:
        if room["use"]!="dorm":
            continue
        id=room["id"]
        fixtures=[objects[key] for key in room["fixture_ids"]]
        beds={obj.get("bed_number") for obj in fixtures if obj.get("asset_type")=="dorm_bed"}
        work={obj.get("fixture_id") for obj in fixtures
              if obj.get("asset_type") in {"integrated_workstation","independent_workstation"}}
        bedside={q.get("bed_number") for q in aliases.get(id,[]) if q.get("path_kind")=="dorm_bedside"}
        expected=room["bed_count"]
        if beds!=set(range(1,expected+1)) or len(work)!=expected or bedside!=beds or not any(
                 p.get("path_kind")=="dorm_entry" for p in aliases.get(id,[])):
            problems.append({"room":id,"expected_beds":expected,"mesh_beds":list(beds),"desks":len(work),"paths":list(bedside)})
        a,b,c,d=room["bounds_local_m"]
        for obj in fixtures:
            (x,y),(v,w),_=local_bounds(obj)
            if min(x-a,v-b,c-y,d-w)<-.049:
                problems.append({"room":id,"fixture_in_wrong_footprint":obj["component_id"],"xy_extents":[x,v,y,w]})
        report.append({"id":id,"beds":expected,"bed_mesh_count":len(beds),"desks":len(work),
                       "bedside_routes":len(bedside),"equipment_assemblies":len(fixtures)})
    if len(report)!=48:
        problems.append({"dorm_count":len(report)})
    sanitation=[]
    for r in data["rooms"]:
        if r["use"] not in {"shared_shower","shared_toilet"}:
            continue
        id=r["id"]
        asset="shower" if r["use"]=="shared_shower" else "toilet"
        values={objects[key].get("fixture_id") for key in r["fixture_ids"] if objects[key].get("asset_type")==asset}
        routes=[q for q in aliases.get(id,[]) if q.get("path_kind")=="shared_sanitary"]
        if len(values)!=4 or len(routes)!=4:
            problems.append({"room":id,"missing_stall_or_fixture":True})
        sanitation.append({"room":id,"fixtures":len(values),"verified_routes":len(routes)})
    return report,sanitation


def validate_door_void(data,objects,basis,problems):
    results=[]
    for row in data["architectural_openings"]:
        field,ids=tree([objects[row["wall_component"]]])
        a,base,b,top=row["clear_bounds"]
        along=(a+b)*.50
        height=base+1.026
        at=row["wall_local"]
        sign=row["outward"]
        origin=(along,at+.22*sign,height) if row["normal_axis"]=="xz" else (at+.22*sign,along,height)
        motion=(0,-sign,0) if row["normal_axis"]=="xz" else (-sign,0,0)
        h=field.ray_cast(basis@Vector(origin),basis.to_3x3()@Vector(motion),.81)[0]
        solid=(b+.17,origin[1],height) if row["normal_axis"]=="xz" else (origin[0],b+.17,height)
        q=field.ray_cast(basis@Vector(solid),basis.to_3x3()@Vector(motion),.81)[0]
        result={"id":row["id"],"opening_center_clear":h is None,"neighbor_masonry_present":q is not None}
        if h is not None or q is None:
            problems.append(result)
        results.append(result)
    return results


def joinery(data,objects,basis,problems):
    expected=[
      ("north_top_stair",1,9.66,1,"site.north_steps","site.north_terrace",18.68,18.68),
      ("north_portal_floor",1,6.57,1,"site.north_terrace","building.floor.L1",18.68,18.68),
      ("east_porchtop",0,22.53,1,"site.east_steps.stone","site.east_portico_landing",18.68,18.68),
      ("west_porchtop",0,-22.53,-1,"site.west_steps.stone","site.west_portico_landing",18.68,18.68),
      ("east_side_sill",0,20.31,1,"site.east_portico_landing","building.floor.L1",18.68,18.68),
      ("west_side_sill",0,-20.31,-1,"site.west_portico_landing","building.floor.L1",18.68,18.68)
    ]
    for row in data["thresholds"]:
        expected.append((row["id"],1 if row["axis"]=="y" else 0,row["local_split_m"],row.get("numeric_outward_sign",1),
                          row["outside_id"],row["inside_id"],row["outside_z_m"],row["inside_z_m"]))
    report=[]
    cache={}
    for id,axis,seam,sign,upper,lower,outer_z,inner_z in expected:
        tests=[]
        for key in (upper,lower):
            if key not in cache:
                cache[key]=tree([objects[key]])[0]
        for k in (-.73,-.34,0.,.34,.73):
            for group,distance,target in ((upper,sign*.004,outer_z),(lower,-sign*.004,inner_z)):
                pos=(seam+distance,k) if axis==0 else (k,seam+distance)
                h=down(cache[group],basis@Vector((*pos,target+.059)),.114)
                err=None if h is None else abs(h.z-target)
                if err is None or err>.026:
                    problems.append({"connection":id,"group":group,"across":k,"error":err})
                tests.append(err)
        report.append({"id":id,"count":len(tests),"max_error":max([v for v in tests if v is not None],default=None)})
    return report


def ornament_alignment(data,objects,basis,problems):
    inverse=basis.inverted()
    slots=[]
    for place in data["ornament_slots"]:
        key=place.get("active_component_id")
        support=objects[place["mount_component"]]
        figures=[objects[key]] if key else [o for id,o in objects.items() if id.startswith(place["fallback_component_prefix"])]
        if not figures:
            problems.append({"slot_missing":place["id"]})
            continue
        shape=[inverse @ obj.matrix_world @ p.co for obj in figures for p in obj.data.vertices]
        seat,ids=tree([support])
        z0=min(p.z for p in shape)
        top=place["coordinate_local_m"][2]
        lower=[p for p in shape if p.z<=z0+.009]
        supported=0
        picked=lower[::max(1,len(lower)//135)]
        for vertex in picked:
            found=down(seat,basis@Vector((vertex.x,vertex.y,top+.030)),.088)
            if found is not None and abs(found.z-top)<.011:
                supported+=1
        x,y,h=place["coordinate_local_m"]
        angle=math.radians(place["orientation_local_deg"])
        c,s=math.cos(angle),math.sin(angle)
        paw_support={}
        for name,sign_x,sign_y in (("front_left",1,1),("front_right",1,-1),("rear_left",-1,1),("rear_right",-1,-1)):
            points=[p for p in shape if ((p.x-x)*c+(p.y-y)*s)*sign_x>.039
                    and (-(p.x-x)*s+(p.y-y)*c)*sign_y>.009]
            foot=min(points,key=lambda p:p.z,default=None)
            hit=down(seat,basis@Vector((foot.x,foot.y,top+.029)),.092) if foot is not None else None
            gap=None if hit is None else foot.z-hit.z
            paw_support[name]=gap
            if gap is None or not -.015<=gap<=.005:
                problems.append({"mount":place["id"],"paw":name,"gap_m":gap})
        if not picked or supported/len(picked)<.92 or not -.007<=top-z0<=.021:
            problems.append({"mount":place["id"],"supported":supported,"tests":len(picked),"seat_minus_bust":top-z0})
        slots.append({"slot":place["id"],"active_id":key or "photo_inferred_geometry_fallback",
                       "foot_checks":len(picked),"supported":supported,"seat_minus_lowest_m":top-z0,
                       "shape_height_m":max(q.z for q in shape)-z0,"paws_seat_gap_m":paw_support,
                       "cardinal_placement":place["mount_corner"]})
    return slots


def stair_height(data,objects,issues):
    upper=[obj for obj in objects.values() if obj.get("role") in {"floor","ceiling","stair","gable","structure"}
                                          and obj.get("component_id")!="site.context"]
    bvh,_=tree(upper)
    count=0
    nearest=10.
    for row in data["paths"]:
        if row.get("path_kind") not in {"cross_level","roof_maintenance"}:
            continue
        for xyz in row["points"]:
            start=Vector(xyz)+Vector((0.,0.,.286))
            p=bvh.ray_cast(start,Vector((0,0,1)),3.6)[0]
            if p is not None:
                gap=p.z-xyz[2]
                nearest=min(gap,nearest)
                if gap<1.92:
                    issues.append({"vertical_clearance":row["id"],"world_xyz":xyz,"available_m":gap})
            count+=1
    return {"probe_count":count,"lowest_hit_height_m":nearest if nearest<10 else None}


def roof_frame_clearance(objects,basis,issues):
    sheath=tree([objects[key] for key in ("roof.upper_surface.north.roof","roof.upper_surface.south.roof",
                                       "roof.upper_hip.east.roof","roof.upper_hip.west.roof")])[0]
    inverse=basis.inverted()
    worst=None
    count=0
    for obj in objects.values():
        if obj.get("asset_type") not in {"purlins","primary_roof_structure"}:
            continue
        for i in range(0,len(obj.data.vertices),max(1,len(obj.data.vertices)//750)):
            vertex=obj.data.vertices[i]
            local=inverse @ obj.matrix_world @ vertex.co
            if 9.22<=local.x<=10.15 and 2.06<=local.y<=2.865:
                issues.append({"component":obj["component_id"],"penetrates_chimney":list(local)})
            surface=down(sheath,basis@Vector((local.x,local.y,38.)),10.)
            gap=None if surface is None else surface.z-local.z
            if gap is None or gap<.011:
                issues.append({"component":obj["component_id"],"roof_surface_clearance_m":gap,
                               "position_local":[round(float(v),5) for v in local]})
            else:
                worst=gap if worst is None else min(worst,gap)
            count+=1
    return {"probe_count":count,"lowest_sheathing_difference_m":worst}


def image_readback(issues):
    checks=[]
    for name in PRIMARY+DETAIL:
        path=HERE/"visual"/f"{name}.png"
        if not path.is_file():
            issues.append({"missing_view":name})
            continue
        with path.open("rb") as f:
            line=f.read(24)
        if line[:8]!=b"\x89PNG\r\n\x1a\n":
            issues.append({"invalid_image":name})
            continue
        w,h=struct.unpack(">II",line[16:24])
        valid=w>=700 and h>=480 and path.stat().st_mtime>=(HERE/"model.blend").stat().st_mtime
        checks.append({"name":name,"size_px":[w,h],"same_saved_geometry":valid})
        if not valid:
            issues.append({"stale_or_small_view":name,"size":[w,h]})
    return checks


def main(check_images=False):
    data=read(HERE/"model.json")
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    objects={o["component_id"]:o for o in bpy.data.collections[data["collection"]].all_objects if o.type=="MESH"}
    basis=tools.basis_of(data)
    issues=[]
    support,_=tree([o for o in objects.values() if o.get("walk_role") in {"support","both"}])
    obstacles,names=tree([o for o in objects.values() if o.get("walk_role") in {"obstacle","both"}])
    pathways=verify_paths(data["paths"],support,obstacles,names,issues)
    del obstacles,support
    rooms_data,sanitation=rooms(data,objects,issues)
    result={"status":"pass","part_id":data["part_id"],"mesh_components":len(objects),"pathways":pathways,"room_counts":Counter(
            row["beds"] for row in rooms_data),"dorms":rooms_data,"shared_sanitary":sanitation,
            "visuals":image_readback(issues) if check_images else [],"architectural_voids":validate_door_void(data,objects,basis,issues),
            "outer_joinery":joinery(data,objects,basis,issues),"stair_headroom":stair_height(data,objects,issues),
            "roof_frame_clearance":roof_frame_clearance(objects,basis,issues),
            "ornament_support":ornament_alignment(data,objects,basis,issues),"issues":issues}
    result["status"]="fail" if issues else "pass"
    (HERE/"专项复核.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Guanghan independent read-back:",result["status"],"issues",len(issues),pathways,flush=True)
    if issues:
        raise ValueError(issues[:12])


if __name__=="__main__":
    main("--images" in sys.argv)
