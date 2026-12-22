
"""Read ramp, corridor, gallery and stair dimensions from a reopened 204 mesh."""

from hashlib import file_digest
from math import dist
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from registration import SiteFrame


def read(path):
    return json.loads(path.read_text("utf-8"))


def vertices(obj):
    return [obj.matrix_world@vertex.co for vertex in obj.data.vertices]


def tree(objects):
    verts,faces=[],[]
    for obj in objects:
        base=len(verts)
        verts.extend(vertices(obj))
        faces.extend([base+i for i in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(verts,faces)


def uv_bounds(frame,obj):
    pts = [frame.uv(p.x,p.y) for p in vertices(obj)]
    return [min(a[0] for a in pts),min(a[1] for a in pts),
            max(a[0] for a in pts),max(a[1] for a in pts)]


def local_ray(frame,bvh,start,end):
    a,b=(Vector(frame.xyz(p)) for p in (start,end))
    diff=b-a
    return bvh.ray_cast(a,diff.normalized(),diff.length)[0]


def top_at(frame,bvh,u,v,z):
    return local_ray(frame,bvh,(u,v,z+.21),(u,v,z-.47))


def intervals(rows,minimum=0.):
    found=[]
    start=None
    for location,clear in rows:
        if clear:
            start = location if start is None else start
            end = location
        elif start is not None:
            if end-start>=minimum:
                found.append([start,end])
            start=None
    if start is not None and end-start>=minimum:
        found.append([start,end])
    return found


def audit_ramp(frame, doc, objects, obstacles):
    record=doc["lift_access_ramp"]
    bounds=uv_bounds(frame,objects["lift-access-ramp"])
    assert max(abs(a-b) for a,b in zip(bounds,record["modeled_bounds_local_uv_m"]))<.002
    west,south,east,north=bounds
    u=(west+east)/2
    _,bend,_=record["steps"]
    v_break=bend["v_m"]
    levels=record["levels"]
    high,low=levels["landing"],levels["toe"]
    west_source=record["drawing_scale_estimate_local_uv_m"]
    assert max(abs(a-b) for a,b in zip(bounds,west_source))<.015
    ramp=tree([objects["lift-access-ramp"]])
    approach=tree([objects["lift-access-approach"]])
    surface=tree([objects["display-ground"]])
    assert not approach.overlap(tree([objects["local-walkway-bypass"]])), "Approach intersects the north bypass"
    ctx=next(o for o in bpy.data.objects if o.get("component_id")=="reference-context")
    context=tree([ctx])

    def design_z(v):
        return high-max(0.,(v-v_break)/(north-v_break))*(high-low)

    readings=[]
    max_under_gap=0.
    for i in range(31):
        v=south+.023+(north-south-.046)*i/30
        for x in (u-.40,u,u+.40):
            z=design_z(v)
            hit=top_at(frame,ramp,x,v,z)
            assert hit is not None and abs(hit.z-z)<.006,(x,v,z,hit)
            grade=top_at(frame,surface,x,v,z)
            if grade is None:
                grade=top_at(frame,context,x,v,z)
            assert grade is not None,(x,v,z)
            underside=local_ray(frame,ramp,(x,v,grade.z-.18),(x,v,z+.05))
            assert underside is not None and underside.z-grade.z<=.03,(x,v,grade,underside)
            max_under_gap=max(max_under_gap,underside.z-grade.z)
            if x==u:
                readings.append({"local_v_m":v,"saved_ramp_z_m":hit.z,"saved_grade_z_m":grade.z})

    toe_high=top_at(frame,ramp,u,north-.014,low)
    toe_approach=top_at(frame,approach,u,north+.014,low)
    assert toe_high is not None and toe_approach is not None
    toe_jump=abs(toe_high.z-toe_approach.z)
    assert toe_jump<.01,(toe_high,toe_approach)
    a,b=readings[-1],next(s for s in readings if s["local_v_m"]>v_break+.115)
    skin=abs(a["saved_ramp_z_m"]-b["saved_ramp_z_m"])/abs(a["local_v_m"]-b["local_v_m"])
    assert abs(skin-record["slope_m_per_m"])<.002

    rail=tree([objects["lift-access-ramp-handrails"]])
    lane=[]
    for i in range(8):
        v=v_break+.36+(north-v_break-.72)*i/7
        z=design_z(v)+.935
        hits=[local_ray(frame,rail,(u,v,z),(x,v,z)) for x in (west-.05,east+.05)]
        assert all(h is not None for h in hits),(v,hits)
        lane.append(dist(hits[0],hits[1]))
    gap_a,gap_b=record["landing_opening_local_v_m"]
    slots=[]
    for i in range(156):
        v=south+.01+i*.010
        clear=all(local_ray(frame,obstacles,(east-.31,v,high+h),(east+.32,v,high+h)) is None
                  for h in (.66,1.06,1.48))
        slots.append((v,clear))
    actual_gap=max(intervals(slots,.39),key=lambda ab:ab[1]-ab[0])
    width=actual_gap[1]-actual_gap[0]
    assert width>=gap_b-gap_a-.09,(actual_gap,record["landing_opening_local_v_m"])
    bridge=tree([objects["lift-access-ramp"],objects["L1-lift-gallery-slab"]])
    seam_v=(gap_a+gap_b)/2
    joins=[top_at(frame,bridge,east+dx,seam_v,high) for dx in (-.09,-.025,0.,.025,.09)]
    assert all(h is not None and abs(h.z-high)<.01 for h in joins),joins
    path=next(p for p in doc["paths"] if p["id"]==record["path_id"])
    route_length=sum(dist(a,b) for a,b in zip(path["points"],path["points"][1:]))
    return {
        "deck_bounds_local_uv_m":bounds,"deck_width_m":east-west,"deck_length_m":north-south,
        "slope_m_per_m":skin,"slope_run_m":north-v_break,"toe_join_jump_m":toe_jump,
        "min_clear_below_handrail_m":min(lane),"floor_landing_clear_portal_m_at_1cm_grid":width,
        "landing_joint_max_z_error_m":max(abs(h.z-high) for h in joins),
        "largest_underside_gap_above_saved_grade_m":max_under_gap,
        "transverse_section_probes":len(readings)*3,
        "length_of_route_from_mapped_road_to_lift_m":route_length,
        "center_profile_from_saved_mesh":readings,
    }


def audit_gallery(frame, doc, objects, obstacles):
    spec=doc["elevator_attachment"]
    shaft=uv_bounds(frame,objects["L1-lift-shaft-enclosure"])
    slab=uv_bounds(frame,objects["L1-lift-gallery-slab"])
    assert abs((shaft[2]-shaft[0])-3.18)<.003,shaft
    assert abs((shaft[3]-shaft[1])-2.89)<.003,shaft
    assert abs((slab[2]-slab[0])-3.18)<.003,slab
    u_l,u_r,tip=shaft[0],shaft[2],shaft[3]
    u_mid=(u_l+u_r)/2
    m=(u_l+u_r)/2
    out=[]
    for level in doc["levels"]:
        name,z=level["id"],level["floor_z_m"]
        parts=[item for key,item in objects.items() if key in {
            f"{name}-north-belt-masonry",f"{name}-north-belt-window-infill",
            f"{name}-north-belt-frame-and-sash"}]
        exterior=tree(parts)
        stations=[]
        for i in range(598):
            u=4.43+i*.05
            blocked=(abs(u-m)<.95 or
                     local_ray(frame,exterior,(u,frame.spine+.45,z+1.59),
                               (u,frame.spine-.35,z+1.59)) is not None)
            stations.append((u,not blocked))
        open_windows=intervals(stations,.47)
        assert len(open_windows)==(0 if name=="L1" else 4),(name,open_windows)
        assert all(local_ray(frame,exterior,(sum(span)/2,frame.spine+.40,z+.63),
                             (sum(span)/2,frame.spine-.32,z+.63)) is not None
                   for span in open_windows)
        bridge=tree([objects[f"{name}-lift-gallery-slab"],objects[f"{name}-deck"],
                     objects[f"{name}-gallery-entry-joint"]])
        at_join=[top_at(frame,bridge,u_mid,frame.spine+dv,z) for dv in (-.14,-.03,.00,.03,.14)]
        assert all(p is not None and abs(p.z-z)<.007 for p in at_join),(name,at_join)
        portal_parts = [objects[f"{name}-north-belt-{suffix}"] for suffix in
                        ("masonry","frame-and-sash","sill-and-fascia")]
        portal = tree(portal_parts)
        low_rays = 0
        for du in (-.42,0.,.42):
            for height in (.055,.19,.24,.69,1.49):
                hit=local_ray(frame,portal,(m+du,frame.spine+.23,z+height),
                              (m+du,frame.spine-.35,z+height))
                assert hit is None,(name,du,height,hit)
                low_rays += 1
        doors={}
        for suffix in ("01","04","09"):
            room=next(r for r in doc["rooms"] if r["id"]==f"{name}-dorm-{suffix}")
            center=room["entry_x_m"]
            walk=frame.corridor_south
            scans=[]
            for i in range(101):
                x=center-.50+i*.010
                free=all(local_ray(frame,obstacles,(x,walk+.31,z+h),(x,walk-.22,z+h)) is None
                         for h in (.69,1.45))
                scans.append((x,free))
            widths=[b-a for a,b in intervals(scans,.45)]
            assert widths,(name,suffix,scans)
            doors[suffix]=max(widths)
        out.append({"level":name,"open_north_bays_local_u_m":open_windows,
                    "main_span_touch_error_m":max(abs(p.z-z) for p in at_join),
                    "portal_clearance_rays_including_ankle_height":low_rays,
                    "typical_room_entrance_width_m_at_1cm_grid":doors})
    return {
        "shaft_width_m":shaft[2]-shaft[0],"shaft_depth_m":shaft[3]-shaft[1],
        "physical_link_depth_to_recessed_wall_m":shaft[1]-slab[1],
        "plot_dimension_link_m":4.44,"connection_to_recess_extra_m":shaft[1]-slab[1]-4.44,
        "modeled_north_end_v_m":tip,"landings_and_corridors":out,
    }


def audit_stairs(frame, doc, objects, obstacles):
    output=[]
    by_id={r["id"]:r for r in doc["paths"]}
    for i in range(1,len(doc["levels"])):
        current=f"L{i}"
        route=by_id[f"{current}-to-L{i+1}-stair-west"]
        points=[(*frame.uv(x,y),z) for x,y,z in route["points"]]
        treads=tree([objects[f"{current}-west-stairs-treads"]])
        rail=tree([objects[f"{current}-west-stairs-handrails"]])
        max_error=0.
        foot_offsets=[]
        clearance=[]
        n=(len(points)-6)//2
        landing=points[2+n:4+n]
        sets = (points[2:2+n],points[4+n:4+2*n])
        rises=[]
        for row in sets:
            track=[]
            for u,v,z in row:
                for dx in (-.41,0.,.41):
                    hit=top_at(frame,treads,u+dx,v,z)
                    assert hit is not None and abs(hit.z-z)<.006,(u,v,z,hit)
                    max_error=max(max_error,abs(hit.z-z))
                    obstruction=local_ray(frame,obstacles,(u+dx,v,z+.06),(u+dx,v,z+3.7))
                    if obstruction is not None:
                        clearance.append(obstruction.z-z)
                track.append(hit.z)
            rises.extend(round(b-a,6) for a,b in zip(track,track[1:]))
            for i,(u,v,z) in enumerate(row):
                v_left=row[max(0,i-1)][1]
                v_right=row[min(len(row)-1,i+1)][1]
                dy=.03*(v_right-v_left)/(2 if 0<i<len(row)-1 else 1)
                y=v+dy
                for x in (u-.581,u+.580):
                    support=top_at(frame,treads,x,y,z)
                    contact=local_ray(frame,rail,(x,y,z-.055),(x,y,z+.075))
                    assert support is not None and contact is not None and abs(contact.z-support.z)<.011
                    foot_offsets.append(contact.z-support.z)
        for station in range(11):
            a,b=landing[0],landing[1]
            u=a[0]+(b[0]-a[0])*station/10
            p=top_at(frame,treads,u,a[1],a[2])
            assert p is not None and abs(p.z-a[2])<.007,(current,p)
        assert min(clearance,default=4)>2.00,(route["id"],min(clearance))
        output.append({
            "from":current,"to":f"L{i+1}","flight_treads_each":[len(s) for s in sets],
            "riser_height_min_max_m":[min(rises),max(rises)],"tread_mesh_top_max_error_m":max_error,
            "min_sampled_headroom_m":min(clearance,default=None),
            "post_anchors_checked":len(foot_offsets),"post_shoe_signed_offsets_m":[min(foot_offsets),max(foot_offsets)],
            "turn_landing_surface_samples":11,
        })
    return output


def audit(building):
    doc=read(building/"model.json")
    inputs=read(building/"campus_input.json")
    frame=SiteFrame(inputs["frozen_plan"],doc["geometry_design_variant"])
    bpy.ops.wm.open_mainfile(filepath=str(building/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    objs={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects}
    obs=tree([o for o in objs.values() if o.get("walk_role") in ("both","obstacle")])
    result={
        "passed":True,"saved_model_sha256":file_digest((building/"model.blend").open("rb"),"sha256").hexdigest(),
        "ramp":audit_ramp(frame,doc,objs,obs),"gallery":audit_gallery(frame,doc,objs,obs),
        "stairs":audit_stairs(frame,doc,objs,obs),
    }
    (building/"坡道外廊与楼梯保存网格回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("independent ramp/gallery/stair check passed")


if __name__=="__main__":
    audit(Path(sys.argv[sys.argv.index("--")+1]).resolve())

