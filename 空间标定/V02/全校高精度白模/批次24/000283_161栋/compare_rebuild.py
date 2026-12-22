"""Hash separately saved/rebuilt mesh topology, data, positions and component provenance."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import bpy


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def mesh_snapshot(root):
    blend=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    collection=bpy.data.collections["Campus_Model"]
    parts=sorted(((obj["component_id"],obj) for obj in collection.all_objects if obj.type=="MESH"),
                 key=lambda item:item[0])
    signatures={}
    fixed=("part_id","entity_id","geometry_revision","role","level_id","evidence_state",
           "source_ids_json","room_id","walk_role","feature")
    for key,obj in parts:
        mesh=obj.data
        h=hashlib.sha256()
        h.update(json.dumps([key,[obj.get(k) for k in fixed]],ensure_ascii=False,
                            separators=(",",":")).encode("utf-8"))
        for row in obj.matrix_world:
            h.update(struct.pack("<4f",*row))
        for v in mesh.vertices:
            h.update(struct.pack("<3f",*v.co))
        for face in mesh.polygons:
            h.update(struct.pack("<IIB",len(face.vertices),face.material_index,int(face.use_smooth)))
            h.update(struct.pack(f"<{len(face.vertices)}I",*face.vertices))
        h.update(json.dumps([m.name for m in mesh.materials],separators=(",",":")).encode())
        signatures[key]=h.hexdigest()
    whole=hashlib.sha256(json.dumps(signatures,separators=(",",":")).encode()).hexdigest()
    return signatures,whole


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("rebuilt",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    src,hs=mesh_snapshot(a.source)
    new,hn=mesh_snapshot(a.rebuilt)
    diff=[n for n in sorted(src.keys() | new.keys()) if src.get(n)!=new.get(n)]
    same_json=file_digest(a.source/"model.json")==file_digest(a.rebuilt/"model.json")
    result={"passed":not diff and same_json,"saved_components":len(src),
            "different_components":diff,"saved_geometry_sha256":hs,
            "isolated_geometry_sha256":hn,"manifest_byte_identical":same_json,
            "saved_blend_sha256":file_digest(a.source/"model.blend"),
            "isolated_blend_sha256":file_digest(a.rebuilt/"model.blend")}
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if not result["passed"]:
        raise SystemExit("Isolated reconstruction is inconsistent.")

