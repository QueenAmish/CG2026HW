"""Independently verify the saved 628 A fit-out, real portals, roof and local grades."""
import argparse
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def tree_of(objects):
    vertices,faces,components=[],[],[]
    for obj in objects:
        offset=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in poly.vertices) for poly in obj.data.polygons)
        components.extend([obj["component_id"]]*len(obj.data.polygons))
    return BVHTree.FromPolygons(vertices,faces),components


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root):
    saved=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False)
    model=read(root/"model.json")
    shape=read(root/"预审骨架.json")
    origin=shape["transform"]["v01_origin_of_local_grid"]
    ex=shape["transform"]["east_along_long_axis"]
    ny=shape["transform"]["north_inward_axis"]
    local_z={row["id"]:row["floor_z_m"] for row in model["levels"]}
    parts={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    if len(parts)!=len(set(parts)):
        raise ValueError("重复构件 ID")
    structural,struct_names=tree_of(o for o in parts.values() if o.get("walk_role") in ("obstacle","both"))
    support,support_names=tree_of(o for o in parts.values() if o.get("walk_role") in ("support","both"))
    def world(x,y,z):
        return Vector((origin[0]+x*ex[0]+y*ny[0],origin[1]+x*ex[1]+y*ny[1],z))
    def sample(tree,ids,a,b):
        a,b=world(*a),world(*b)
        diff=b-a
        loc,_,index,_=tree.ray_cast(a,diff.normalized(),diff.length)
        return (loc,ids[index]) if loc is not None else (None,None)

    hosts={}
    errors=[]
    stations=0
    for room in model["rooms"]:
        locations=room.get("door_locations",[])
        if room.get("door_approach") and not locations:
            locations=[room["door_approach"]]
        entries=[]
        for u,v,z in locations:
            tested=[]
            for du in (-.28,0,.28):
                rotate=room.get("door_axis")=="Y"
                center=(u,v+du) if rotate else (u+du,v)
                for dz in (.60,1.44):
                    if rotate:
                        a,b=(u-.43,v+du,z+dz),(u+.43,v+du,z+dz)
                    else:
                        a,b=(u+du,v-.43,z+dz),(u+du,v+.43,z+dz)
                    loc,comp=sample(structural,struct_names,a,b)
                    if loc is not None:
                        tested.append(comp)
                loc,comp=sample(support,support_names,(*center,z+.086),(*center,z-.136))
                if loc is None or abs(loc.z-z)>.03:
                    tested.append("no_floor_under_threshold")
            entries.append({"local_meter":[u,v,z],"blocked_by":sorted(set(tested))})
            stations+=1
        if entries:
            hosts[room["id"]]=entries
    for room,entries in hosts.items():
        for entry in entries:
            if entry["blocked_by"]:
                errors.append([room,entry])

    chair_counts={}
    z=local_z["L2"]
    for key,target,area in (
        ("L2-N01-108-auditorium-chairs",108,.525*.502),
        ("L2-N01-32-loose-chairs-and-tables",32,.585*.553),
    ):
        mesh=parts[key].data
        hits=[p for p in mesh.polygons if p.normal.z>.98 and abs(p.area-area)<.0006
              and abs(p.center.z-(z+.514))<.003]
        if len(hits)!=target:
            errors.append([key,f"expected {target} chairs, read {len(hits)}"])
        chair_counts[key]={"seats_from_mesh":len(hits),"procurement_reference":target,
                           "layout_status":"inferred"}
    fixed=parts["L2-N01-108-auditorium-chairs"]
    tall_backs=[p.center for p in fixed.data.polygons if p.normal.z>.98 and
                abs(p.area-.525*.071)<.0006 and abs(p.center.z-(z+.92))<.003]
    seat_bays={}
    centers=[p.center for p in fixed.data.polygons if p.normal.z>.98 and abs(p.area-.525*.502)<.0006
              and abs(p.center.z-(z+.514))<.003]
    faces_stage=(len(tall_backs)==108 and all(any(.18<b.x-p.x<.222 and abs(b.y-p.y)<.002
                                              for b in tall_backs) for p in centers))
    if not faces_stage:
        errors.append(["L2 report hall chair orientations",len(tall_backs)])
    for p in centers:
        seat_bays.setdefault(round(p.x,2),[]).append(p.y)
    minimum_aisle=min((sorted(v)[6]-sorted(v)[5]-.525) for v in seat_bays.values())
    if minimum_aisle<1.05:
        errors.append(["L2 report hall center aisle",minimum_aisle])

    measured={}
    for pos in (("L9_south_true_glazing",29.28,.12,local_z["L9"]+1.53,"opening"),
                ("L9_south_solid_spandrel",29.28,.12,local_z["L9"]+.51,"solid"),
                ("L11_north_true_glazing",28.76,26.7,local_z["L11"]+1.53,"opening"),
                ("L11_north_solid_belt",28.76,26.7,local_z["L11"]+.55,"solid")):
        name,u,v,h,state=pos
        sign=-1 if "south" in name else 1
        hit,component=sample(structural,struct_names,(u,v+.49*sign,h),(u,v-.43*sign,h))
        measured[name]={"hit_component":component,"expected":state}
        if (hit is None)!=(state=="opening"):
            errors.append([name,component])

    data=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()).decode("utf-8"))
    ground=BVHTree.FromPolygons([Vector(v) for v in data["vertices"]],data["faces"],all_triangles=True)
    display=parts["site-grade-apron-derived-from-frozen-tin"]
    area_cut=0.
    area_fill=0.
    validity=0
    max_cut=0.
    max_fill=0.
    total_area=0.
    for face in display.data.polygons:
        s=[display.matrix_world@display.data.vertices[i].co for i in face.vertices]
        c=sum(s,Vector())/len(s)
        loc,_,_,_=ground.ray_cast(c+Vector((0,0,3.)),Vector((0,0,-1)),7.)
        area=.5*abs((s[1]-s[0]).cross(s[2]-s[0]).z)
        total_area+=area
        if loc is not None:
            dz=c.z-loc.z
            validity+=1
            if dz<0:
                max_cut=max(max_cut,-dz)
                area_cut+=(-dz)*area
            else:
                max_fill=max(max_fill,dz)
                area_fill+=dz*area
    finished_level=shape["level_one_finished_floor_world_z_m"]
    representative={}
    for key,x0,y0,x1,y1,n in (("west_ramp", -10.82,13.06,1.0,13.06,25),
                              ("south_apron",29.2,-3.71,29.2,-.45,17),
                              ("north_lane",30.9,26.37,30.9,27.87,12),
                              ("east_steps",68.26,13.06,65.40,13.06,13)):
        rows=[]
        for i in range(n):
            t=i/(n-1)
            x,y=x0+(x1-x0)*t,y0+(y1-y0)*t
            loc,part=sample(support,support_names,(x,y,finished_level+.4),(x,y,finished_level-.7))
            absxy=world(x,y,0.)
            orig,_,_,_=ground.ray_cast(absxy+Vector((0,0,25.)),Vector((0,0,-1)),18.)
            rows.append({"local_xy":[round(x,3),round(y,3)],
                         "geometric_surface_m":round(loc.z,5) if loc else None,"component":part,
                         "frozen_surface_m":round(orig.z,5) if orig else None})
        representative[key]=rows
    shape_stats={"mesh_face_count":len(display.data.polygons),"comparable_at_face_centroid":validity,
                 "patch_area_m2":round(total_area,5),"fill_m3_centroid_sample":round(area_fill,5),
                 "cut_m3_centroid_sample":round(area_cut,5),"max_fill_m":round(max_fill,5),
                 "max_cut_m":round(max_cut,5),
                 "note":"解释性量测仅比较场地三角带的共同覆盖，西入口专用坡道、东踏步及街边无冻源区域单独呈剖面。"}
    return {"passed":not errors,"blend_sha256":sha(saved),"room_portal_stations":stations,"portals":hosts,
            "chair_counts":chair_counts,"fixed_chairs_face_stage":faces_stage,"minimum_central_aisle_clear_m":round(minimum_aisle,4),
            "real_window_support":measured,"representative_site_sections":representative,
            "site_grade_difference":shape_stats,"error_count":len(errors),"errors":errors}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,default=Path(__file__).resolve().parent)
    a=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    root=a.work.resolve()
    data=verify(root)
    (root/"实体专项回读.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    summary={k:data[k] for k in ("passed","room_portal_stations","chair_counts","minimum_central_aisle_clear_m",
                                "site_grade_difference","error_count","errors")}
    print(json.dumps(summary,ensure_ascii=False))


