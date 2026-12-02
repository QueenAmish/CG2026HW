"""Check the actual reopened 474 mesh, site, entrances, and room fixtures."""

import argparse
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d


HERE=Path(__file__).resolve().parent
DOWN=Vector((0.,0.,-1.))
UP=-DOWN


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src,"sha256").hexdigest()


def basis_of(data):
    a,b=data["basis"]["origin_xy"]
    x0,y0=data["basis"]["local_east"]
    x1,y1=data["basis"]["local_north"]
    return Matrix(((x0,x1,0.,a),(y0,y1,0.,b),(0,0,1.,0),(0,0,0,1.)))


def triangle_tree(objects):
    coords,triangles,owners=[],[],[]
    for obj in objects:
        of=len(coords)
        coords.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        obj.data.calc_loop_triangles()
        polygons=[tuple(of+i for i in t.vertices) for t in obj.data.loop_triangles]
        triangles.extend(polygons)
        owners.extend([obj["component_id"]]*len(polygons))
    return BVHTree.FromPolygons(coords,triangles,all_triangles=True),owners


def hit(tree,owners,point,direction,dist):
    pos,normal,i,length=tree.ray_cast(point,direction,dist)
    return (pos,owners[i],length) if pos is not None else (None,None,None)


def route_audit(model,basis,surface,so,ob,oo,issues):
    maxima=0.; rays=0; stations=0
    inv=basis.inverted()
    contacts=[]
    stair_minimum=math.inf
    for row in model["site_contacts"]:
        q=Vector(row["xyz"])
        h,component,_=hit(surface,so,q+UP*.075,DOWN,.245)
        diff=None if h is None else float(h.z-q.z)
        if diff is None or abs(diff)>.030:
            issues.append(dict(kind="site_contact",id=row["id"],at=list(inv@q),owner=component,dz=diff))
        contacts.append(dict(id=row["id"],actual_component_id=component,error_m=diff,local_m=list(inv@q)))
    for row in model["paths"]:
        points=[Vector(v) for v in row["points"]]
        for i,p in enumerate(points,1):
            stations+=1
            h,owner,_=hit(surface,so,p+UP*.075,DOWN,.245)
            diff=None if h is None else float(h.z-p.z)
            if diff is None or abs(diff)>.030:
                issues.append(dict(kind="foot_support",id=row["id"],station=i,at=list(inv@p),owner=owner,dz=diff))
            else:
                maxima=max(maxima,abs(diff))
            if row.get("stair"):
                for head_tree,ids in ((surface,so),(ob,oo)):
                    overhead,owner,_=hit(head_tree,ids,p+UP*.503,UP,2.25)
                    if overhead is not None:
                        gap=float(overhead.z-p.z)
                        stair_minimum=min(gap,stair_minimum)
                        if gap<1.97:
                            issues.append(dict(kind="stair_headroom",id=row["id"],station=i,at=list(inv@p),owner=owner,height=gap))
        for i,(a,b) in enumerate(zip(points,points[1:]),1):
            d=b-a
            if d.length<1e-6:
                continue
            side=Vector((-d.y,d.x,0))
            if side.length:
                side.normalize()
            n=d.normalized()
            for gap in (0.,-row["clearance_m"],row["clearance_m"]):
                for h in (.64,1.48):
                    rays+=1
                    p,owner,_=hit(ob,oo,a+side*gap+UP*h,n,d.length)
                    if p is not None:
                        issues.append(dict(kind="route_obstacle",id=row["id"],segment=i,at=list(inv@p),
                                           owner=owner,offset_m=gap,sample_h_m=h))
    return dict(stations=stations,clearance_rays=rays,maximum_foot_error_m=maxima,contacts=contacts,
                minimum_observed_stair_overhead_m=None if not math.isfinite(stair_minimum) else stair_minimum,
                tested_alignment_paths=len(model["paths"]))


def room_audit(model,objects,basis,issues):
    counts=Counter()
    zones=[]
    levels={row["id"]:row["floor_z_m"] for row in model["levels"]}
    inv=basis.inverted()
    worst=0.
    for room in model["rooms"]:
        x0,y0,x1,y1=room["bounds_local_m"]
        z=levels[room["level"]]
        role_counts=Counter()
        for key in room["fixture_ids"]:
            obj=objects[key]
            mat=inv@obj.matrix_world
            corners=[mat@Vector(q) for q in obj.bound_box]
            err=max(0.,x0-min(a.x for a in corners),max(a.x for a in corners)-x1,
                    y0-min(a.y for a in corners),max(a.y for a in corners)-y1)
            worst=max(worst,err)
            if err>.128:
                issues.append(dict(kind="fixture_outside_zone",id=key,room=room["id"],horizontal_m=err))
            minimum=min(a.z for a in corners)
            if obj.get("role") in {"furniture","fixture","seat"} and minimum-z>.117:
                issues.append(dict(kind="standalone_fixture_clear_of_floor",id=key,room=room["id"],bottom_above_floor_m=minimum-z))
            role_counts[obj["role"]]+=1
        counts.update(role_counts)
        zones.append(dict(id=room["id"],name=room["name"],fixtures=dict(role_counts),use=room["use"],
                          program=room["program_state"],level=room["level"]))
    return dict(fixtures=dict(counts),zones=zones,maximum_fixture_bbox_excursion_m=worst)


def outline_audit(model,objects,basis,issues):
    points=model["display_wall_outline_local"]
    inv=basis.inverted()
    axes=[]
    for a,b in zip(points,points[1:]):
        axes.append((Vector(a),Vector(b)))
    n=0
    max_dist=0.
    for key,obj in objects.items():
        if not (key.startswith("shell.") and obj["role"]=="wall"):
            continue
        m=inv@obj.matrix_world
        for vert in obj.data.vertices:
            v=m@vert.co
            q=Vector(v[:2])
            def measure(a,b):
                ab=b-a
                t=min(1.,max(0.,float((q-a).dot(ab)/ab.length_squared)))
                return float((q-(a+ab*t)).length)
            mean=min(measure(a,b) for a,b in axes)
            max_dist=max(max_dist,mean)
            n+=1
    if max_dist>.447 or n<400:
        issues.append(dict(kind="wall_outline_deviation",max_dist_m=max_dist,sample=n))
    relevant=[objects[key] for key in objects if key.startswith(("roof.","tower."))]
    roof,owners=triangle_tree(relevant)
    probes=[]
    for u,v,open_to_sky in ((-30.,0.,True),(-13.,10.,True),(4.,3.,True),(-16.,-22.,False),(-21.,28.,False),(20.86,1.98,False)):
        p=basis@Vector((u,v,72.))
        h,obj,_=hit(roof,owners,p,DOWN,35.)
        probes.append(dict(uv=[u,v],roof_height_m=None if h is None else float(h.z),roof_component=obj,open_to_sky=open_to_sky))
        if (h is None)!=open_to_sky:
            issues.append(dict(kind="open_court_or_wings",u=u,v=v,expected_open=open_to_sky))
    roof_hi=max((o.matrix_world@v.co).z for o in relevant for v in o.data.vertices)
    if abs(roof_hi-56.58)>.04:
        issues.append(dict(kind="tower_crown",height=roof_hi))
    return dict(wall_mesh_vertex_count=n,maximum_wall_vertex_distance_from_R001_m=max_dist,
                wall_inset_width_m=.43,rail_eaves_and_portal_excluded=True,court_and_roof_probe=probes,highest_roof_z_m=roof_hi)


def terrain_audit(objects,issues):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as source:
        grid=json.load(source)
    mesh,source_owners=triangle_tree([objects["site.context"]])
    correct=[]
    for a in grid["vertices"]:
        q=Vector(a)
        p,owner,_=hit(mesh,source_owners,q+UP*.2,DOWN,.4)
        if p is not None:
            correct.append(abs(float(p.z-q.z)))
    if len(correct)<40 or max(correct)>.002:
        issues.append(dict(kind="ground_field_retrace",checks=len(correct),maximum=max(correct,default=None)))
    return dict(native_field_fit_samples=len(correct),max_native_field_error_m=max(correct,default=None),no_edit_to_frozen_inputs=True)


def site_profiles(site,owners,basis,issues):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        grid=json.load(f)
    raw=BVHTree.FromPolygons(grid["vertices"],grid["faces"],all_triangles=True)
    profiles={}
    guides=(("east",((45.31,1.98),(22.66,1.98))),("north",((-5.38,42.03),(-5.38,29.88))),
            ("south",((1.26,-38.5),(1.26,-24.28))))
    for name,(a,b) in guides:
        length=math.hypot(b[0]-a[0],b[1]-a[1])
        count=math.ceil(length/.056)
        sections=[]
        for i in range(count+1):
            t=i/count
            uv=[a[k]*(1.-t)+b[k]*t for k in range(2)]
            q=basis@Vector((*uv,18.21))
            loc,owner,_=hit(site,owners,q,DOWN,4.8)
            source=raw.ray_cast(q,DOWN,4.8)[0]
            sections.append(dict(distance_m=t*length,local_uv=uv,display_z_m=None if loc is None else float(loc.z),
                                 source_z_m=None if source is None else float(source.z),surface_component=owner))
        missing=sum(s["display_z_m"] is None for s in sections)
        if missing:
            issues.append(dict(kind="continuous_entry_section",id=name,unsupported_sample_count=missing))
        delta=[abs(b["display_z_m"]-a["display_z_m"]) for a,b in zip(sections,sections[1:])
               if all(q["display_z_m"] is not None for q in (a,b))]
        max_change=max(delta,default=0.)
        if max_change>.24:
            issues.append(dict(kind="unexpected_step",id=name,dz_m=max_change))
        profiles[name]=dict(spacing_m=length/count,tested_samples=len(sections),maximum_change_m=max_change,
                            missing_support_samples=missing,points=sections)
    return profiles


def north_door_reopened(model,objects,basis,site,owners,issues):
    """Cast through stock door, reveal, and the inside edge of the parked leaf."""
    declaration=next(r for r in model["doors"] if r["id"].startswith("shell.north.04"))
    u,v=declaration["local_xy"]
    z=model["levels"][0]["floor_z_m"]
    y_direction=(basis.to_3x3()@Vector((0.,-1.,0.))).normalized()
    assembly=[o for k,o in objects.items() if k.startswith("shell.north.04")]
    walls,own=triangle_tree(assembly)
    clear_runs=[]
    for height in (.38,1.06,1.76,1.98):
        passage=[]
        for i in range(291):
            x=u-1.45+i*.01
            start=basis@Vector((x,v+.54,z+height))
            contact,_,_=hit(walls,own,start,y_direction,2.04)
            passage.append(contact is None)
        middle=len(passage)//2
        lo=hi=middle
        while lo>0 and passage[lo-1]:
            lo-=1
        while hi<len(passage)-1 and passage[hi+1]:
            hi+=1
        span=(hi-lo)*.01 if passage[middle] else 0.
        clear_runs.append(dict(height_above_threshold_m=height,through_center_m=span,spacing_m=.01))
        if span<2.62:
            issues.append(dict(kind="north_door_clearance_width",z=height,through_center_m=span))
    leaf_x=u-declaration["clear_width_m"]*.5+.163
    ray_points=[]
    for h in (.38,1.06,1.76):
        q=basis@Vector((leaf_x,v+.45,z+h))
        p,key,_=hit(walls,own,q,y_direction,2.05)
        pos=None if p is None else list(basis.inverted()@p)
        ray_points.append(dict(height_above_floor_m=h,object_id=key,hit_local_m=pos))
        if pos is None or "window_frames_and_glass" not in key or not .30<v-pos[1]<.46:
            issues.append(dict(kind="north_parked_leaf_missing",height=h,object_id=key,point=pos))
    landings=[]
    for y in (33.89,32.82,32.471,32.12,31.09,29.52):
        q=basis@Vector((u,y,z+.095))
        p,owner,_=hit(site,owners,q,DOWN,.31)
        err=None if p is None else float(p.z-z)
        landings.append(dict(local_v_m=y,owner=owner,threshold_delta_m=err))
        if err is None or abs(err)>.012:
            issues.append(dict(kind="north_threshold_gap",v=y,owner=owner,error=err))
    return dict(open_state="hinged_leaf_preview_hardware_and_finish_unverified",
                door_source_id=declaration["id"],candidate_aperture_width_m=declaration["clear_width_m"],
                sampled_center_clearance=clear_runs,parked_leaf_hits=ray_points,outside_sill_inside_support=landings)


def saved_context_envelopes(objects):
    envelopes=[]
    for key,obj in objects.items():
        group=obj.get("component_group","")
        if key.startswith("site.road.") or group in {"site_ground","interior_lighting"}:
            continue
        if obj.get("level_id") not in {"shell","site"}:
            continue
        pts=[]
        matrix=obj.matrix_world
        for vert in obj.data.vertices:
            x,y,_=matrix@vert.co
            pts.append(Vector((x,y)))
        hull=convex_hull_2d(pts)
        if len(hull)>=3:
            envelopes.append(dict(id=key,tag=obj.get("level_id"),role=obj.get("role"),
                                  conservative_projected_hull=[list(pts[i]) for i in hull]))
    return envelopes


def image_audit(issues):
    images=[]
    names=("south","east","north","west","exterior","wall_site","section","interior","roof","clocktower","portal","north_steps","north_threshold",
           "south_steps","courtyard","entry_section","usc_pods","usc_print","south_cad_office","north_core_stairs","staff4",
           "conference6","newsroom7",*(f"floor_L{i}" for i in range(1,8)))
    for key in names:
        p=HERE/"visual"/(key+".png")
        if not p.is_file():
            issues.append(dict(kind="missing_image",id=key))
            continue
        with p.open("rb") as src:
            header=src.read(24)
        w,h=struct.unpack(">II",header[16:24])
        if not header.startswith(b"\x89PNG\r\n\x1a\n") or w<1200 or h<890:
            issues.append(dict(kind="invalid_image",id=key,width=w,height=h))
        images.append(dict(id=key,width=w,height=h,sha256=sha(p)))
    return images


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--skip-images",action="store_true")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    issues=[]
    data=read("model.json")
    for f,digest in data["sources_sha256"].items():
        if sha(HERE/f)!=digest:
            issues.append(dict(kind="input_hash_changed",id=f))
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    source=bpy.data.collections["Campus_Model"]
    objects={o["component_id"]:o for o in source.all_objects if o.type=="MESH"}
    if len(objects)!=len(source.all_objects):
        issues.append(dict(kind="non_mesh_or_duplicate_id"))
    basis=basis_of(data)
    surface,so=triangle_tree([o for o in objects.values() if o.get("walk_role") in {"support","both"}])
    ob,oo=triangle_tree([o for o in objects.values() if o.get("walk_role") in {"obstacle","both"}])
    route=route_audit(data,basis,surface,so,ob,oo,issues)
    rooms=room_audit(data,objects,basis,issues)
    walls=outline_audit(data,objects,basis,issues)
    terrain=terrain_audit(objects,issues)
    profiles=site_profiles(surface,so,basis,issues)
    north_door=north_door_reopened(data,objects,basis,surface,so,issues)
    actual_levels=sorted({o.get("level_id") for o in objects.values() if o.get("role")=="floor"})
    if actual_levels!=[f"L{i}" for i in range(1,8)] or data["true_height_m"] is not None or data["true_base_H_m"] is not None:
        issues.append(dict(kind="levels_or_fact_fields"))
    result=dict(passed=not issues,part_id=data["part_id"],model_sha256=sha(HERE/"model.blend"),
                routes=route,room_checks=rooms,actual_regular_floor_levels=actual_levels,outline_and_tower=walls,
                terrain=terrain,entrance_support_profiles=profiles,north_door_reopened=north_door,
                coordination_envelopes=saved_context_envelopes(objects),
                image_checks=None if args.skip_images else image_audit(issues),issues=issues)
    result["passed"]=not issues
    (HERE/"几何与通行专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("actual reopened issues",len(issues),dict(Counter(e["kind"] for e in issues)),flush=True)
    if issues:
        raise ValueError("See 几何与通行专项回读.json for exact observations")


if __name__=="__main__":
    main()
