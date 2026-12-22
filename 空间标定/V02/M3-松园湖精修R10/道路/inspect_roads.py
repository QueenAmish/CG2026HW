"""Inventory actual terrain, paving, vegetation and garden in the copied R10 scene."""

from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
WORK = HERE / "取证暂存"
SOURCE = WORK / "调坡母件副本.blend"


def open_copy():
    with SOURCE.open("rb") as handle:
        sha = file_digest(handle, "sha256").hexdigest()
    expected = json.loads((HERE.parent/"取证暂存/复拟/集成记录.json").read_text(encoding="utf-8"))["sha256"]
    if sha != expected:
        raise ValueError("道路检验使用的复拟副本指纹不符")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    return bpy.context.scene, sha


def whole_xyz(obj):
    points = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", points)
    transform = np.asarray(obj.matrix_world)
    return points.reshape((-1,3)) @ transform[:3,:3].T + transform[:3,3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    faces = np.empty(len(obj.data.loop_triangles)*3,dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices",faces)
    return faces.reshape((-1,3))


def bound(obj):
    if obj.type=="EMPTY":
        xy=np.asarray(obj.matrix_world.translation)
        return [*xy.tolist(),*xy.tolist()]
    points = np.array([obj.matrix_world@Vector(p) for p in obj.bound_box])
    return np.concatenate((points.min(axis=0),points.max(axis=0))).tolist()


def main():
    scene,sha=open_copy()
    ground = next(o for o in scene.objects if o.get("component_id")=="R10/SITE/GROUND")
    coord, face = whole_xyz(ground),triangles(ground)
    code=np.empty(len(ground.data.polygons),np.int32)
    ground.data.attributes["source_surface_code"].data.foreach_get("value",code)
    mats = np.empty(len(ground.data.polygons),np.int32)
    ground.data.polygons.foreach_set("material_index",mats)
    np.savez_compressed(WORK/"保存地表.npz",vertices=coord,faces=face,codes=code,materials=mats)

    inventory = []
    for o in scene.objects:
        if o.type not in {"MESH","EMPTY"}:
            continue
        props = {k:o.get(k) for k in ("part_id","component_id","feature_id","role","id","zone","species","source_status")}
        groups=[c.name for c in o.users_collection]
        selected = any(s in g for s in ("松园路原铺石","R10_Garden","R10_Trees","R10_Understory","R10_Outer","连续地形与园路") for g in groups)
        if not selected and (not props["component_id"] or not props["component_id"].startswith("R10")):
            continue
        if o.parent and not selected:
            continue
        inventory.append({"name":o.name,"type":o.type,"parent":o.parent.name if o.parent else None,
                          "groups":groups,"bounds":bound(o),"verts":len(o.data.vertices) if o.type=="MESH" else 0,
                          "users":o.data.users if o.data else 0,
                          "foot":list(o.matrix_world.translation),**props})
    (WORK/"保存版构件库存.json").write_text(json.dumps({"sha256":sha,"objects":inventory},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("ROADS INVENTORY",len(coord),len(face),len(inventory),"COPIED SHA",sha,flush=True)


if __name__=="__main__":
    main()
