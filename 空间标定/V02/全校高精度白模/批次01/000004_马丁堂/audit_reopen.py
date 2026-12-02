"""Supplement the shared inspection with dense ground support and room-extent sampling."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"共享"))
from check_model import make_tree


def audit_south_threshold(spec, index, depsgraph, origin, east, north, issues):
    """Ray-cast surfaces independently to detect coincident tops hidden by a combined BVH."""
    a,b=spec["longitudinal_bounds_local_m"]
    z=spec["floor_z_m"]
    groups={
        "landing":(spec["landing_component_id"],(a-.40,a-.15,a-.004)),
        "threshold":(spec["component_id"],(a+.004,a+.087,a+.19,a+.304,a+.5,b-.004)),
        "foyer_floor":(spec["floor_component_id"],(b+.004,b+.13,b+.46)),
    }
    candidates=[part for part,_ in groups.values()]+[
        "ext.south.wall.brick","ext.south.plinth.base","ext.south.f1.03.jambs.trim",
        "ext.south.f1.03.frame.frame","ext.south.f1.03.sidelights.frame",
    ]
    trees={}
    for identifier in candidates:
        if identifier not in index:
            issues.append({"state":"south_threshold_component_missing","component":identifier})
        else:
            trees[identifier]=make_tree([index[identifier]],depsgraph)
    samples=[]
    max_delta=0.
    for zone,(support,stations) in groups.items():
        for y in stations:
            for ratio in (-.454,-.333,-.141,0.,.141,.333,.454):
                x=ratio*spec["door_width_m"]
                xy=origin+east*x+north*y
                ray_top=z+(.10 if abs(ratio)<.26 else .026)
                point=Vector([*xy,ray_top])
                contacts=[]
                for identifier,tree in trees.items():
                    hit,normal,*_=tree.ray_cast(point,Vector((0,0,-1)),ray_top-z+.021)
                    if hit is not None:
                        contacts.append((identifier,float(hit.z),float(normal.z)))
                entry={"zone":zone,"local_xy_m":[x,y],"expected_top_component_id":support,
                       "hit_component_ids":[item[0] for item in contacts]}
                valid=False
                if len(contacts)==1:
                    name,found,normal_z=contacts[0]
                    delta=found-z
                    entry["display_z_m"]=found
                    entry["delta_m"]=delta
                    entry["normal_z"]=normal_z
                    max_delta=max(max_delta,abs(delta))
                    valid=name==support and abs(delta)<=.002 and normal_z>.999
                if not valid:
                    issues.append({"state":"south_threshold_support_missing_raised_or_coplanar","sample":entry})
                samples.append(entry)
    return {"sample_count":len(samples),"maximum_surface_delta_m":max_delta,
            "checked_zones":list(groups),"samples":samples}


def run():
    model=json.loads((HERE/"model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    objects=bpy.data.collections["Campus_Model"].all_objects
    depsgraph=bpy.context.evaluated_depsgraph_get()
    bvh=make_tree([o for o in objects if o.get("walk_role") in {"support","both"}],depsgraph)
    count=0
    max_flat=max_stair=0.
    issues=[]
    for route in model["paths"]:
        points=[Vector(p) for p in route["points"]]
        for a,b in zip(points,points[1:]):
            diff=b-a
            if diff.length<1e-6:
                continue
            n=max(1,math.ceil(diff.length/.091))
            stepped=abs(diff.z)>.093 and diff.length<.95
            for i in range(1,n):
                p=a+diff*(i/n)
                hit=bvh.ray_cast(p+Vector((0,0,.22)),Vector((0,0,-1)),.62)[0]
                count+=1
                if hit is None:
                    issues.append({"route":route["id"],"world_xyz":list(p),"state":"unsupported"})
                    continue
                error=abs(hit.z-p.z)
                if stepped:
                    max_stair=max(max_stair,error)
                else:
                    max_flat=max(max_flat,error)
                limit=.177 if stepped else .032
                if error>limit:
                    issues.append({"route":route["id"],"world_xyz":list(p),"delta_m":error,"tolerance_m":limit})
    frame=model["basis"]
    o,u,v=map(Vector,(frame["origin_xy"],frame["local_east"],frame["local_north"]))
    rooms={r["id"]:r for r in model["rooms"]}
    levels={r["id"]:r["floor_z_m"] for r in model["levels"]}
    fixture_checks=0
    for ob in objects:
        if not ob.get("room_id") or ob.type!="MESH":
            continue
        r=rooms[ob["room_id"]]
        x0,y0,x1,y1=r["local_bounds_m"]
        points=[ob.matrix_world@Vector(p) for p in ob.bound_box]
        xy=[((Vector(p[:2])-o).dot(u),(Vector(p[:2])-o).dot(v)) for p in points]
        lo_x=min(p[0] for p in xy)
        hi_x=max(p[0] for p in xy)
        lo_y=min(p[1] for p in xy)
        hi_y=max(p[1] for p in xy)
        extra=max(x0-lo_x,hi_x-x1,y0-lo_y,hi_y-y1)
        fixture_checks+=1
        if extra>.098:
            issues.append({"component":ob["component_id"],"room":r["id"],"outside_room_bounds_m":extra})
        if min(p.z for p in points)<levels[r["level"]]-.045:
            issues.append({"component":ob["component_id"],"room":r["id"],"state":"fixture_below_display_floor"})
    projected=[]
    for ob in objects:
        if ob.type=="MESH" and ob.get("role")=="wall" and ob.get("level_id")=="shell":
            for p in ob.bound_box:
                p=Vector((ob.matrix_world@Vector(p))[:2])-o
                projected.append((p.dot(u),p.dot(v)))
    extents=[max(p[axis] for p in projected)-min(p[axis] for p in projected) for axis in (0,1)]
    desired=model["selected_geometry"]["wall_dimensions_m"]
    if any(abs(a-b)>.01 for a,b in zip(extents,desired,strict=True)):
        issues.append({"state":"visible_wall_width_vs_manifest", "mesh_projected_extents_m":extents,"manifest":desired})
    index={ob.get("component_id"):ob for ob in objects if ob.get("component_id")}
    if any(ob.get("level_id")=="site" and ob.get("exhibit_shape") for ob in objects):
        issues.append({"state":"exterior_sculpture_placement_not_supported_at_main_stair"})
    if not any(key.startswith("site.south_main.square_terminal_piers.") for key in index):
        issues.append({"state":"missing_documented_south_piers"})
    if not any(key.startswith("site.north_main.plain_low_edges.") for key in index):
        issues.append({"state":"missing_documented_north_stair_edge"})
    south_threshold=audit_south_threshold(model["selected_geometry"]["south_main_threshold"],index,depsgraph,o,u,v,issues)
    roads=json.loads((HERE/"入口接地与数量.json").read_text(encoding="utf8"))["frozen_north_road_axis"]
    road_error=0.
    road_count=0
    for point in roads["stations"][1:-1]:
        x,y=point["local_xy_m"]
        z=point["frozen_z_m"]
        xy=o+u*x+v*y
        contact=bvh.ray_cast(Vector([*xy,z+.07]),Vector((0,0,-1)),.25)[0]
        if contact is None:
            issues.append({"state":"north_road_missing_display_support","local_xy_m":[x,y]})
            continue
        road_count+=1
        delta=abs(contact.z-z)
        road_error=max(delta,road_error)
        if delta>.025:
            issues.append({"state":"north_road_changed_relative_to_frozen_display","local_xy_m":[x,y],"difference_m":delta})
    sculpture_groups=model["selected_geometry"].get("venue_landmarks",[])
    for exhibit in sculpture_groups:
        landmark=[index.get(component) for component in exhibit["component_ids"]]
        if any(ob is None or ob.get("placement_state")!=exhibit["placement_state"] or
               ob.get("exhibit_shape")!=exhibit["shape"] for ob in landmark):
            issues.append({"state":"exhibit_provenance_readback_mismatch","landmark":exhibit["id"]})
            continue
        q=[ob.matrix_world@vertex.co for ob in landmark for vertex in ob.data.vertices]
        low,high=[Vector([fn(v[axis] for v in q) for axis in (0,1,2)]) for fn in (min,max)]
        center=(low+high)*.5
        center.z=low.z+.12
        contact=bvh.ray_cast(center,Vector((0,0,-1)),.25)[0]
        if contact is None or abs(contact.z-low.z)>.037:
            issues.append({"state":"exhibit_plinth_missed_actual_floor","landmark":exhibit["id"]})
    result={"passed":not issues,"dense_support_spacing_m":.091,"additional_route_samples":count,
            "maximum_continuous_ground_difference_m":max_flat,"maximum_discrete_tread_interpolation_difference_m":max_stair,
            "fixture_bounds_checked":fixture_checks,"actual_wall_xy_projected_dimensions_m":extents,
            "north_high_side_road_mesh_samples":road_count,"north_road_max_difference_to_frozen_m":road_error,
            "south_threshold":south_threshold,
            "sculpture_groups_with_placement_provenance_and_floor_samples":len(sculpture_groups),"failures":issues}
    (HERE/"自检细查.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({**result,"south_threshold":{k:v for k,v in south_threshold.items() if k!="samples"},
                      "failures":issues[:25]},ensure_ascii=False))
    if issues:
        raise RuntimeError(f"Additional model checks found {len(issues)} deviations")


if __name__=="__main__":
    run()
