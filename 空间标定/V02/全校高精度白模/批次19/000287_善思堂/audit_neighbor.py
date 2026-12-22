"""将 386 与 387 保存集合放在 V01 同场，复核过缝网格和外墙净空。"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from build_model import basis_from, cm, new_group, shading


def sha(p):
    with p.open("rb") as s:
        return hashlib.file_digest(s,"sha256").hexdigest()


def group(path,name):
    with bpy.data.libraries.load(str(path),link=False) as (source,target):
        target.collections=["Campus_Model"]
    out=target.collections[0]
    bpy.context.scene.collection.children.link(out)
    out.name=name
    return {o["component_id"]:o for o in out.all_objects if o.type=="MESH"}


def blend_tree(mesh):
    p=[];f=[]
    refs=[]
    for ob in mesh:
        loc=len(p)
        p.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        f.extend(tuple(loc+i for i in q.vertices) for q in ob.data.polygons)
        refs.extend([ob["component_id"]]*len(ob.data.polygons))
    return BVHTree.FromPolygons(p,f), refs


def downward(tree,station):
    v,_,_,distance=tree.ray_cast(station,Vector((0,0,-1)),22.)
    return v


def bounds_overlaps(ob,reverse,lo,hi):
    u=[reverse@(ob.matrix_world@Vector(p)) for p in ob.bound_box]
    return (max(p.x for p in u)>lo[0] and min(p.x for p in u)<hi[0] and
            max(p.y for p in u)>lo[1] and min(p.y for p in u)<hi[1])


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--render",action="store_true")
    options=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    saved=ROOT/"model.blend"
    neighbor=options.project/"空间标定/V02/全校高精度白模/批次02/000002_善衡堂/model.blend"
    m=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
    b=basis_from(m["basis"]); inv=b.inverted()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    first=group(saved,m["part_id"])
    second=group(neighbor,"SYSU-SC-DRAFT-PART-000002")
    bpy.context.view_layer.update()
    west_roles={"wall","roof","detail","column","window","foundation","floor","beam"}
    first_wing=[o for o in first.values() if o.get("role") in west_roles and bounds_overlaps(o,inv,(-8.5,2.4),(-5.8,18.3))]
    second_wing=[o for o in second.values() if o.get("role") in west_roles and bounds_overlaps(o,inv,(-12.5,2.4),(-7.5,18.3))]
    f,fn=blend_tree(first_wing)
    n,nn=blend_tree(second_wing)
    left=b.to_3x3()@Vector((-1,0,0))
    right=-left
    ray_rows=[]
    for v in (4.3,7.45,11.26,13.55,16.06):
        for z in (11.3,14.65,18.62,22.15,26.7,30.98,32.15):
            origin=b@Vector((-7.85,v,z))
            h1,_,i1,r1=f.ray_cast(origin,right,3.0)
            h2,_,i2,r2=n.ray_cast(origin,left,3.0)
            if h1 is not None and h2 is not None:
                ray_rows.append({"v_m":v,"z_m":z,"real_clearance_m":round((h1-h2).length,6),
                                 "386_component":fn[i1],"387_component":nn[i2]})
    collision_pairs=f.overlap(n)
    A,_=blend_tree([first["site.land_to_shared_edge"]])
    B,_=blend_tree([second["site.campus_ground"]])
    rings=m["site_design"]["site"]["west_neighbor_shared_boundary_uv"]
    edges=[]
    for u,v in zip(rings,rings[1:]):
        length=math.dist(u,v)
        if not length:
            continue
        tangent=((v[0]-u[0])/length,(v[1]-u[1])/length)
        across=(tangent[1],-tangent[0])
        edges.append((u,v,length,across))
    seam=[]
    for a,d,length,side in edges:
        for k in range(1,max(2,round(length/.7))):
            t=k/max(2,round(length/.7))
            x,y=(u+(v-u)*t for u,v in zip(a,d))
            if x<-11.5 or x>15.3 or y<-22.5 or y>28.5:
                continue
            reach=.034
            q1=b@Vector((x+side[0]*reach,y+side[1]*reach,20))
            q2=b@Vector((x-side[0]*reach,y-side[1]*reach,20))
            aa=downward(A,q1)
            bb=downward(B,q2)
            if aa is None or bb is None:
                aa=downward(A,q2)
                bb=downward(B,q1)
            if aa is not None and bb is not None:
                seam.append({"uv":[round(x,5),round(y,5)],"separation_xy_m":2*reach,
                             "386_display_z_m":round(aa.z,6),"387_display_z_m":round(bb.z,6),
                             "display_difference_m":round(abs(aa.z-bb.z),6)})
    minimum=min([r["real_clearance_m"] for r in ray_rows] or [math.inf])
    max_gap=max([r["display_difference_m"] for r in seam] or [math.inf])
    passed=bool(ray_rows and seam and not collision_pairs and max_gap<.03 and minimum>.0)
    proof={"model_386_sha256":sha(saved),"model_387_sha256":sha(neighbor),
           "same_world_units":True,"coincident_geometry_face_pairs":len(collision_pairs),
           "minimum_observed_mesh_clearance_m":minimum,
           "maximum_seam_difference_m":max_gap,"ground_samples":seam,"elevated_clearance_samples":ray_rows,
           "passed":passed}
    (ROOT/"邻栋接边.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    if options.render:
        scene=bpy.context.scene
        shading(scene)
        scene.unit_settings.system="METRIC"
        rig=new_group("West seam camera",scene.collection)
        scene.camera=cm(scene,rig,b,"neighbor_joint",(-20.95,-45.33,33.9),(-5.9,11.1,21.8),ortho=62.,
                  res=(1510,1000))
        scene.render.resolution_x=1510;scene.render.resolution_y=1000
        scene.render.filepath=str(ROOT/"visual/neighbor_joint.png")
        bpy.ops.render.render(write_still=True)
    print(len(ray_rows),"clearance rays",len(seam),"ground samples")
    print("gap m",minimum,"seam difference m",max_gap,"overlap face pairs",len(collision_pairs))
    if not passed:
        raise RuntimeError("保存网格的邻栋接边还需复核")


if __name__=="__main__":
    main()

