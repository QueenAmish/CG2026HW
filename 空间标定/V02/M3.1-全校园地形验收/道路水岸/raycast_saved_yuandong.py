"""Reopen a campus Blender file and check the road patch against stored mesh faces."""

import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
DOWN = Vector((0.,0.,-1.))


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle,"sha256").hexdigest()


def cast(surface, lookup, xyz):
    x,y,z = xyz
    for dx,dy in ((0.,0.),(.00018,0.),(-.00018,0.),(0.,.00018),(0.,-.00018)):
        origin = Vector((x+dx,y+dy,z+.38))
        hit, _, index, _ = surface.ray_cast(origin,DOWN,.76)
        if hit is not None:
            return float(hit.z),*lookup[index]
    raise ValueError(f"保存版园东路无地表命中：{xyz}")


def saved_triangles(objects, bounds):
    west,south,east,north=bounds
    points,faces,lookup=[],[],[]
    for obj in objects:
        data=obj.data
        xyz=np.empty(len(data.vertices)*3,dtype=np.float32)
        data.vertices.foreach_get("co",xyz)
        matrix=np.array(obj.matrix_world)
        xyz=xyz.reshape((-1,3))@matrix[:3,:3].T+matrix[:3,3]
        data.calc_loop_triangles()
        corners=np.empty(len(data.loop_triangles)*3,dtype=np.int32)
        data.loop_triangles.foreach_get("vertices",corners)
        corners=corners.reshape((-1,3))
        x,y=xyz[corners,:2].transpose((2,0,1))
        selected=np.flatnonzero((x.max(axis=1)>=west-.001)&(x.min(axis=1)<=east+.001)&
                                (y.max(axis=1)>=south-.001)&(y.min(axis=1)<=north+.001))
        ids,new_faces=np.unique(corners[selected].ravel(),return_inverse=True)
        faces.extend((new_faces.reshape((-1,3))+len(points)).tolist())
        points.extend(xyz[ids].tolist())
        for index in selected:
            material=data.loop_triangles[int(index)].material_index
            lookup.append((data.materials[material].name,obj.name))
    return BVHTree.FromPolygons(points,faces,all_triangles=True),lookup


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene",type=Path)
    parser.add_argument("--after",action="store_true",help="check after-material instead of the baseline")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    baseline = json.loads((HERE.parent/"基线引用.json").read_text(encoding="utf-8-sig"))
    if args.after and args.scene is None:
        parser.error("--after requires a saved --scene")
    source = args.scene.resolve() if args.scene else Path(baseline["source_scene"])
    opening_sha = digest(source)
    if not args.after and opening_sha!=baseline["source_scene_sha256"]:
        raise ValueError("R06 保存版指纹改变")
    with gzip.open(HERE/"道路水岸措施.json.gz","rt",encoding="utf-8") as handle:
        patch=json.load(handle)["patches"][0]
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    store=bpy.data.collections["连续地表与道路水体"]
    rx0,ry0,rx1,ry1=patch["bounds_xy"]
    selection=[]
    for group in store.children:
        gx0,gy0,gx1,gy1=group["bounds_xy"]
        if rx1<gx0 or gx1<rx0 or ry1<gy0 or gy1<ry0:
            continue
        selection.extend(obj for obj in group.objects if obj.type=="MESH")
    surface,lookup=saved_triangles(selection,patch["bounds_xy"])
    data=[]
    for check in patch["controls"]:
        xyz=check["xyz"]
        altitude, material, object_name=cast(surface,lookup,xyz)
        error=abs(altitude-xyz[2])
        if error>.01:
            raise ValueError(f"保存版园东路高程偏差 {error:.5f}m：{xyz}")
        expected=None
        if "material_index" in check:
            name=patch["palette"][check["material_index"]]["name"] if args.after else check["previous_material_name"]
            expected="全校 · "+name
            if material!=expected:
                raise ValueError(f"保存版园东路材质 {material} 与 {expected} 不一致：{xyz}")
        data.append({"xyz":xyz,"actual_z_m":altitude,"error_m":error,
                     "expected_material":expected,"material":material,"object":object_name})
    content={"passed":True,"scene_sha256":opening_sha,"stage":"M3.1" if args.after else "R06",
             "controls":len(data),"max_error_m":max(row["error_m"] for row in data),
             "material_checks":sum(row["expected_material"] is not None for row in data),"rows":data}
    output=args.output or HERE/("园东路M3.1保存版射线.json" if args.after else "园东路R06保存版射线.json")
    output.write_text(json.dumps(content,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("YUANDONG SAVED BLEND VERIFIED",opening_sha,len(data),content["max_error_m"],flush=True)


if __name__=="__main__":
    main()
