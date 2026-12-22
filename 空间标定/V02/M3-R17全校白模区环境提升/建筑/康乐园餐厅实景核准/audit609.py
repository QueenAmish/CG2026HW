"""Read the 609 effective slots, original waterfront columns and current public ground."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
R17 = HERE.parents[1]
sys.path.insert(0,str(R17/"建筑/活动中心湖侧"))
from audit301 import bounds, cid, load, material_state, save, sha, source_name

SOURCE = R17/"实景精修/建筑/材质库/000218.blend"
CACHE = R17/"实景精修/装配/实网格/000218.blend"
INDEX = R17/"实景精修/装配/构件定位/000218.json.gz"
SITE = R17/"工作/精修/联合景观.blend"
WHITE = R17.parent/"全校高精度白模/批次16/000218_康乐园餐厅"
STATICS = R17/"工作/精修/站位初样"
XY = load(WHITE/"model.json")["model_transform"]


def world(u,v,z):
    o,a,b = (XY[k] for k in ("translation","u","v"))
    return Vector((o[0]+a[0]*u+b[0]*v,o[1]+a[1]*u+b[1]*v,z))


def local(point):
    o,a,b = (XY[k] for k in ("translation","u","v"))
    x,y = point[0]-o[0],point[1]-o[1]
    return [round(x*a[0]+y*a[1],6),round(x*b[0]+y*b[1],6),round(point[2],6)]


def physical_components(scene):
    native = [bpy.data.collections.get(n) for n in ("Exterior_000218","Interior_000218")]
    data = {}
    for group in native:
        for obj in group.all_objects:
            if obj.type!="MESH":
                continue
            m = {slot.material.name:material_state(slot.material) for slot in obj.material_slots if slot.material}
            p = [local(obj.matrix_world@Vector(v)) for v in obj.bound_box]
            counts = {s.name:sum(poly.material_index==i for poly in obj.data.polygons)
                      for i,s in enumerate(obj.material_slots) if s.material}
            data[cid(obj)] = {"group":group.name,"name":obj.name,"role":obj.get("role"),"bounds":bounds(obj),
                              "local_bounding_box":[[round(f(a[k] for a in p),6) for k in range(3)] for f in (min,max)],
                              "hidden_render":obj.hide_render,"hidden_viewport":obj.hide_viewport,"faces":len(obj.data.polygons),
                              "material_face_use":counts,"materials":m}
    return data


def site_around(scene):
    exact = ("E-03 N-02 · 接地与绿地","E-02 N-02 · 接地与绿地","E-02 N-02 · 地面道路与广场",
             "E-02 N-02 · 水面参考","E-03 N-02 · 水面参考")
    with bpy.data.libraries.load(str(SITE),link=False) as (available,chosen):
        chosen.objects = [n for n in available.objects if n in exact or any(k in n for k in ("园西湖","餐厅岸","西湖岸"))]
    for obj in chosen.objects:
        if obj and obj.type=="MESH" and not obj.hide_render:
            scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    return [o for o in chosen.objects if o and o.type=="MESH" and not o.hide_render]


def ray_item(scene,point,direction,limit=150.):
    deps = bpy.context.evaluated_depsgraph_get()
    cursor = point.copy()
    seen = []
    while len(seen)<5:
        hit,where,n,face,obj,_ = scene.ray_cast(deps,cursor,direction,distance=limit)
        if not hit:
            break
        cursor = where+direction*.005
        limit -= (cursor-point).length
        point = cursor.copy()
        if limit<=0:
            break
        if not obj.hide_render and obj.type=="MESH" and 0<=face<len(obj.data.polygons):
            mat_index = obj.data.polygons[face].material_index
            mat = obj.material_slots[mat_index].material if mat_index < len(obj.material_slots) else None
            seen.append({"id":cid(obj),"face":face,"raw":source_name(mat) if mat else None,"world":[round(v,6) for v in where],
                         "local":local(where),"normal":[round(v,6) for v in n]})
        if len(seen)>=1 and seen[-1]["raw"] and "glass" not in seen[-1]["raw"].casefold():
            break
    return seen


def shots(scene):
    result = {}
    for key in ("W01","W08"):
        case = load(STATICS/(key+"_二次接边.json"))
        m = Matrix(case["projection"])
        grid = []
        f = 36./case["lens"]
        for y in (.16,.25,.37,.47,.56,.63,.665,.70):
            for x in (.14,.26,.37,.49,.61,.73,.85,.93):
                vector = (m.to_3x3()@Vector(((x-.5)*f,(.5-y)*f*.625,-1.))).normalized()
                grid.append({"screen":[x,y],"responses":ray_item(scene,m.translation,vector)})
        result[key] = grid
    return result


def saved_mesh_bvh(objects):
    return [(obj,BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                                     [tuple(poly.vertices) for poly in obj.data.polygons])) for obj in objects]


def vertical_check(objects,x,y):
    hits = []
    for obj,bvh in objects:
        p,_,i,_ = bvh.ray_cast(Vector((x,y,24.)),Vector((0.,0.,-1.)),20.)
        if p is not None:
            hits.append({"component":cid(obj),"face":i,"z":round(p.z,6),"hidden":obj.hide_render})
    return sorted(hits,key=lambda v:-v["z"])


def underlay(scene,public):
    column_points = [(2.14,13.27),(7.10,13.20),(12.08,13.20),(17.05,13.16),(22.10,13.16)]
    bank = saved_mesh_bvh([obj for obj in scene.objects if cid(obj) in {"shore-side-continuous-display-bank-under-column-feet","site-local-display-patch-native-fit"}])
    public = saved_mesh_bvh(public)
    results = []
    for u,v in column_points:
        samples = []
        for at in (v-.22,v,v+.22,v+.75,v+1.35,v+2.9):
            point = world(u,at,0.)
            samples.append({"u_v":[u,at],"world_xy":list(point[:2]),"joint_public":vertical_check(public,*point[:2]),
                            "old_local":vertical_check(bank,*point[:2])})
        results.append({"column_axis_local":[u,v],"sections":samples})
    return results


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    building = physical_components(scene)
    bare = shots(scene)
    public = site_around(scene)
    supported = shots(scene)
    undercroft = underlay(scene,public)
    data = {"source_sha256":sha(SOURCE),"cache_sha256":sha(CACHE),"face_index_sha256":sha(INDEX),"site_sha256":sha(SITE),
            "original_components":building,"building_camera_rays":bare,"joint_context_camera_rays":supported,
            "joint_context_objects":[{"id":cid(o),"name":o.name,"bounds":bounds(o)} for o in public],
            "lake_column_and_water_cross_sections":undercroft,"transform":XY}
    save(HERE/"签名外观与湖脚回读.json",data)
    print("609 inventory",len(building),[cid(o) for o in public],flush=True)


if __name__=="__main__":
    main()
