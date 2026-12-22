"""Reopen and compare the sealed R01 and the R02 gym fitout against saved geometry."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def require(condition,message):
    if not condition:
        raise ValueError(message)


def update_attr(h,items,name,array_type,count):
    data=array(array_type,[0])*count
    items.foreach_get(name,data)
    h.update(data.tobytes())


def identity(obj):
    data=obj.data
    h=hashlib.sha256()
    h.update(json.dumps([obj.name,len(data.vertices),len(data.edges),len(data.polygons),len(data.loops),
                         [tuple(row) for row in obj.matrix_world],
                         [m.name for m in data.materials],
                         sorted(c.name for c in obj.users_collection),
                         {k:obj[k] for k in obj.keys() if k!="_RNA_UI"}],
                        ensure_ascii=False,sort_keys=True).encode("utf-8"))
    for group,attribute,n,code in [(data.vertices,"co",3,"f"),(data.edges,"vertices",2,"i"),
                                   (data.polygons,"loop_total",1,"i"),(data.polygons,"loop_start",1,"i"),
                                   (data.polygons,"material_index",1,"i"),(data.polygons,"use_smooth",1,"b"),
                                   (data.loops,"vertex_index",1,"i")]:
        update_attr(h,group,attribute,code,n*len(group))
    return h.hexdigest()


def open_model(root):
    model=read(root/"model.json")
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    bpy.context.window.scene=bpy.data.scenes[model["scene"]]
    bpy.context.view_layer.update()
    objects=bpy.data.collections[model["collection"]].all_objects
    return model,{o["component_id"]:o for o in objects if o.type=="MESH"}


def material_colors():
    return {a.name:list(a.diffuse_color) for a in bpy.data.materials if a.name.startswith("GYM369_")}


def point(coord,p):
    x,y,z=p
    u=coord["u_east"];v=coord["v_north"];cx,cy=coord["center_xy"]
    return Vector((cx+x*u[0]+y*v[0],cy+x*u[1]+y*v[1],z))


def local(coord,p):
    cx,cy=coord["center_xy"]
    u=coord["u_east"];v=coord["v_north"]
    return ((p.x-cx)*u[0]+(p.y-cy)*u[1],(p.x-cx)*v[0]+(p.y-cy)*v[1],p.z)


def tree(objects):
    vertices=[]
    faces=[]
    for o in objects:
        start=len(vertices)
        vertices.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend(tuple(start+i for i in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def main(root,baseline):
    old_hash=sha(baseline/"model.blend")
    require(old_hash=="195c770e1fe7f1616bffafbd9c1a9fe31627cdf02f2f235416a691b99d4ecf19","封存文件指纹错误")
    old,prev_objects=open_model(baseline)
    prev={key:identity(obj) for key,obj in prev_objects.items()}
    colors=material_colors()
    model,objects=open_model(root)
    require(colors==material_colors(),"全栋现有材质颜色有变")
    now={key:identity(obj) for key,obj in objects.items()}
    changed=sorted(k for k in prev.keys()&now.keys() if prev[k]!=now[k])
    added=sorted(now.keys()-prev.keys())
    removed=sorted(prev.keys()-now.keys())
    require(changed==["369-B1-GYM-fitout"] and not removed and len(added)==13,
            f"几何修改超出健身房范围 changed={changed} added={added} removed={removed}")
    for field in ["levels","paths","site_contacts","control_points","coordinate_detail","production_notes"]:
        require(old[field]==model[field],f"项目清单已核内容发生改变 {field}")
    old_rooms={room["id"]:room for room in old["rooms"] if room["id"]!="B1-GYM"}
    new_rooms={room["id"]:room for room in model["rooms"] if room["id"]!="B1-GYM"}
    require(old_rooms==new_rooms,"其他室内房间的设备或用途发生变化")
    required={key:objects[key] for key in changed+added}
    distribution=Counter(o.get("fitness_type") for o in required.values())
    require(distribution=={"treadmill":6,"articulated_strength":3,"guarded_strength":5},"健身房器材类型或数量异常")
    require(all(o.get("room_id")=="B1-GYM" for o in required.values()),"新设备房间归属异常")
    coord=model["coordinate_detail"]
    floor=tree([objects["369-B1-base-slab"]])
    equipment=tree(list(required.values()))
    contacts=[]
    ranges=[]
    bottom=next(row["floor_z_m"] for row in model["levels"] if row["id"]=="B1")
    for key,obj in required.items():
        vertices=[obj.matrix_world@v.co for v in obj.data.vertices]
        minz=min(p.z for p in vertices)
        require(abs(bottom-minz)<.003, f"设备底面离开楼板 {key}")
        local_positions=[local(coord,p) for p in vertices]
        x0,y0,_=map(min,zip(*local_positions))
        x1,y1,z1=map(max,zip(*local_positions))
        require(18.15<x0<x1<34.87 and -12.8<y0<y1<13.8,f"设备进入墙体或房间外 {key}")
        require(z1<7.03,f"健身设备同吊顶净空不足 {key}")
        feet=sorted([p for p in vertices if p.z<=minz+.00015],key=lambda p:(p.x,p.y))
        require(len(feet)>=6,f"实际支承采样不足 {key}")
        picks=[feet[math.floor(j*(len(feet)-1)/5)] for j in range(6)]
        ranges.append({"component_id":key,"equipment_type":obj["fitness_type"],
                "local_box_m":[[round(x0,5),round(y0,5),round(minz,5)],[round(x1,5),round(y1,5),round(z1,5)]]})
        for p in picks:
            q=floor.ray_cast(p+Vector((0,0,.08)),(0,0,-1),.25)[0]
            require(q is not None and abs(p.z-q.z)<.005,f"器械落脚点未命中楼板 {key}")
            contacts.append({"component_id":key,"world_xyz":[round(f,6) for f in p],"floor_z_m":round(q.z,6),
                             "absolute_height_error_m":round(abs(p.z-q.z),9)})
    # These are actual walk corridors in this room, independently checked against all new equipment.
    aisle_checks=0
    for x,y0,y1 in [(22.64,-11.7,11.9),(29.45,-11.7,11.9)]:
        for offset in [-.42,0,.42]:
            for height in [.18,.71,1.50]:
                a=point(coord,(x+offset,y0,bottom+height))
                b=point(coord,(x+offset,y1,bottom+height))
                direct=(b-a).normalized()
                hit=equipment.ray_cast(a,direct,(b-a).length)[0]
                require(hit is None,"健身房纵向通道中存在新器材")
                aisle_checks+=1
    summary={"passed":True,"baseline_model_sha256":old_hash,"revised_model_sha256":sha(root/"model.blend"),
             "unchanged_saved_meshes":len(prev)-len(changed),"changed_component_ids":changed,
             "added_component_ids":added,"removed_component_ids":removed,
             "equipment_after":dict(distribution),"range_checks":ranges,
             "floor_point_count":len(contacts),
             "maximum_floor_discrepancy_m":max(row["absolute_height_error_m"] for row in contacts),
             "floor_contacts":contacts,"fitness_aisle_clearance_rays":aisle_checks,
             "checked_unchanged":"Vertex and edge order, polygon/loop indices, material slots, names, tags, and world transforms; unchanged terrain, bowl, upper levels and HVAC."}
    (root/"健身房范围回读.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k not in {"floor_contacts","range_checks"}},ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("building",type=Path)
    p.add_argument("prior",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    main(a.building.resolve(),a.prior.resolve())

