"""Reopen the saved Blender scene and independently audit circulation, seat IDs and devices."""

import argparse
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d


HERE=Path(__file__).resolve().parent
VISUAL=HERE/"visual"
DOWN=Vector((0.,0.,-1.))


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def terrain_tree(objects):
    v,f,owners=[],[],[]
    for obj in objects:
        matrices=obj.matrix_world.copy()
        offset=len(v)
        v.extend(matrices@p.co for p in obj.data.vertices)
        faces=[tuple(offset+i for i in p.vertices) for p in obj.data.polygons]
        f.extend(faces)
        owners.extend([obj["component_id"]]*len(faces))
    return BVHTree.FromPolygons(v,f),owners


def cast_check(tree,owners,q,d=.36,above=.095):
    p,n,i,l=tree.ray_cast(q+Vector((0.,0.,above)),DOWN,d)
    return (float(p.z-q.z),owners[i]) if p is not None else (None,None)


def mesh_basis(p):
    x,y=p["basis"]["origin_xy"]
    u=p["basis"]["local_east"]
    v=p["basis"]["local_north"]
    return Matrix(((u[0],v[0],0.,x),(u[1],v[1],0.,y),(0.,0.,1.,0.),(0.,0.,0.,1.)))


def route_check(data,support,so,ob,oo,inv,issues):
    stats=dict(contacts=0,route_stations=0,clearance_rays=0,maximum_support_error_m=0.)
    for item in data["site_contacts"]:
        q=Vector(item["xyz"])
        err,owner=cast_check(support,so,q)
        stats["contacts"]+=1
        if err is None or abs(err)>.030:
            issues.append(dict(check="site_support",id=item["id"],error_m=err,owner=owner,local=list(inv@q)))
    for row in data["paths"]:
        pts=[Vector(p) for p in row["points"]]
        for i,q in enumerate(pts,1):
            err,owner=cast_check(support,so,q)
            stats["route_stations"]+=1
            if err is None or abs(err)>.030:
                issues.append(dict(check="route_support",id=row["id"],station=i,error_m=err,owner=owner,local=list(inv@q)))
            else:
                stats["maximum_support_error_m"]=max(stats["maximum_support_error_m"],abs(err))
        for i,(a,b) in enumerate(zip(pts,pts[1:]),1):
            direction=b-a
            extent=direction.length
            if extent<1e-6:
                continue
            side=Vector((-direction.y,direction.x,0.)).normalized()
            for reach in (0.,-row["clearance_m"],row["clearance_m"]):
                for height in (.64,1.48):
                    q=a+side*reach+Vector((0.,0.,height))
                    hit,n,facet,distance=ob.ray_cast(q,direction.normalized(),extent)
                    stats["clearance_rays"]+=1
                    if hit is not None:
                        issues.append(dict(check="route_clearance",id=row["id"],segment=i,offset=reach,height=height,
                                           obstacle=oo[facet],local=list(inv@hit)))
    return stats


def seat_check(data,objects,basis,support,owners,issues):
    actual={obj.get("seat_id"):obj for obj in objects.values() if obj.get("role")=="seat"}
    if None in actual or len(actual)!=sum(obj.get("role")=="seat" for obj in objects.values()):
        issues.append(dict(check="seat_identity",description="Absent or duplicate seat ID"))
    counts=Counter(obj.get("level_id") for obj in actual.values())
    by_row=defaultdict(Counter)
    max_pos=max_error=0.
    seat_tris=Counter()
    for row in data["seats"]:
        key=row["id"]
        obj=actual.get(key)
        if obj is None:
            issues.append(dict(check="seat_missing",id=key));continue
        local=row["local_xyz"]
        delta=(obj.matrix_world.translation-basis@Vector(local)).length
        max_pos=max(max_pos,delta)
        if delta>.003 or obj.get("seat_row")!=row["row"] or obj.get("seat_bank")!=row["bank"]:
            issues.append(dict(check="seat_pose",id=key,delta_m=delta))
        by_row[row["level"]][str(obj.get("seat_row"))]+=1
        seat_tris[obj.data.name]=len(obj.data.polygons)
        for leg in (-.217,.217):
            station=obj.matrix_world@Vector((.061,leg,0.))
            error,owner=cast_check(support,owners,station,d=.29,above=.071)
            if error is None or abs(error)>.018:
                issues.append(dict(check="seat_support",id=key,foot=leg,error_m=error,floor_component=owner))
            elif error is not None:
                max_error=max(max_error,abs(error))
    if dict(counts)!={"L1":981,"L2":462} or set(actual)!={x["id"] for x in data["seats"]}:
        issues.append(dict(check="seat_counts",actual=dict(counts)))
    if len(by_row["L1"])!=25 or len(by_row["L2"])!=12:
        issues.append(dict(check="row_counts",actual={k:len(a) for k,a in by_row.items()}))
    official=data["auditorium_capacity"]
    if sum(counts.values())!=official["computed_sum"] or sum(counts.values())-official["official_total_column"]!=official["official_difference_count"]:
        issues.append(dict(check="capacity_accounting",official=official,actual=dict(counts)))
    return dict(seats_by_level=dict(counts),physical_auditorium_seat_total=sum(counts.values()),
                official_overview_capacity=official["official_total_column"],official_subtotal_difference=official["official_difference_count"],
                row_counts={k:dict(v) for k,v in by_row.items()},
                maximum_seat_location_error_m=max_pos,maximum_seat_support_error_m=max_error,
                physical_foot_support_samples=2*len(actual),seat_mesh_polygons=dict(seat_tris))


def screen_check(data,objects,basis,problems):
    inverse=basis.inverted()
    seen={}
    for screen in data["screen_checks"]:
        id=screen["component_id"]
        obj=objects[id]
        target_mat=screen["material"]
        indices={i for f in obj.data.polygons if obj.data.materials[f.material_index].name==target_mat for i in f.vertices}
        pts=[inverse@(obj.matrix_world@obj.data.vertices[i].co) for i in indices]
        dims=[float(max(p[i] for p in pts)-min(p[i] for p in pts)) for i in (1,2)]
        expect=[screen["screen_face_width_m"],screen["screen_face_height_m"]]
        if max(abs(a-b) for a,b in zip(dims,expect))>.013:
            problems.append(dict(check="screen_size",component_id=id,expected=expect,measured=dims))
        seen[id]=dict(expected_m=expect,saved_mesh_dimensions_m=dims)
    return seen


def capacity_checks(data,objects,problems):
    room_summary={}
    for id,expected,summary in (("L2-MEET1",{"inner":23,"outer":26,"reserve_candidate":4},[53,49,50]),
                                ("L2-MEET2",{"inner":20,"outer":18},[38,38,36])):
        represented=Counter(obj.get("conference_seat_band") for obj in objects.values() if obj.get("room_id")==id and obj.get("conference_seat_band"))
        if dict(represented)!=expected:
            problems.append(dict(check="conference_seats",room_id=id,actual=dict(represented)))
        room_summary[id]=dict(physical_objects=dict(represented),official_overview_capacity=summary[0],
                              official_detailed_configured_capacity=summary[1],older_official_capacity=summary[2])
    return room_summary


def east_step_check(data,objects,basis,issues):
    row=next(item for item in data["stair_flights"] if item["id"]=="site.east.wide_steps")
    step,names=terrain_tree([objects[row["id"]]])
    (outer,inner)=(35.72,31.02)
    mid_high,mid_low=row["intermediate_landing_u_m"]
    middle=row["intermediate_landing_z_m"]
    z0,z1=row["z0"],row["z1"]
    result=[]
    for width_offset in (0.,-13.82,13.82):
        levels=[]
        for a,b,lower,higher,count in ((outer,mid_low,z0,middle,row["run_riser_counts"][0]),
                                       (mid_high,inner,middle,z1,row["run_riser_counts"][1])):
            for index in range(count):
                u=a+(b-a)*(index+.5)/count
                expected=lower+(higher-lower)*index/count
                delta,owner=cast_check(step,names,basis@Vector((u,width_offset,expected)))
                levels.append(dict(u_local_m=u,z_expected_m=expected,z_error_m=delta))
                if delta is None or abs(delta)>.012:
                    issues.append(dict(check="actual_east_tread",u_local_m=u,v_local_m=width_offset,delta_m=delta))
        levels.extend(dict(u_local_m=u,z_expected_m=middle,z_error_m=cast_check(step,names,basis@Vector((u,width_offset,middle)))[0])
                      for u in (mid_high+.072,(mid_high+mid_low)*.5,mid_low-.072))
        if any(i["z_error_m"] is None or abs(i["z_error_m"])>.012 for i in levels[-3:]):
            issues.append(dict(check="actual_east_mid_landing",v_local_m=width_offset,stations=levels[-3:]))
        result.append(dict(v_local_m=width_offset,physical_stair_stations=levels))
    return dict(run_counts=row["run_riser_counts"],middle_landing_depth_m=mid_low-mid_high,
                middle_landing_display_z_m=middle,checks=result)


def image_files(problems):
    visual_map={}
    for p in sorted(VISUAL.glob("*.png")):
        with p.open("rb") as f:
            h=f.read(24)
        if h[:8]!=b"\x89PNG\r\n\x1a\n":
            problems.append(dict(check="image_open",name=p.name));continue
        w,h=struct.unpack(">II",h[16:24])
        if w<1300 or h<850:
            problems.append(dict(check="image_size",name=p.name,width=w,height=h))
        visual_map[p.name]={"width":w,"height":h,"sha256":sha(p)}
    return visual_map


def site_readback(objects,basis):
    actual_profiles={}
    supporting=[obj for obj in objects.values() if (obj.get("level_id")=="site" and obj.get("walk_role")=="support")
                or obj.get("component_id") in {"foyer.L1.walk_floor","backstage.west_service_floor"}]
    field,names=terrain_tree(supporting)
    for id,a,b,axis,transect in (("east_centre",28.75,43.10,"u",0.),("east_north",29.77,42.70,"u",14.2),
                                 ("east_south",29.77,42.70,"u",-14.2),("west",-36.30,-25.60,"u",4.4),
                                 ("north",-13.42,-3.61,"u",16.675),("south",-22.45,-15.43,"v",3.31)):
        pts=[]
        for j in range(math.ceil((b-a)/.055)+1):
            t=min(a+j*.055,b)
            u,v=(t,transect) if axis=="u" else (transect,t)
            p,n,i,d=field.ray_cast(basis@Vector((u,v,19.22)),DOWN,6.)
            pts.append(dict(uv_m=[u,v],z=None if p is None else float(p.z),component=None if p is None else names[i]))
        actual_profiles[id]=pts
    hulls={}
    to_local=basis.inverted()
    for obj in objects.values():
        if obj.get("component_group") not in {"site_hardscape","roof","facade_east","facade_west","facade_north","facade_south"}:
            continue
        transform=to_local@obj.matrix_world
        points=[Vector((pos.x,pos.y)) for pos in (transform@v.co for v in obj.data.vertices)]
        if len(points)>2:
            hulls[obj["component_id"]]=[list(points[index]) for index in convex_hull_2d(points)]
    return dict(profiles=actual_profiles,component_envelopes_uv=hulls)


def check_layers(data,objects):
    expected={r["id"] for r in read("evidence.json")["records"]}|set(read("campus_input.json")["frozen_source_ids"])
    for key,row in objects.items():
        if row.get("part_id")!=data["part_id"] or row.get("geometry_revision")!=data["geometry_revision"]:
            raise ValueError(key)
        if not set(json.loads(row.get("source_ids_json","[]"))) <= expected:
            raise ValueError("nonexistent reference "+key)
        if any(not math.isfinite(x) for p in row.matrix_world for x in p):
            raise ValueError("Nonfinite transform "+key)


def main():
    opt=argparse.ArgumentParser()
    opt.add_argument("--images",action="store_true")
    opt.add_argument("--output",default="几何与通行专项回读.json")
    args=opt.parse_args(sys.argv[sys.argv.index("--")+1:])
    data=read("model.json")
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    campus=bpy.data.collections[data["collection"]]
    meshes=[obj for obj in campus.all_objects if obj.type=="MESH"]
    objects={obj.get("component_id"):obj for obj in meshes}
    check_layers(data,objects)
    problems=[]
    if None in objects or len(meshes)!=len(objects):
        problems.append(dict(check="assembly_ids",mesh_objects=len(meshes),unique_ids=len(objects)))
    basis=mesh_basis(data)
    support,so=terrain_tree([o for o in meshes if o.get("walk_role") in {"support","both"}])
    obstacle,oo=terrain_tree([o for o in meshes if o.get("walk_role") in {"obstacle","both"}])
    paths=route_check(data,support,so,obstacle,oo,basis.inverted(),problems)
    seats=seat_check(data,objects,basis,support,so,problems)
    stage=screen_check(data,objects,basis,problems)
    meeting=capacity_checks(data,objects,problems)
    stairs=east_step_check(data,objects,basis,problems)
    transitions=[]
    for u in (29.45,29.53,29.67,29.72,29.77,29.86,30.04):
        error,owner=cast_check(support,so,basis@Vector((u,0.,18.45)),d=.31,above=.06)
        transitions.append(dict(u_local_m=u,delta_z_m=error,owner=owner))
        if error is None or abs(error)>.011:
            problems.append(dict(check="main_threshold",u_local_m=u,delta_z_m=error))
    for name,digest in data["source_sha256"].items():
        if sha(HERE/name)!=digest:
            problems.append(dict(check="input_hash",name=name))
    images=image_files(problems) if args.images else None
    result=dict(passed=not problems,issues=problems,manifest_sha256=sha(HERE/"model.json"),blend_sha256=sha(HERE/"model.blend"),
                unique_mesh_objects=len(objects),physical_seat_validation=seats,circulation_and_grades=paths,
                installed_stage_screens=stage,meeting_room_capacity=meeting,east_main_stairs=stairs,main_east_threshold=transitions,
                site=data["site"],actual_site_readback=site_readback(objects,basis),verified_images=images)
    (HERE/args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    problem_groups=Counter((p["check"],p.get("id",p.get("room_id",""))) for p in problems)
    print(json.dumps(dict(passed=not problems,problem_groups=[(*k,v) for k,v in problem_groups.items()],
                          paths=paths,seat_count=seats["seats_by_level"],screens=stage),ensure_ascii=False),flush=True)
    if problems:
        raise ValueError(f"{len(problems)} issues in saved .blend; details in {args.output}")


if __name__=="__main__":
    main()
