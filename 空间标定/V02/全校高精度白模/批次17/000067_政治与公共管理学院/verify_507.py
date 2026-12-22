"""Independently check saved 507 wall apertures, roof seating, gallery piers and room fittings."""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry import EAVE_Z, P0, P1, PLAN, RIDGE_Z, U, V, VP, V0, V1, Z, lerp, local, world


def bounds(obj):
    points=[local(*(obj.matrix_world @ vertex.co)) for vertex in obj.data.vertices]
    return tuple((min(point[i] for point in points),max(point[i] for point in points)) for i in range(3))


def index(objects):
    vertices,faces,owners=[],[],[]
    for obj in objects:
        start=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(start+i for i in face.vertices) for face in obj.data.polygons)
        owners.extend([obj.name]*len(obj.data.polygons))
    return BVHTree.FromPolygons(vertices,faces),owners


def require(condition,message):
    if not condition:
        raise ValueError(message)


def wall_apertures(model,objects):
    walls={}
    openings=[]
    for opening in model["openings"]:
        id=opening["wall_id"]
        if id not in walls:
            walls[id]=index([objects[id]])[0]
        wall=walls[id]
        tangent,norm=(U,V) if opening["face_axis"]=="u" else (V,U)
        norm=norm*opening["out_sign"]
        point=Vector(opening["section_xyz"])
        a=point+norm*.810
        direction=-norm
        open_hit=wall.ray_cast(a,direction,1.45)[0]
        above=Vector((point.x,point.y,opening["top_z_m"]+.105))
        solid_hit=wall.ray_cast(above+norm*.81,direction,1.45)[0]
        require(open_hit is None,f"Saved solid fills opening {opening['id']}")
        require(solid_hit is not None,f"Saved wall has no lintel on {opening['id']}")
        openings.append({"id":opening["id"],"wall_id":id,"span_m":opening["span_m"],
                         "segmental_arc_rise_m":opening["curve_rise_m"],"open_center":True,
                         "adjacent_lintel_xyz":[round(float(c),6) for c in solid_hit]})
    return openings


def piers_rails_roof(objects):
    report=[]
    for number,u in enumerate(PLAN["facade"]["south"]["bays_boundaries_u_m"][5:7],1):
        id=f"507-S-FULL-HEIGHT-BRICK-PIER-{number}"
        tree,_=index([objects[id]])
        visibility,owner=index([objects[id]]+[objects[f"507-S-ARCADE-ENTABLATURE-L{k}"] for k in (1,2,3)])
        depth=[]
        for z in (18.0,20.94,21.38,21.59,23.96,24.74,25.04,27.02,28.08):
            ray=Vector(world(u,V0-1.016,z))
            hit=tree.ray_cast(ray,V,2.0)[0]
            require(hit is not None,f"Brick pier discontinuity at {id} z={z}")
            p,n,i,d=visibility.ray_cast(ray,V,2.0)
            require(owner[i]==id,f"Gallery beam covers the face of {id} at z={z}")
            depth.append({"z_m":z,"outer_v_m":round(local(*hit)[1],6)})
        report.append({"component":id,"front_samples":depth})
    rail_marks=[]
    for level,z in zip(("L1","L2","L3"),Z):
        first=objects[f"507-S-RECESSED-BRICK-PARAPET-{level}-02"]
        a,c=PLAN["facade"]["south"]["bays_boundaries_u_m"][1:3]
        mid=(a+c)/2
        targets=(lerp(a,c,.27),mid,lerp(a,c,.73))
        tree,_=index([first])
        values=[]
        for t in targets:
            hit=tree.ray_cast(world(t,V0-.8,z+.469),V,1.6)[0]
            require(hit is not None,"A physical brick rail panel is missing")
            values.append(local(*hit)[1])
        gap=min(values[0],values[2])-values[1]
        require(gap>.087,f"Recessed brick panel insufficient in {level}")
        rail_marks.append({"level":level,"first_example":first.name,"two_panel_recess_m":round(gap,6)})
    embedded=[]
    boundaries=PLAN["facade"]["south"]["bays_boundaries_u_m"]
    for key,obj in objects.items():
        if not key.startswith("507-S-RECESSED-BRICK-PARAPET-"):
            continue
        level,span=key.split("-")[-2:]
        j=int(span)-1
        x=lerp(boundaries[j],boundaries[j+1],.28)
        z=Z[int(level[1:])-1]
        base_hit=index([obj])[0].ray_cast(world(x,V0-.78,z+.017),V,1.26)[0]
        require(base_hit is not None and abs(z-bounds(obj)[2][0])<.012,
                f"Parapet must meet its gallery slab: {key}")
        embedded.append(key)
    roof=[]
    for name in ("SOUTH","NORTH","EAST","WEST"):
        key="507-ROOF-DECK-"+name
        uvz=bounds(objects[key])
        require(uvz[2][0]<EAVE_Z-.12 and uvz[2][1]>RIDGE_Z,f"Roof plane {name} needs the eave and main ridge")
        require(len(objects["507-ROOF-LAPPED-TILES-"+name].data.vertices)>144,"Editable tiles missing")
        roof.append({"name":name,"deck_uvz_bounds_m":uvz,
                     "pan_tile_vertices":len(objects["507-ROOF-LAPPED-TILES-"+name].data.vertices)})
    north=bounds(objects["507-N-PROJECTING-PORTAL-WALL-L1"])
    require(north[1][1]>V1+1.46 and abs(north[1][1]-VP)<.006,"North wall extension must be represented as actual mesh")
    return report,rail_marks,roof,north,embedded


def chair_and_stair(model,objects):
    supports,_=index([obj for obj in objects.values() if obj.get("walk_role") in {"support","both"}])
    chairs=[]
    for number in range(1,25):
        key=f"507-L1-105-SEAT-{number:02}"
        obj=objects[key]
        (u0,u1),(v0,v1),(z0,z1)=bounds(obj)
        feet=[obj.matrix_world @ v.co for v in obj.data.vertices if v.co.z<=z0+.004]
        contact=min(abs(supports.ray_cast(p+Vector((0,0,.075)),(0,0,-1),.22)[0].z-p.z) for p in feet)
        require(obj.get("room_id")=="L1-105" and contact<.004,f"Seat floor contact or room ID error {key}")
        chairs.append({"id":key,"uv_center_m":[round((u0+u1)/2,3),round((v0+v1)/2,3)],
                       "height_m":round(z1-z0,4),"minimum_foot_contact_gap_m":contact})
    for key in ("507-L1-105-DISPLAY-AND-CONFERENCE-CAMERA","507-L1-105-CONFERENCE-MIC-1"):
        require(objects[key].get("room_id")=="L1-105",f"Equipment not assigned to Room 105 {key}")
    pass_3=next(route for route in model["paths"] if route["id"]=="SOUTH-CAMPUS-TO-L3")
    collection={}
    for label,(z0,z1) in zip(("L1-L2","L2-L3"),zip(Z[:-1],Z[1:])):
        act=[point for point in pass_3["points"] if z0+.005<point[2]<z1-.005]
        distinct=sorted({round(point[2],5) for point in act})
        require(len(distinct)==19,f"Flight {label} must have 19 independently supported rise stations between landings")
        gaps=[]
        for xyz in act:
            a=Vector(xyz)
            hit=supports.ray_cast(a+Vector((0,0,.08)),(0,0,-1),.25)[0]
            require(hit is not None,"Stair station unsupported from saved grid")
            gaps.append(abs(hit.z-a.z))
        collection[label]={"intermediate_rise_marks":distinct,"supported_samples":len(act),"max_gap_m":max(gaps)}
    return chairs,collection


def main():
    model=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    source=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    bpy.context.view_layer.update()
    objects={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects}
    opens=wall_apertures(model,objects)
    piers,rails,roof,north,seated=piers_rails_roof(objects)
    chairs,rises=chair_and_stair(model,objects)
    out={"passed":True,"review_source":"Blender saved mesh reopen","model_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
         "checked_openings_total":len(opens),"checked_segmental_arches":sum(row["segmental_arc_rise_m"]>0 for row in opens),
         "openings":opens,"south_full_height_piers":piers,"south_recessed_panel_checks":rails,
         "parapets_seated_at_gallery_floor":seated, "roof_plane_mesh_checks":roof,"north_projection_actual_uvz_bounds_m":north,
         "north_projection_beyond_main_north_outer_face_m":north[1][1]-V1,
         "room_105_chairs":chairs,"stair_supported_rise_check":rises}
    (ROOT/"detail_check.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Verified {len(opens)} saved openings, two continuous piers, three actual recessed rails, four roof planes, 24 seats and both stair runs")


if __name__=="__main__":
    main()
