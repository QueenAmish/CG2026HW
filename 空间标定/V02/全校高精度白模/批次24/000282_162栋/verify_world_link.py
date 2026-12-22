"""用外部集合链接快速独立复验 162 与相邻两栋在统一坐标中加载。"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

roots=[Path(a).resolve() for a in sys.argv[sys.argv.index("--")+1:]]
root=roots[0]
bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
scene=bpy.context.scene
collections=[bpy.data.collections["Campus_Model"]]
for neighbor in roots[1:]:
    print("Loading",str(neighbor),flush=True)
    with bpy.data.libraries.load(str(neighbor/"model.blend"),link=True) as (source,target):
        if "Campus_Model" not in source.collections:
            raise ValueError(neighbor)
        target.collections=["Campus_Model"]
    coll=target.collections[0]
    scene.collection.children.link(coll)
    collections.append(coll)
    print("Linked",coll.name,flush=True)
bpy.context.view_layer.update()
out=[]
for folder,coll in zip(roots,collections):
    m=json.loads((folder/"model.json").read_text(encoding="utf8"))
    with (folder/"model.blend").open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    meshes={obj["component_id"]:obj for obj in coll.all_objects if obj.type=="MESH"}
    if any(obj["part_id"]!=m["part_id"] for obj in meshes.values()):
        raise ValueError(folder)
    errors=[]
    for r in m["control_points"]:
        obj=meshes[r["component_id"]]
        actual=obj.matrix_world@obj.data.vertices[r["vertex_index"]].co
        errors.append((actual-Vector(r["expected_xyz"])).length)
    if max(errors)>.010:
        raise ValueError((folder,errors))
    out.append({"part_id":m["part_id"],"saved_model_sha256":sha,"components":len(meshes),
                "control_points":len(errors),"maximum_error_m":max(errors)})
(result:=root/"同坐标链接复验.json").write_text(json.dumps({
    "passed":True,"mode":"external_collection_link_in_saved_162_scene","parts":out,
    "scope":"独立保存版外部链接、统一世界坐标和归属，保存集合不变"
},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(result,flush=True)
