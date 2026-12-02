"""Inspect the saved Blender objects, capacities, thresholds, stairs and room access."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"共享"))
from check_model import make_tree

UP=Vector((0.,0.,1.))


def reading():
    return json.loads((HERE/"model.json").read_text(encoding="utf-8"))


def system(data):
    basis=data["basis"]
    origin=Vector(basis["origin_xy"])
    east=Vector(basis["local_east"])
    north=Vector(basis["local_north"])
    def world(x,y,z):
        return Vector([*(origin+x*east+y*north),z])
    def local(p):
        xy=p.xy-origin
        return Vector((xy.dot(east),xy.dot(north),p.z))
    return world,local


def ray_down(tree,point,above=.10,below=.25):
    return tree.ray_cast(point+UP*above,-UP,above+below)[0]


def routes(data,surface,barrier,local,issues):
    counter=defaultdict(int)
    for path in data["paths"]:
        key=path["id"]
        coords=[Vector(p) for p in path["points"]]
        margin=path["clearance_m"]
        for j,p in enumerate(coords,1):
            t=ray_down(surface,p,above=.08,below=.17)
            counter["stations"]+=1
            if t is None or abs(t.z-p.z)>.03:
                issues.append({"type":"route_station","id":key,"point":j,"local_xyz":list(local(p)),
                               "height_delta":None if t is None else t.z-p.z})
        for k,(a,b) in enumerate(zip(coords[:-1],coords[1:],strict=True),1):
            delta=b-a
            if delta.length<1e-5:
                continue
            side=Vector((-delta.y,delta.x,0.)).normalized()
            for shoulder in (0.,margin,-margin):
                for h in (.64,1.48):
                    hit=barrier.ray_cast(a+shoulder*side+UP*h,delta.normalized(),delta.length)[0]
                    counter["clearance_rays"]+=1
                    if hit is not None:
                        issues.append({"type":"route_collision","id":key,"segment":k,"shoulder_m":shoulder,
                            "probe_height_m":h,"hit_local_xyz":list(local(hit))})
            steady=abs(delta.z)<.023
            steps=max(1,math.ceil(delta.length/.119))
            tolerance=.036 if steady else .179
            for i in range(1,steps):
                p=a+delta*i/steps
                t=ray_down(surface,p,above=.201,below=.30)
                counter["dense_ground_samples"]+=1
                if t is None or abs(t.z-p.z)>tolerance:
                    issues.append({"type":"route_dense_support","id":key,"segment":k,"sample_local_xyz":list(local(p)),
                                   "height_delta":None if t is None else t.z-p.z,"limit_m":tolerance})
    return dict(counter)


def thresholds(data,index,depsgraph,world,issues):
    result=[]
    for item in data["threshold_audits"]:
        a,b=item["x_bounds_m"]
        y0,y1=item["y_bounds_m"]
        z=item["display_z_m"]
        prefix="front" if item["id"]=="west" else "court"
        active=[item["first"],item["threshold"],item["last"],f"foyer.{prefix}.wall.column",
                f"foyer.{prefix}.wall.stone",f"foyer.{prefix}.frame.frame"]
        trees={name:make_tree([index[name]],depsgraph) for name in active if name in index}
        sample=[]
        for region,options,expect in (("before",(a-.37,a-.096,a-.004),item["first"]),
                         ("within",(a+.004,a+(b-a)*.265,(a+b)*.5,a+(b-a)*.781,b-.004),item["threshold"]),
                         ("after",(b+.004,b+.105,b+.362),item["last"])):
            for point in (.113,.245,.38,.50,.62,.755,.887):
                y=y0+(y1-y0)*point
                for x in options:
                    p=world(x,y,z)
                    hits=[]
                    for name,tree in trees.items():
                        q=ray_down(tree,p,above=.092,below=.019)
                        if q is not None:
                            hits.append({"object":name,"z_m":float(q.z)})
                    entry={"side":region,"local_xy_m":[x,y],"expected":expect,"hits":hits}
                    sample.append(entry)
                    if len(hits)!=1 or hits[0]["object"]!=expect or abs(hits[0]["z_m"]-z)>.002:
                        issues.append({"type":"threshold_top_mismatch","door":item["id"],**entry})
        result.append({"id":item["id"],"sample_count":len(sample),"display_z_m":z,"samples":sample})
    return result


def room_access(data,obstacles,support,world,issues):
    elevations={r["id"]:r["floor_z_m"] for r in data["levels"]}
    reports=[]
    for r in data["rooms"]:
        xy=r.get("entrance_local_xy")
        if not xy:
            continue
        z=elevations[r["level"]]
        axis=0 if r["id"].startswith("S.") and r["id"].endswith(".AV") else 1
        d=Vector((.53,0.)) if axis==0 else Vector((0.,.53))
        p,q=Vector(xy)-d,Vector(xy)+d
        start,end=world(*p,z),world(*q,z)
        vector=end-start
        samples=[ray_down(support,t,.095,.16) for t in (start,(start+end)*.5,end)]
        has_floor=all(t is not None and abs(t.z-z)<.027 for t in samples)
        no_wall=all(obstacles.ray_cast(start+UP*h,vector.normalized(),vector.length)[0] is None for h in (.65,1.46))
        entry={"room_id":r["id"],"centre_xy_m":xy,"has_floor":has_floor,"clear_door":no_wall}
        reports.append(entry)
        if not has_floor or not no_wall:
            issues.append({"type":"room_door_crossing",**entry})
    return reports


def inspect_assets(data,index,local,issues):
    valid=data["expected_room_assets"]
    layers={row["id"]:row["floor_z_m"] for row in data["levels"]}
    rooms={row["id"]:row for row in data["rooms"]}
    yields=defaultdict(lambda:defaultdict(dict))
    for o in index.values():
        room=o.get("room_id")
        tag=o.get("asset_type")
        code=o.get("fixture_id")
        if not (room and tag and code):
            continue
        yields[room][tag].setdefault(code,[]).append(o)
    result={}
    for room,expect in valid.items():
        row={}
        result[room]=row
        x0,y0,x1,y1=rooms[room]["local_bounds_m"]
        counts={"stored":0,"table_seats":0}
        types=yields[room]
        for tag in ("controlled_chair","movable_rectangular_table","fixed_oval_table"):
            if tag not in expect:
                continue
            pieces=types.get(tag,{})
            row[tag]=len(pieces)
            if len(pieces)!=expect[tag]:
                issues.append({"type":"inventory_count","room":room,"asset":tag,"expected":expect[tag],"found":len(pieces)})
            for key,objs in pieces.items():
                pts=[local(ob.matrix_world@Vector(p)) for ob in objs for p in ob.bound_box]
                (a,b,z),(c,d,h)=[tuple(v(p[i] for p in pts) for i in (0,1,2)) for v in (min,max)]
                if max(x0-a,y0-b,c-x1,d-y1)>.067 or z<layers[rooms[room]["level"]]-.026 or not .29<h-z<1.25:
                    issues.append({"type":"constant_room_asset_bounds","room":room,"asset":key,
                        "extent_local":[a,b,z,c,d,h],"room_xy_m":[x0,y0,x1,y1]})
                if tag=="controlled_chair" and any(ob.get("storage") for ob in objs):
                    counts["stored"]+=1
                if tag=="fixed_oval_table":
                    counts["table_seats"]+=int(objs[0].get("table_seats",0))
        if "chairs_stored" in expect:
            row["chairs_stored"]=counts["stored"]
            row["chairs_in_table_layout"]=row["controlled_chair"]-counts["stored"]
            if row["chairs_stored"]!=expect["chairs_stored"] or row["chairs_in_table_layout"]!=expect["chairs_in_table_layout"]:
                issues.append({"type":"chairs_placed_or_stored","room":room,"expected":expect,"found":row})
        if "chairs_at_oval" in expect:
            row["chairs_at_oval"]=counts["table_seats"]
            if row["chairs_at_oval"]!=expect["chairs_at_oval"]:
                issues.append({"type":"fixed_table_capacity","room":room,"expected":expect,"found":row})
    return result


def sculptures(data,index,surface,deps,world,local,issues):
    info=[]
    for spec in data["guardian_contacts"]:
        name=spec["id"]
        plinth=index[f"site.guardian.{name}.stone_plinth.stone"]
        body=index[f"site.guardian.{name}.body.sculpt"]
        group={"id":name,"mesh_vertices":len(body.data.vertices)}
        info.append(group)
        if len(body.data.vertices)<800 or body.get("pose_state")!="photo_estimated" or body.get("placement_state")!="inferred":
            issues.append({"type":"sculpture_data_geometry_or_state","landmark":name})
        samples=[]
        for v in plinth.data.vertices:
            p=plinth.matrix_world@v.co
            low=local(p)
            if low.z<11.684:
                z=ray_down(surface,p,above=.11,below=.21)
                error=None if z is None else z.z-p.z
                samples.append(error)
        group["plinth_bottom_samples"]=len(samples)
        group["maximum_display_support_error_m"]=max((abs(a) for a in samples if a is not None),default=None)
        if not samples or any(e is None or abs(e)>.022 for e in samples):
            issues.append({"type":"landmark_contact","landmark":name,**group})
        top=spec["plinth_top_m"]
        tables={"plinth":make_tree([plinth],deps),"body.sculpt":make_tree([body],deps),
                "details.sculpt":make_tree([index[f"site.guardian.{name}.details.sculpt"]],deps)}
        hits=[]
        for row in spec["contacts_local"]:
            x,y=row["xy_m"]
            cap=ray_down(tables["plinth"],world(x,y,top),above=.09,below=.03)
            toe=tables[row["object"]].ray_cast(world(x,y,top-.069),UP,.19)[0]
            clearance=None if toe is None or cap is None else float(toe.z-cap.z)
            touches=clearance is not None and -.046<clearance<=.004
            hits.append({"id":row["id"],"xy_m":[x,y],"signed_clearance_m":clearance,"touches":touches})
            if not touches:
                issues.append({"type":"plinth_to_sculpture_gap","landmark":name,"sample":hits[-1]})
        x,y=spec["ball_and_paw_xy_m"]
        prow=tables["body.sculpt"].ray_cast(world(x,y,top+.055),UP,.240)[0]
        ball=tables["details.sculpt"].ray_cast(world(x,y,top+.261),-UP,.255)[0]
        ball_gap=None if prow is None or ball is None else float(prow.z-ball.z)
        hits.append({"id":"forepaw_on_carved_ball","xy_m":[x,y],"signed_clearance_m":ball_gap,
                     "touches":ball_gap is not None and -.129<ball_gap<=.006})
        if not hits[-1]["touches"]:
            issues.append({"type":"plinth_ball_to_paw_gap","landmark":name,"sample":hits[-1]})
        group["support_contact_points"]=hits
    return info


def wall_bounds(data,objects,local,errors):
    result={}
    for wing in ("N","S","SW"):
        geometry=data["selected_geometry"]["wing_outlines_local"][wing]["coordinates"][0]
        expected=[min(p[0] for p in geometry),min(p[1] for p in geometry),
                  max(p[0] for p in geometry),max(p[1] for p in geometry)]
        walls=[ob for ob in objects if ob["component_id"].startswith(f"ext.{wing}.") and ob["role"]=="wall"]
        pts=[local(ob.matrix_world@v.co) for ob in walls for v in ob.data.vertices]
        measured=[min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts)]
        discrepancy=max(abs(a-b) for a,b in zip(expected,measured,strict=True))
        result[wing]={"wall_objects":len(walls),"local_xy_m":measured,"max_dimension_roundtrip_m":discrepancy}
        if discrepancy>.003:
            errors.append({"type":"wing_wall_extent","wing":wing,"actual":measured,"expected":expected})
    return result


def furniture_footprints(data,index,local,errors):
    rooms={r["id"]:r["local_bounds_m"] for r in data["rooms"]}
    count=0
    excess=0.
    for obj in index.values():
        if not obj.get("fixture_id") or obj.get("role") not in {"furniture","equipment"}:
            continue
        x0,y0,x1,y1=rooms[obj["room_id"]]
        extents=[local(obj.matrix_world@Vector(p)) for p in obj.bound_box]
        over=max(x0-min(p.x for p in extents),y0-min(p.y for p in extents),
                 max(p.x for p in extents)-x1,max(p.y for p in extents)-y1)
        count+=1
        excess=max(excess,over)
        if over>.070:
            errors.append({"type":"fixture_crosses_room_envelope","room":obj["room_id"],
                           "fixture":obj["fixture_id"],"excess_m":over})
    return {"checked_mesh_components":count,"maximum_extra_to_proposed_room_m":excess}


def main():
    data=reading()
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    objects=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    deps=bpy.context.evaluated_depsgraph_get()
    support=make_tree([o for o in objects if o.get("walk_role") in {"support","both"}],deps)
    barrier=make_tree([o for o in objects if o.get("walk_role") in {"obstacle","both"}],deps)
    index={o["component_id"]:o for o in objects}
    world,local=system(data)
    errors=[]
    route=routes(data,support,barrier,local,errors)
    doors=room_access(data,barrier,support,world,errors)
    transitions=thresholds(data,index,deps,world,errors)
    fitted=inspect_assets(data,index,local,errors)
    guardians=sculptures(data,index,support,deps,world,local,errors)
    walls=wall_bounds(data,objects,local,errors)
    furnishing_bounds=furniture_footprints(data,index,local,errors)
    roof_z={}
    for cam,key in (("N","north"),("S","south")):
        part=index[f"roof.{key}.lintel"]
        h=max((part.matrix_world@v.co).z for v in part.data.vertices)
        expected=data["selected_geometry"]["roof_vertical_edges_m"][cam]["cap_top"]
        roof_z[cam]=float(h)
        if abs(h-expected)>.005:
            errors.append({"type":"parapet_elevation","wing":cam,"actual_m":h,"expected_m":expected})
    result={"passed":not errors,"saved_mesh_count":len(objects),"circulation":route,"accessible_door_checks":doors,
            "threshold_tests":transitions,"room_inventory":fitted,"guardians":guardians,"parapet_z_m":roof_z,
            "wing_wall_projection_bounds":walls,"furnishing_bound_checks":furnishing_bounds,"issues":errors}
    (HERE/"模型专项复核.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"passed":not errors,"saved_mesh_count":len(objects),"route":route,"threshold_count":[r["sample_count"] for r in transitions],
                      "room_doors_sampled":len(doors),"count_by_room":fitted,"guardians":guardians,
                      "issues_count":len(errors),"issues_excerpt":errors[:30]},ensure_ascii=False))
    if errors:
        raise RuntimeError(f"{len(errors)} model issues")


if __name__=="__main__":
    main()
