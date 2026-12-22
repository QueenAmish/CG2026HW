"""Read the saved current forecourt, R09 terrain, and correct R09 369 exterior."""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R10 = V02 / "M3-松园湖精修R10"
R09 = V02 / "M3-核心区步行接合R09"
MOTHER = R10 / "松园湖_实景样板R10.blend"
TARGET_SHA = "974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"
AREA = (353.0, 349.0, 487.0, 435.0)
GYM_ID = "SYSU-SC-DRAFT-PART-000277"
SITE_ID = "R10/SITE/GROUND"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as src:
        return file_digest(src,"sha256").hexdigest()


def vertices(obj):
    out = np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get("co",out)
    c = out.reshape(-1,3).astype(np.float64)
    xf = np.asarray(obj.matrix_world)
    return c @ xf[:3,:3].T + xf[:3,3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    indices=np.empty(len(obj.data.loop_triangles)*3,dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices",indices)
    return indices.reshape(-1,3)


def tree(co,faces):
    return BVHTree.FromPolygons(co.tolist(),faces.tolist(),all_triangles=True)


def hit(bvh,xy,z=58.):
    point,normal,index,_=bvh.ray_cast((*xy,z),(0.,0.,-1.),100.)
    return None if point is None else (float(point.z),int(index),float(normal.z))


def ground(scene):
    obj=next(o for o in scene.objects if o.get("component_id")==SITE_ID)
    return obj,vertices(obj),triangles(obj),np.asarray([o.value for o in obj.data.attributes["source_surface_code"].data],dtype=np.int32)


def append_gym(scene):
    docs=read(R09/"装配记录/000277.json")
    filename=R09/docs["asset"]
    if digest(filename)!=docs["asset_sha256"]:
        raise ValueError("369 体育馆 R09 资产指纹不符。")
    with bpy.data.libraries.load(str(filename),link=False) as (src,dst):
        if docs["exterior"] not in src.collections:
            raise ValueError("R09 体育馆缺少已验收室外集合。")
        dst.collections=[docs["exterior"]]
    original=dst.collections[0]
    if original.get("part_id") != GYM_ID:
        raise ValueError("R09 体育馆部件 ID 不符。")
    omitted=[]
    exclude={r["component"] for r in docs["site_components"]}
    for obj in list(original.all_objects):
        if obj is None:
            continue
        if obj.type not in {"MESH","EMPTY"} or obj.get("component_id") in exclude:
            omitted.append(obj.get("component_id",obj.name))
            for owner in list(obj.users_collection):
                owner.objects.unlink(obj)
    original.hide_render=False
    original.hide_viewport=False
    return original, docs, omitted


def current_spatial(scene,directory):
    obj,co,tri,codes=ground(scene)
    a,b,c,d=AREA
    p=co[tri,:2]
    inside=((p[:,:,0].max(1)>=a)&(p[:,:,0].min(1)<=c)&(p[:,:,1].max(1)>=b)&(p[:,:,1].min(1)<=d))
    indexes,back=np.unique(tri[inside].ravel(),return_inverse=True)
    np.savez_compressed(directory/"R10实际广场三角面.npz",vertices=co[indexes],faces=back.reshape(-1,3),codes=codes[inside],sample_indices=np.flatnonzero(inside))
    cast=tree(co,tri)
    names=[slot.material.name if slot.material else None for slot in obj.material_slots]
    ordered=Counter(codes[inside].tolist())
    plant=[]
    for v in scene.objects:
        cid=v.get("id",v.get("entity_id",v.get("component_id","")))
        if v.type=="EMPTY" and str(cid).startswith(("R10-T-","R10-U-","R10-BUFFER")):
            xyz=list(v.matrix_world.translation)
            if 361.0<=xyz[0]<=483.0 and 357.0<=xyz[1]<=421.0:
                plant.append({"id":cid,"xyz_m":xyz})
    raypoints=[]
    for x in (366.,373.,380.,390.,402.,417.792,430.,441.,455.,467.,478.):
        for y in (361.,369.,372.,374.30,378.,383.,387.,391.611,395.,399.,403.,411.,419.):
            found=hit(cast,(x,y))
            if found:
                raypoints.append({"xy":[x,y],"z":found[0],"code":int(codes[found[1]])})
    return {"R10_xyz_bounds":[co.min(0).tolist(),co.max(0).tolist()],"R10_material_slots":names,"crop_face_counts":dict(ordered),
            "R10_zone_ground_height":raypoints,"trees_present":plant,
            "gym_objects_already_in_R10":len([o for o in scene.objects if o.get("part_id")==GYM_ID])}


def main():
    opts=argparse.ArgumentParser()
    opts.add_argument("--source",type=Path,default=MOTHER)
    args=opts.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    folder=HERE/"取证暂存"
    folder.mkdir(exist_ok=True)
    source=digest(args.source)
    if source!=TARGET_SHA:
        raise ValueError(f"R10 实际保存指纹已变化 {source}")
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    details=current_spatial(scene,folder)
    collection, reference, skipped=append_gym(scene)
    scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    details["gym_asset_sha256"]=reference["asset_sha256"]
    details["dropped_overlapping_reference"]=skipped
    details["gym_site_contacts"]=reference["site_contacts"]
    details["source_mother_sha256"]=source
    hero_parts=[]
    for o in collection.all_objects:
        if o is not None and o.type=="MESH":
            key=o.get("component_id","")
            coords=vertices(o)
            if not len(coords):
                continue
            box=[coords.min(0).tolist(),coords.max(0).tolist()]
            if box[0][1] < 424.0:
                hero_parts.append({"id":key,"name":o.name,"bounds":box,"vertices":len(coords)})
            if "south" in key and any(k in key for k in ("tread","pav","stair","ground","site","plaz")):
                print("369",key,box,flush=True)
    details["gym_south_visible_parts"]=hero_parts
    details["canteen_north_steps_parts"]=[{"id":o.get("component_id"),"bounds":[vertices(o).min(0).tolist(),vertices(o).max(0).tolist()]}
        for o in scene.objects if o.type=="MESH" and o.get("part_id","").endswith("000278") and o.get("component_id") in {"north-fan-steps","north-arcade-platform","slab-L1"}]
    write(folder/"R10与369诊断.json",details)
    print("preliminary bounds",details["R10_xyz_bounds"],"mat",names if (names:=details["R10_material_slots"]) else [])
    print("trees",details["trees_present"], "R10 has gym",details["gym_objects_already_in_R10"],"gym active south",len(hero_parts),flush=True)


if __name__=="__main__":
    main()
