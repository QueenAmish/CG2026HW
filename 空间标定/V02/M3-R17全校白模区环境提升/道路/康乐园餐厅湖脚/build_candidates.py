"""Site-only application rehearsals, then independent checks with the signed building."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture_dining_shore import appearance
from dining_shore171 import apply,review,rollback
from dining_shore_data import AUDIT, GARDEN, HERE, LOOKUP, PRIMARY, RECEIPT, WORK, cid, read,sha,write,xy


CANDIDATES={"local":HERE/"609湖脚原水位退土候选.blend","low":HERE/"609西湖全湖低水候选.blend"}


def open_local(file):
    bpy.ops.wm.open_mainfile(filepath=str(file),use_scripts=False,load_ui=False)
    return bpy.context.scene


def save(file):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)


def bridge_fingerprint(scene):
    data=[]
    for obj in sorted(scene.objects,key=cid):
        if cid(obj).startswith("CAMPUS/R17/BRIDGE/WESTLAKE/"):
            m=obj.matrix_world
            data.append([cid(obj),[[round(d,6) for d in m@v.co] for v in obj.data.vertices],
                         [list(poly.vertices) for poly in obj.data.polygons]])
    return sha256(json.dumps(data,separators=(",",":")).encode()).hexdigest()


def building_column_check(scene):
    groups=read(LOOKUP)["parts"]
    row=next(r for rows in groups.values() for r in rows
             if r[0]=="bank-raised-deck-and-real-column-supports")
    ob=bpy.data.objects[row[2]]
    mat=ob.matrix_world
    mesh=ob.data
    tree=BVHTree.FromPolygons([mat@v.co for v in mesh.vertices],
        [tuple(mesh.polygons[i].vertices) for i in range(row[5],row[5]+row[6])],epsilon=0.)
    rows=[]
    for column in read(AUDIT)["lake_column_and_water_cross_sections"]:
        u,v=column["column_axis_local"]
        point=Vector((*xy(u,v),10.87))
        loc,*_=tree.ray_cast(point,Vector((0,0,1)),2.6)
        rows.append({"u_v":[u,v],"actual_column_base_z":round(loc.z,6) if loc else None,
                     "matches_source":bool(loc and abs(loc.z-11.33)<.003)})
    return rows


def main():
    modes=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    final=read(RECEIPT) if modes and RECEIPT.exists() else {}
    for mode,path in CANDIDATES.items():
        if modes and mode not in modes:
            continue
        # Check the real production entrypoint in a scene with no building.
        original=open_local(PRIMARY)
        verification_a=apply(original,mode)
        site_a=review(original)
        if not site_a["passed"]:
            write(WORK/"首轮现场复验失败.json",site_a)
            raise ValueError("不带建筑的脚点或园西湖水位检查失败")
        if apply(original,mode)["applied"]:
            raise ValueError("同一模式不能重复追加")
        restored=rollback(original)
        if restored["restored_objects"]!=len(verification_a["mesh_objects"]):
            raise ValueError("回退后岸线源件不完整")
        scene=open_local(GARDEN)
        bridge_original=bridge_fingerprint(scene)
        verification_b=apply(scene,mode)
        appearance(scene,interior=True)
        save(path)
        scene=open_local(path)
        report=review(scene)
        columns=building_column_check(scene)
        same=bridge_fingerprint(scene)==bridge_original
        finished=report["passed"] and same and all(q["matches_source"] for q in columns)
        final[mode]={"passed":finished,"source_without_building":site_a,"source_applied":verification_a,
                     "with_new_landscape":verification_b,"read_reopened":report,"actual_building_columns":columns,
                     "original_bridge_geometry_preserved":same,"rollback":restored,"file":path.name,"sha256":sha(path)}
        write(RECEIPT,final)
        print("609",mode,finished,report["five_columns_terrain"],report["uniform_saved_water"],flush=True)
        if not finished:
            raise ValueError("展示签版存在建筑支承或桥体偏移")


if __name__=="__main__":
    main()
