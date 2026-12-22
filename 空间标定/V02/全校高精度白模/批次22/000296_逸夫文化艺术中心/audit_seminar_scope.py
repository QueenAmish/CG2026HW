"""Compare the saved R01 and R02 .blend meshes and prove the two-room scope of the latter."""

from array import array
import hashlib
import json
from pathlib import Path
import sys

import bpy


ROOT=Path(__file__).resolve().parent
OLD=Path(sys.argv[sys.argv.index("--")+1]).resolve()
TARGET={"L4-403","L5-503"}


def digest(file):
    with file.open("rb") as source:
        return hashlib.file_digest(source,"sha256").hexdigest()


def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.context.view_layer.update()
    records={}
    for obj in bpy.data.collections["Campus_Model"].all_objects:
        if obj.type!="MESH":
            continue
        vertices=array("f",[0.])*(len(obj.data.vertices)*3)
        obj.data.vertices.foreach_get("co",vertices)
        polygons=array("i",[0])*len(obj.data.loops)
        obj.data.loops.foreach_get("vertex_index",polygons)
        face_spans=array("i",[0])*len(obj.data.polygons)
        face_indices=array("i",[0])*len(obj.data.polygons)
        obj.data.polygons.foreach_get("loop_total",face_spans)
        obj.data.polygons.foreach_get("material_index",face_indices)
        matrix=array("f",(x for row in obj.matrix_world for x in row))
        sum=hashlib.sha256()
        for block in (vertices,polygons,face_spans,face_indices,matrix):
            sum.update(block)
        materials=[(slot.material.name,list(slot.material.diffuse_color)) for slot in obj.material_slots if slot.material]
        sum.update(json.dumps(materials,ensure_ascii=False,sort_keys=True).encode("utf-8"))
        records[obj["component_id"]]=(obj.get("room_id",""),sum.hexdigest())
    return records


first,last=snapshot(OLD),snapshot(ROOT/"model.blend")
diffs=[]; unaffected=0; unexpected=[]
for ident in sorted(first.keys()|last.keys()):
    a,b=first.get(ident),last.get(ident)
    if a==b:
        unaffected+=1
        continue
    assigned=(b or a)[0]
    if assigned not in TARGET:
        unexpected.append(ident)
    diffs.append({"component_id":ident,"room_id":assigned,"change":"edited" if a and b else "added" if b else "removed"})
out={"passed":bool(diffs) and not unexpected,"source_model_sha256":digest(OLD),"revised_model_sha256":digest(ROOT/"model.blend"),
     "identical_meshes":unaffected,"edited_or_new_objects":len(diffs),"unexpected":unexpected,"changes":diffs}
(ROOT/"局部修订复核.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in out.items() if k!="changes"},ensure_ascii=False))
if not out["passed"]:
    raise SystemExit("Only the two documented seminar rooms can change in this revision.")
