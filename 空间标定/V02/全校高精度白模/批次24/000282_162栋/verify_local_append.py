"""从外部保存集合读出 162 的可编辑网格并加进邻栋的本地工程内存。"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root,neighbor=[Path(s).resolve() for s in sys.argv[sys.argv.index("--")+1:]]
model=json.loads((root/"model.json").read_text(encoding="utf8"))
bpy.ops.wm.open_mainfile(filepath=str(neighbor/"model.blend"),load_ui=False)
scene=bpy.context.scene
with bpy.data.libraries.load(str(root/"model.blend"),link=True) as (source,target):
    if "Campus_Model" not in source.collections:
        raise ValueError("Campus_Model")
    target.collections=["Campus_Model"]
linked=target.collections[0]
scene.collection.children.link(linked)
bpy.context.view_layer.update()
print("Actual saved-world coordinates ready",flush=True)
new_root=bpy.data.collections.new(model["part_id"])
mesh_index={}
materials={}

def local_geometry(parent,source):
    for obj in source.objects:
        if obj.type!="MESH":
            continue
        copy=obj.copy()
        copy.data=obj.data.copy()
        copy.matrix_world=obj.matrix_world.copy()
        for index,old in enumerate(copy.data.materials):
            if old is None:
                continue
            if old not in materials:
                materials[old]=old.copy()
            copy.data.materials[index]=materials[old]
        parent.objects.link(copy)
        mesh_index[obj["component_id"]]=copy
    for item in source.children:
        destination=bpy.data.collections.new(item.name)
        parent.children.link(destination)
        local_geometry(destination,item)

local_geometry(new_root,linked)
scene.collection.children.link(new_root)
scene.collection.children.unlink(linked)
bpy.context.view_layer.update()
if any(o.library is not None or o.data.library is not None for o in mesh_index.values()):
    raise RuntimeError("unexpected library ownership in local mesh copy")
control_results=[]
for point in model["control_points"]:
    obj=mesh_index[point["component_id"]]
    actual=obj.matrix_world@obj.data.vertices[point["vertex_index"]].co
    control_results.append((actual-Vector(point["expected_xyz"])).length)
with (root/"model.blend").open("rb") as file:
    sha=hashlib.file_digest(file,"sha256").hexdigest()
with (neighbor/"model.blend").open("rb") as file:
    neighbor_sha=hashlib.file_digest(file,"sha256").hexdigest()
report={"passed":bool(control_results) and max(control_results)<=.01,
        "selected_part_id":model["part_id"],"local_collection":new_root.name,
        "local_mesh_components":len(mesh_index),"saved_162_sha256":sha,"saved_161_sha256":neighbor_sha,
        "control_point_count":len(control_results),"maximum_world_deviation_m":max(control_results),
        "method":"Read the actual saved external collection, then copy object and mesh datablocks into local ownership in the 161 scene"}
p=root/"在161场景本地追加复验.json"
p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(report,ensure_ascii=False),flush=True)
if not report["passed"]:
    raise ValueError("In-memory append coordinate check failed")
