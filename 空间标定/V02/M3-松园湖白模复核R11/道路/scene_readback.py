"""Extract the surface and pre-existing road components from the locked R10 scene."""

from hashlib import file_digest
import json
from pathlib import Path

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
R10=HERE.parents[1]/"M3-松园湖精修R10"
MASTER=R10/"松园湖_实景样板R10.blend"
COPY=WORK/"R10母件副本.blend"
SHA="974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"


def digest(path):
    with path.open("rb") as h:
        return file_digest(h,"sha256").hexdigest()


def open_copy():
    if digest(COPY)!=SHA or digest(MASTER)!=SHA:
        raise ValueError("道路检查输入必须为锁定的 R10 974ec07c 保存版副本。")
    bpy.ops.wm.open_mainfile(filepath=str(COPY),load_ui=False,use_scripts=False)
    return bpy.context.scene


def vertices(obj):
    raw=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get("co",raw)
    transform=np.asarray(obj.matrix_world,dtype=float)
    return raw.reshape(-1,3)@transform[:3,:3].T+transform[:3,3]


def faces(obj):
    obj.data.calc_loop_triangles()
    loop=obj.data.loop_triangles
    raw=np.empty(len(loop)*3,dtype=np.int32)
    parent=np.empty(len(loop),dtype=np.int32)
    loop.foreach_get("vertices",raw)
    loop.foreach_get("polygon_index",parent)
    return raw.reshape(-1,3),parent


def screen_hard(obj, name):
    if obj.get("feature_id","").startswith("CAMPUS/PAVE/"):
        return True
    if name.startswith("R10.GARDEN."):
        return any(x in name for x in ("pavilion.terrace","pavilion.step","road.","flush.","shore.","drain."))
    if obj.get("room_id"):
        return False
    token=(name+" "+obj.name).lower()
    if not obj.get("part_id","").endswith(("000287","000274","000278")):
        return False
    return any(word in token for word in ("outdoor","step","stairs","platform","pavement","sidewalk","forecourt",
                                         "ground","site.","apron","porch","plaza","walk","deck","gate"))


def main():
    scene=open_copy()
    base=next(o for o in scene.objects if o.get("component_id")=="R10/SITE/GROUND")
    xyz,tri=vertices(base),faces(base)[0]
    codes=np.empty(len(base.data.polygons),dtype=np.int32)
    base.data.attributes["source_surface_code"].data.foreach_get("value",codes)
    indices=np.empty(len(base.data.polygons),dtype=np.int32)
    base.data.polygons.foreach_get("material_index",indices)
    materials=[m.name for m in base.data.materials]
    np.savez_compressed(WORK/"R10保存地表.npz",vertices=xyz,faces=tri,codes=codes,materials=indices)

    arrays, features, roots = {}, [], []
    for obj in scene.objects:
        name=obj.get("component_id",obj.name)
        if obj.type=="EMPTY" and obj.parent is None and obj.get("part_id","").startswith(("R10-TREES","R10-UNDERSTORY","R10-BUFFER")):
            roots.append({"id":name,"xyz":list(obj.matrix_world.translation)})
        if obj.type!="MESH":
            continue
        if name.startswith("R10.COVER."):
            p=vertices(obj)
            keep=np.empty(len(p),dtype=bool)
            obj.data.attributes["gc_keep"].data.foreach_get("value",keep)
            arrays[name]=p[keep,:2]
        if not screen_hard(obj,name) or not len(obj.data.polygons):
            continue
        p=vertices(obj)
        f=faces(obj)[0]
        tri_xyz=p[f]
        a,b=tri_xyz[:,1]-tri_xyz[:,0],tri_xyz[:,2]-tri_xyz[:,0]
        on_top=(a[:,0]*b[:,1]-a[:,1]*b[:,0])>.00005
        tri_xyz=tri_xyz[on_top]
        if not len(tri_xyz):
            continue
        key=f"hard_{len(features)}"
        arrays[key]=tri_xyz
        features.append({"key":key,"object":obj.name,"id":obj.get("feature_id",name),
                         "part":obj.get("part_id",""),"role":obj.get("role",""),"faces":len(tri_xyz)})

    np.savez_compressed(WORK/"R10可见铺面与草脚.npz",**arrays)
    (WORK/"R10地面与构件索引.json").write_text(json.dumps({"sha256":SHA,"materials":materials,
        "ground_vertices":len(xyz),"ground_triangles":len(tri),"hard_objects":features,"tree_roots":roots},
        ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("R11 SCREEN INPUT",len(xyz),len(tri),len(features),len(roots),flush=True)


if __name__=="__main__":
    main()
