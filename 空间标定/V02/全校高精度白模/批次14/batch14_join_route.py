"""Reopen the two final buildings and read back their shared outdoor approach."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def append(path,name):
    with bpy.data.libraries.load(str(path),link=False) as (old,new):
        assert name in old.collections,(path,name)
        new.collections=[name]
    collection=new.collections[0]
    bpy.context.scene.collection.children.link(collection)
    return list(collection.all_objects)


def bvh(objects):
    verts,faces=[],[]
    for o in objects:
        if o.type!="MESH":
            continue
        base=len(verts)
        verts.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend([base+i for i in f.vertices] for f in o.data.polygons)
    return BVHTree.FromPolygons(verts,faces)


def main():
    a,b,t,path,report=map(Path,sys.argv[sys.argv.index("--")+1:])
    public_path=read(path)
    display=read(b/"model.json")
    stage=next(p for p in display["paths"] if p["id"]=="west_campus_path_to_L1")
    z1=[Vector(p) for p in public_path["points_xyz"]]
    z2=[Vector(p) for p in stage["points"]]
    assert public_path["input_sha256"]["348"]==sha(a/"model.blend")
    tie=(z1[-1]-z2[0]).length
    assert tie <=.01,tie
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objects_a=append(a/"model.blend","Campus_Model")
    objects_b=append(b/"model.blend","Campus_Model")
    bodies=objects_a+objects_b
    land=append(t,"Terrain_Display")
    bpy.context.view_layer.update()
    walk_a=[o for o in objects_a if o.get("walk_role") in {"support","both"}]
    walk_b=[o for o in objects_b if o.get("walk_role") in {"support","both"}]
    obstacles=[o for o in bodies if o.get("walk_role") in {"obstacle","both"}]
    ground_a=bvh(walk_a)
    ground_b=bvh(walk_b)
    ground_land=bvh(land)
    inverse=Matrix(display["building_local_frame"]).inverted()
    left,lower,right,upper=display["site_display_patch"]["bounds_local_m"]
    walls=bvh(obstacles)
    pts=z1+z2[1:]
    max_support=0
    checks=[]
    blocks=[]
    misses=[]
    surface_counts={"347":0,"348":0,"campus":0}
    for i,p in enumerate(pts):
        cast_from=p+Vector((0,0,.08))
        direction=Vector((0,0,-1))
        x,y,_=inverse@p
        if left<=x<=right and lower<=y<=upper:
            owner="347"
            support=ground_b.ray_cast(cast_from,direction,.24)[0]
        else:
            support=ground_a.ray_cast(cast_from,direction,.24)[0]
            owner="348"
            if support is None:
                owner="campus"
                support=ground_land.ray_cast(cast_from,direction,.24)[0]
        surface_counts[owner]+=1
        err=None if support is None else abs(p.z-support.z)
        if err is None or err>.030:
            misses.append({"i":i,"point":list(p),"error_m":err})
        elif err>max_support:
            max_support=err
        if i==len(pts)-1:continue
        d=pts[i+1]-p
        if d.length<1.e-5:continue
        side=Vector((-d.y,d.x,0)).normalized()
        for x in (-.18,0,.18):
            for height in (.64,1.48):
                hit=walls.ray_cast(p+side*x+Vector((0,0,height)),d.normalized(),d.length)[0]
                checks.append(True)
                if hit is not None:blocks.append({"i":i,"point":list(hit),"shoulder":x,"height":height})
    result={"passed":not misses and not blocks,"scope":"walkway at simulated elevations with both final buildings saved",
            "route_is_current_public_display":True,"cross_building_door_tile_adopted":False,
            "source_building_sha256":{"348":sha(a/"model.blend"),"347":sha(b/"model.blend"),"terrain":sha(t)},
            "ground_patch_rule":"用347显示补片范围裁切校园底面，以该楼保存件支承网格验证补片范围内的路线。",
            "support_surface_counts":surface_counts,
            "site_anchor_difference_m":tie,"length_m":sum((v-u).length for u,v in zip(pts,pts[1:])),
            "support_points":len(pts),"maximum_support_difference_m":max_support,"clearance_rays":len(checks),
            "lateral_offsets_m":[-.18,0,.18],"support_failures":misses,"clearance_failures":blocks}
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False))
    assert result["passed"], report


if __name__=="__main__":
    main()

