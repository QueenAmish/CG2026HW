"""Independently reopen the finished 369 mesh and inspect its key physical features."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def w(coord,p):
    c=coord["center_xy"]
    u=coord["u_east"]
    v=coord["v_north"]
    return Vector((c[0]+u[0]*p[0]+v[0]*p[1],c[1]+u[1]*p[0]+v[1]*p[1],p[2]))

def l(coord,p):
    c=coord["center_xy"]
    u=coord["u_east"]
    v=coord["v_north"]
    dx,dy=p[0]-c[0],p[1]-c[1]
    return (u[0]*dx+u[1]*dy,v[0]*dx+v[1]*dy,p[2])

def tree(meshes):
    vertices=[]
    faces=[]
    for o in meshes:
        a=len(vertices)
        vertices.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend(tuple(a+k for k in face.vertices) for face in o.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)

def at_z(bvh,x,y,z=80):
    ret=bvh.ray_cast((x,y,z),(0,0,-1),120)[0]
    return None if ret is None else ret.z

def require(ok, label):
    if not ok:
        raise ValueError(label)

def verify(folder,neighbor):
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    manifest=read(folder/"model.json")
    coord=manifest["coordinate_detail"]
    body=bpy.data.collections[manifest["collection"]]
    mesh={obj["component_id"]:obj for obj in body.all_objects if obj.type=="MESH"}
    cells={o.get("seat_zone") for o in mesh.values() if o.get("seat_type")=="fixed"}
    require(cells==set(range(1,20)),"19 个固定座区缺失")
    vertex_count_per_seat=80
    fixed=0
    for obj in mesh.values():
        if obj.get("seat_type")!="fixed":
            continue
        seats=obj["seat_count"]
        require(len(obj.data.vertices)==seats*vertex_count_per_seat,f"座椅实体数量与独立构件不符 {obj.name}")
        fixed+=seats
    require(fixed==manifest["production_notes"]["seating"]["fixed_model_count"],"固定实席件数与清单不符")
    folded=mesh["369-folded-seating"]
    folded_vertices_low_poly=5*(8+10*10)+2*14
    folded_vertices_regular=5*(8+10*12)+2*14
    require(len(folded.data.vertices)==10*folded_vertices_low_poly+16*folded_vertices_regular,
            "伸缩看台模块实体数量不符")
    require(folded["seat_count"]==1300,"伸缩席位字段不符")
    coord_access=[
        ("south_public_arch","369-S-envelope-wall",(35.8,-44.8,20.0),(35.8,-42.8,20.0)),
        ("south_public_door","369-S-envelope-wall",(0,-44.8,16.20),(0,-42.8,16.20)),
        ("east_grade_entry","369-E-plinth-wall",(46,0,10.10),(43.8,0,10.10)),
        ("west_grade_entry","369-W-plinth-wall",(-46,0,10.10),(-43.8,0,10.10)),
        ("north_grade_entry","369-N-plinth-wall",(0,48.8,10.10),(0,46.2,10.10)),
        ("west_deep_arch","369-W-envelope-wall",(-41.3,24.9,21.6),(-39.2,24.9,21.6)),
        ("east_deep_arch","369-E-envelope-wall",(41.3,-25.2,21.6),(39.2,-25.2,21.6)),
        ("north_deep_arch","369-N-envelope-wall",(25.7,45.00,21.6),(25.7,42.85,21.6)),
    ]
    apertures=[]
    for ref,comp,a,b in coord_access:
        aw,bw=w(coord,a),w(coord,b)
        length=(bw-aw).length
        direct=(bw-aw).normalized()
        ch=tree([mesh[comp]])
        cut=ch.ray_cast(aw,direct,length)[0]
        require(cut is None,f"实际门窗实洞被墙堵住 {ref}")
        if "arch" in ref:
            trim=[o for o in mesh.values() if o["component_id"]==f"369-{comp.split('-')[1]}-arch-glazing"]
            gl=tree(trim).ray_cast(aw,direct,length)[0]
            require(gl is not None,f"实际拱窗玻璃或窗框缺失 {ref}")
            side=comp.split("-")[1]
            local_gl=l(coord,gl)
            recess=(abs(local_gl[1]) if side in ("S","N") else abs(local_gl[0]))
            recess=(43.75 if side in ("S","N") else 40.0)-recess
            require(.10<recess<.60, f"拱窗深度异常 {ref}: {recess}")
        else:
            recess=None
        apertures.append({"id":ref,"wall_id":comp,"open_span_m":round(length,5),
                          "opening_verified":True,"glazing_recess_m":None if recess is None else round(recess,5)})
    def top_branches():
        lower=tree([mesh["369-lower-hip-roof"]])
        upper=tree([mesh["369-upper-hip-roof"]])
        truss=mesh["369-roof-space-frame"]
        maximum=0.
        clear=math.inf
        samples=0
        for i,vtx in enumerate(truss.data.vertices):
            if i%33:
                continue
            point=truss.matrix_world@vtx.co
            local=l(coord,point)
            lower_room=(abs(local[0])>31.62 or abs(local[1])>34.32)
            roof_z=at_z(lower if lower_room else upper,point.x,point.y)
            if roof_z is None:
                continue
            gap=roof_z-point.z
            maximum=max(maximum,point.z-roof_z)
            clear=min(clear,gap)
            samples+=1
        require(samples>750 and maximum<.011 and clear>.24,f"钢网架与斜屋面穿插或净距过小 {clear}")
        return {"samples":samples,"largest_penetration_m":round(maximum,7),"minimum_metal_surface_clearance_m":round(clear,7)}
    room_quality={r["id"]:len(r["fixture_ids"]) for r in manifest["rooms"] if r["use"]!="circulation"}
    support=tree([o for o in mesh.values() if o.get("walk_role") in ("both","support")])
    # Two principal site sections go through actual treads, plaza, threshold, and the east run.
    sections=[]
    for name,pathid in [("south-public","south_public_to_gallery"),("east-grade","east_vip_accessible_to_main"),
                        ("west-sport","west_athletes_to_main"),("north-service","north_service_to_storage_passage")]:
        path=next(a for a in manifest["paths"] if a["id"]==pathid)
        samples=[]
        for xyz in path["points"]:
            u,v,z=l(coord,xyz)
            hit=at_z(support,xyz[0],xyz[1],z+.08)
            require(hit is not None and abs(hit-z)<=.0301, f"接合实面偏差 {name}:{(u,v,z)}")
            samples.append([round(u,4),round(v,4),round(z,4),round(hit,5)])
        sections.append({"id":name,"samples_uv_requested_actual":samples})
    extents={}
    for key in ["369-lower-hip-roof","369-upper-hip-roof","369-L2-ring-concourse","369-outdoor-ring-walk"]:
        if key not in mesh:continue
        points=[l(coord,list(mesh[key].matrix_world@v.co)) for v in mesh[key].data.vertices]
        extents[key]={"size_uv_m":[round(max(p[i] for p in points)-min(p[i] for p in points),4) for i in (0,1)],
                      "min_z_m":round(min(p[2] for p in points),4),"max_z_m":round(max(p[2] for p in points),4)}
    roof_report=top_branches()
    report={"passed":True,"build_id":manifest["part_id"],"blender_version":bpy.app.version_string,
        "saved_sha256":digest(folder/"model.blend"),"fixed_zones":len(cells),"actual_fixed_geometric_seats":fixed,
        "folded_seat_module_count":26,"folded_seat_positions":folded["seat_count"],"event_loose_seats":0,
        "documented_design_seats":6500,"construction_apertures":apertures,"roof_clearance":roof_report,
        "actual_mesh_sizes":extents,"room_component_count":room_quality,"site_sections":sections,
        "grading":manifest["production_notes"]["site"]}
    if neighbor:
        gym_site=tree([mesh["369-site-grade"]])
        with bpy.data.libraries.load(str(neighbor/"model.blend"),link=False) as (source,target):
            target.collections=["Campus_Model"]
        adjacent=target.collections[0]
        bpy.context.scene.collection.children.link(adjacent)
        bpy.context.view_layer.update()
        nearby=[o for o in adjacent.all_objects if o.type=="MESH" and o.get("component_id")=="site-local-adjustment"]
        require(len(nearby)>=1,"相邻 359 栋缺场地保存网格")
        food=tree(nearby)
        agreement=[]
        for x in (378,390,402,414,426,438,450,462):
            for y in (375,377.5,380,382.5,385,387.5,390,392.5,395):
                a,b=at_z(gym_site,x,y),at_z(food,x,y)
                if a is None and b is None:
                    continue
                agreement.append({"xy":[x,y],"gym_z":None if a is None else round(a,4),
                    "songtao_z":None if b is None else round(b,4),
                    "delta":None if a is None or b is None else round(a-b,4)})
        overlap=[r for r in agreement if r["delta"] is not None]
        require(not overlap,"广场裁线外出现重复地面")
        seam=read(folder/"359场地边线.json")
        y0=seam["north_edge_world_y"]
        x0=seam["east_edge_world_x"]
        seam_hits=[]
        for x in range(370,473,3):
            a,b=at_z(gym_site,x,y0+.007),at_z(food,x,y0-.007)
            if a is not None and b is not None:
                seam_hits.append(("north",x,a,b))
        for y in [378.0,380.0,382.0,384.0,386.0,388.0,390.0]:
            a,b=at_z(gym_site,x0+.007,y),at_z(food,x0-.007,y)
            if a is not None and b is not None:
                seam_hits.append(("east",y,a,b))
        seam_max=max(abs(a-b) for _,_,a,b in seam_hits)
        require(len(seam_hits)>=29 and seam_max<=.03,f"邻接地面未合缝或误差超限 {seam_max}")
        north_walk=[]
        for y in [374.8,377,380,382.5,385,387.5,390,391.493,391.507,391.68,391.87,392.0]:
            x=422.0
            z=at_z(gym_site if y>=y0 else food,x,y)
            require(z is not None,f"南广场从松涛园至体育馆存在路面缺失 {y}")
            north_walk.append([x,y,round(z,5)])
        report["neighbor_359"]={"sha256":digest(neighbor/"model.blend"),"sample_covered":len(agreement),
            "pair_overlap_samples":len(overlap),"seam_comparisons":len(seam_hits),
            "max_seam_delta_m":round(seam_max,7),
            "seam_double_side_offset_m":.007,
            "seam_samples":[[direction,abscissa,round(a,6),round(b,6)] for direction,abscissa,a,b in seam_hits],
            "southern_approach_world_samples":north_walk,"observations":agreement}
    output=folder/"专项网格回读.json"
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k in {"passed","saved_sha256","roof_clearance","actual_mesh_sizes"}},ensure_ascii=False))
    if neighbor:
        print({k:v for k,v in report["neighbor_359"].items() if k not in ("observations","seam_samples","southern_approach_world_samples")})

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("building",type=Path)
    p.add_argument("--neighbor",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    verify(a.building.resolve(),a.neighbor.resolve() if a.neighbor else None)

