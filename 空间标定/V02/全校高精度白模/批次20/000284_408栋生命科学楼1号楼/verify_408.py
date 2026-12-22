"""Reopen the saved 408-1 mesh for room access, window voids, seats and footing checks."""

from collections import Counter, deque
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
data=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
design=json.loads((HERE/"开工图坐标.json").read_text(encoding="utf-8"))
campus=json.loads((HERE/"campus_input.json").read_text(encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
objects={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"}
origin=Vector((*design["origin_xy_m"],design["candidate_floor_z_m"]))
xaxis=Vector((*design["u_axis"],0))
yaxis=Vector((*design["v_axis"],0))
up=Vector((0,0,1))

def xyz(u,v,z):
    return origin+xaxis*u+yaxis*v+up*z

def uvz(point):
    rel=Vector(point)-origin
    return rel.dot(xaxis),rel.dot(yaxis),rel.z

def make_tree(select):
    verts=[]
    faces=[]
    ids=[]
    for obj in select:
        start=len(verts)
        verts.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        for face in obj.data.polygons:
            faces.append(tuple(start+i for i in face.vertices))
            ids.append(obj["component_id"])
    return BVHTree.FromPolygons(verts,faces),ids

def verify_apertures():
    cases=[
        ("east","WALL.E.MAIN",(72.0,19.0,5.0),(72.0,22.1,5.0),-xaxis),
        ("south","WALL.S.MAIN",(21.3,-1.0,5.1),(24.2,-1.0,5.1),yaxis),
        ("north","WALL.N.MAIN",(20.8,89.5,5.1),(23.9,89.5,5.1),-yaxis),
        ("west","WALL.W.MAIN",(-1.0,17.9,3.10),(-1.0,21.7,3.10),xaxis),
        ("east_hall_door","WALL.E.MAIN",(72.0,43.7,1.30),(72.0,39.05,1.30),-xaxis),
        ("north_main_door","WALL.N.MAIN",(37.2,89.5,1.30),(40.5,89.5,1.30),-yaxis),
    ]
    check=[]
    for label,key,a,b,direction in cases:
        tree,_=make_tree([objects[key]])
        gap=tree.ray_cast(xyz(*a),direction,2.4)[0]
        body=tree.ray_cast(xyz(*b),direction,2.4)[0]
        assert gap is None and body is not None,(label,gap,body)
        check.append({"surface":label,"component_id":key,"void_world":list(xyz(*a)),"solid_control_world":list(body)})
    return check

support,support_ids=make_tree([o for o in objects.values() if o.get("walk_role") in {"support","both"}])
obstacles,_=make_tree([o for o in objects.values() if o.get("walk_role") in {"obstacle","both"}])
terrain,_=make_tree([objects["SITE.TERRAIN"]])
retained_sites=[]
for r in data["site_contacts"]:
    p=Vector(r["xyz"])
    hit,_,index,_=support.ray_cast(p+up*.08,-up,.25)
    assert hit is not None,r["id"]
    err=abs(hit.z-p.z)
    assert err<=.03,(r["id"],err)
    retained_sites.append({"id":r["id"],"expected":list(p),"actual":list(hit),
                           "support_id":support_ids[index],"error_m":err})

seat_positions={}
for id,obj in objects.items():
    if not id.startswith("L1.124.SEATS_"):
        continue
    positions=[]
    for face in obj.data.polygons:
        mat_slot=obj.data.materials[face.material_index].name
        if mat_slot!="soft" or len(face.vertices)!=4 or abs(face.area-.18396)>.0003 or face.normal.z<.99:
            continue
        center=obj.matrix_world@face.center
        loc,_,_,_=support.ray_cast(center-up*.17,-up,1.25)
        assert loc is not None,(id,"seat base has no support",list(center))
        assert abs((center.z-loc.z)-.493)<.005,(id,"seat base is not seated",center.z,loc.z)
        positions.append(tuple(round(v,4) for v in center))
    assert len(positions)==obj["seat_count"],(id,len(positions))
    seat_positions[id]=positions
total=sum(len(row) for row in seat_positions.values())
assert total==298 and len({p for row in seat_positions.values() for p in row})==total

roof_tree,roof_ids=make_tree([objects["ROOF.MAIN_DECK"],objects["ROOF.OUTER_SHALLOW_SLOPES"],objects["COURT.TWO_LOW_CAPS_AND_2F_RING"]])
height_results=[]
for title,u,v,expected in [("4F crown",35,3.13,19.95),("2F lowered band",35,53.0,8.90),
                           ("southern 1F cap",35,39,6.45),("northern 1F cap",35,58,6.40)]:
    hit,_,idx,_=roof_tree.ray_cast(xyz(u,v,40),-up,42)
    assert hit is not None,title
    actual=uvz(hit)[2]
    assert abs(actual-expected)<.06,(title,actual,expected)
    height_results.append({"range":title,"expected_to_L1_m":expected,"actual_to_L1_m":actual,
                           "component_id":roof_ids[idx]})

def verify_photo_details():
    azimuths={"E":(70.9, xaxis, lambda t,z:(73.,t,z)),
              "N":(88.2, yaxis, lambda t,z:(t,90.8,z))}
    measured=[]
    for face,coord in [("E",22.10),("N",53.30)]:
        axis,outward,start=azimuths[face]
        ab=0 if face=="E" else 1
        for i,z,expected in [(2,8.52,.82),(3,13.045,.80),(4,17.32,1.16)]:
            id=f"SHELL.COURSE.{i}"
            cv_tree,_=make_tree([objects[id]])
            p=cv_tree.ray_cast(xyz(*start(coord,z)),-outward,4.)[0]
            assert p is not None,(face,id)
            offset=uvz(p)[ab]-axis
            assert abs(offset-expected)<.015,(face,id,offset,expected)
            if face=="E":
                edge_use=Counter(tuple(sorted(edge)) for poly in objects[id].data.polygons for edge in poly.edge_keys)
                assert all(n==2 for n in edge_use.values()),(id,"open section")
            measured.append({"direction":face,"component_id":id,"z_above_L1_m":z,"front_projection_m":offset})
        glass=f"GLASS.{face}.MAIN.L4"
        gt,_=make_tree([objects[glass]])
        station=26.2 if face=="E" else 39.8
        p=gt.ray_cast(xyz(*start(station,14.65)),-outward,4.)[0]
        assert p is not None,(face,glass)
        recession=axis-uvz(p)[ab]
        assert abs(recession-(1.049 if face=="E" else 1.089))<.018,(face,recession)
        measured.append({"direction":face,"component_id":glass,"glazing_back_from_wall_m":recession})
        pier_id=f"L4.LOGGIA.{face}.MAIN.PIERS"
        post_positions=data["facts_and_checks"]["photo_facade_details"]["gallery"][f"{face}.MAIN"]["post_stations_m"]
        post=min(post_positions,key=lambda t:abs(station-t))
        pt,_=make_tree([objects[pier_id]])
        p=pt.ray_cast(xyz(*start(post,15.01)),-outward,4.)[0]
        assert p is not None,(face,pier_id)
        front=uvz(p)[ab]-axis
        flange=.39
        u,v=(axis+flange,post) if face=="E" else (post,axis+flange)
        support_tree,_=make_tree([objects["SHELL.COURSE.3"]])
        hit=support_tree.ray_cast(xyz(u,v,13.55),-up,1.4)[0]
        assert hit is not None,(face,"balcony under pier")
        base=uvz(hit)[2]
        underside=pt.ray_cast(xyz(u,v,13.06),up,1.)[0]
        assert underside is not None,(face,"pier foot")
        overlap=base-uvz(underside)[2]
        assert .006<overlap<.09,(face,"pier foot to supporting cornice",overlap)
        measured.append({"direction":face,"component_id":pier_id,"column_face_to_glazing_plane_m":front+recession,
                         "actual_plinth_bearing_overlap_m":overlap})
        sleeve=f"DETAIL.{face}_RECESSED_ROUND_GRILLES"
        wall=f"WALL.{face}.MAIN"
        wt,_=make_tree([objects[wall]])
        hole_height=6.48 if face=="E" else 6.47
        p=wt.ray_cast(xyz(*start(coord,hole_height)),-outward,4.)[0]
        solid=wt.ray_cast(xyz(*start(coord,hole_height+.40)),-outward,4.)[0]
        assert p is None and solid is not None,(face,"circular reveal")
        measured.append({"direction":face,"component_id":sleeve,"wall_perforation_checked":True})
        cornice_mesh=objects["ROOF.OUTER_SHALLOW_SLOPES"]
        p=max(uvz(cornice_mesh.matrix_world@v.co)[ab]-axis for v in cornice_mesh.data.vertices)
        # Returns approach a different clock coordinate; use the edge opposite the
        # selected wall face only when the roof projects beyond that running wall.
        assert 1.27 < p < 1.37,(face,p)
        measured.append({"direction":face,"component_id":cornice_mesh["component_id"],"outer_eave_projection_m":p})
    return measured

def clear_segment(a,b,h=.95,width=.13):
    d=b-a
    if d.length<.0001:
        return True
    across=Vector((-d.y,d.x,0)).normalized()
    for normal in (-width,width):
        hit=obstacles.ray_cast(a+up*h+across*normal,d.normalized(),d.length)[0]
        if hit is not None:
            return False
    return True

def floor_is_here(u,v,z):
    point=xyz(u,v,z)
    hit=support.ray_cast(point+up*.084,-up,.235)[0]
    return hit is not None and abs(hit.z-point.z)<.057

def room_access():
    # Seed each level from the shared north entrance/stair route. Explore actual
    # slab support and traverse paired rays through door openings after reopening.
    step=.66
    lower=(2.0,2.0)
    nx,ny=105,130
    found=[]
    doors={p["id"][5:]:p for p in data["paths"] if p["id"].startswith("door_")}
    for level in range(1,5):
        z=data["levels"][level-1]["floor_z_m"]-origin.z
        exterior_seed=(50.0,69.25)
        def position(i,j):
            return lower[0]+i*step,lower[1]+j*step
        home=tuple(round((a-b)/step) for a,b in zip(exterior_seed,lower))
        queue=deque([home])
        seen={home}
        tested=set()
        while queue:
            node=queue.popleft()
            a=xyz(*position(*node),z)
            i,j=node
            for ij in [(i-1,j),(i+1,j),(i,j-1),(i,j+1)]:
                if ij in seen or not (0<=ij[0]<nx and 0<=ij[1]<ny):
                    continue
                key=tuple(sorted((node,ij)))
                if key in tested:
                    continue
                tested.add(key)
                bpos=position(*ij)
                if floor_is_here(*bpos,z) and clear_segment(a,xyz(*bpos,z),.98,.15):
                    seen.add(ij)
                    queue.append(ij)
        n=0
        unlinked=[]
        for room in data["rooms"]:
            if room["level"]!=f"L{level}" or room["id"] not in doors:
                continue
            box=room["display_bounds_uv"]
            end_points = [Vector(doors[room["id"]]["points"][i]) for i in (0,-1)]
            out=next(q for q in end_points if not (box[0]<uvz(q)[0]<box[2] and box[1]<uvz(q)[1]<box[3]))
            uu,vv,_=uvz(out)
            ix,iy=(round((a-b)/step) for a,b in zip((uu,vv),lower))
            linked=any(
                (i,j) in seen and clear_segment(out,xyz(*position(i,j),z),1.03,.126)
                for i in range(ix-3,ix+4) for j in range(iy-3,iy+4)
            )
            if linked:
                n+=1
            else:
                unlinked.append(room["id"])
        found.append({"level":level,"connected_doorways":n,"unconnected":unlinked,
                      "reachable_grid_samples":len(seen),"grid_m":step})
    return found

profiles={}
for name,station,a,b in [("east",43.7,68,84),("north",37.2,86,100),("south",15.8,-10,2),("west",60,-4,3)]:
    values=[]
    for j in range(round((b-a)/.25)+1):
        t=a+.25*j
        u,v=(t,station) if name in ("east","west") else (station,t)
        p=xyz(u,v,1.5)
        base=terrain.ray_cast(p,-up,15)[0]
        hit,_,idx,_=support.ray_cast(p,-up,15)
        if base is not None:
            pos={"axis_m":t,"baseline_z":base.z}
            if hit is not None:
                pos.update({"support_z":hit.z,"support_id":support_ids[idx]})
            values.append(pos)
    profiles[name]=values
document={
    "part_id":campus["part_id"],
    "saved_model_sha256":hashlib.sha256((HERE/"model.blend").read_bytes()).hexdigest(),
    "seat_count_confirmed_from_cushion_faces":total,
    "seat_rows_and_mesh_centers":seat_positions,
    "site_contacts":retained_sites,
    "wall_apertures":verify_apertures(),
    "verified_east_north_photo_details":verify_photo_details(),
    "roof_height_checks":height_results,
    "room_access":room_access(),
    "four_terrain_profiles":profiles,
}
assert all(not row["unconnected"] for row in document["room_access"]),document["room_access"]
(HERE/"408几何专项复验.json").write_text(json.dumps(document,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:document[k] for k in ["seat_count_confirmed_from_cushion_faces","roof_height_checks","room_access"]},ensure_ascii=False))

