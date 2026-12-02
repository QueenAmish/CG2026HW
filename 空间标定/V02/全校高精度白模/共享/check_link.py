"""Independently append accepted building collections into one V01-coordinate Blender scene."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def append(building):
    manifest=json.loads((building/"model.json").read_text(encoding="utf-8"))
    with bpy.data.libraries.load(str(building/"model.blend"),link=False) as (source,target):
        if manifest["collection"] not in source.collections:
            raise ValueError(f"可链接集合缺失 {building}")
        target.collections=[manifest["collection"]]
    collection=target.collections[0]
    bpy.context.scene.collection.children.link(collection)
    collection.name=manifest["part_id"]
    bpy.context.view_layer.update()
    objects=[o for o in collection.all_objects if o.type=="MESH"]
    mesh={o["component_id"]:o for o in objects}
    if len(mesh)!=len(objects):
        raise ValueError(f"链接后出现重复构件 ID {building}")
    if any(obj["part_id"]!=manifest["part_id"] for obj in mesh.values()):
        raise ValueError(f"链接后楼栋归属错误 {building}")
    errors=[]
    for row in manifest["control_points"]:
        obj=mesh[row["component_id"]]
        actual=obj.matrix_world@obj.data.vertices[row["vertex_index"]].co
        errors.append((actual-Vector(row["expected_xyz"])).length)
    if max(errors)>.01:
        raise ValueError(f"链接到统一场景后坐标变化 {building}")
    return {"part_id":manifest["part_id"],"mesh_count":len(mesh),"control_points":len(errors),
            "max_error_m":max(errors),"source_blend":building.name+"/model.blend"}


def test(buildings):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.scene.unit_settings.scale_length=1.
    records=[append(building) for building in buildings]
    ids={row["part_id"] for row in records}
    if len(ids)!=len(records):
        raise ValueError("同一栋楼在组合场景里出现多次")
    return {"passed":True,"append_test_in_blender":bpy.app.version_string,"part_count":len(records),"parts":records,
            "scope":"collection_link_and_coordinate_repeatability"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("buildings",nargs="+",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    report=test([path.resolve() for path in a.buildings])
    text=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if a.output:
        a.output.write_text(text,encoding="utf-8")
    print(text)
