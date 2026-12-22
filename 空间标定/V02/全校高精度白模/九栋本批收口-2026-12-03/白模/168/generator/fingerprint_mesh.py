"""Fingerprint mesh identity, vertices and topology from a saved Blender file."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import pack
import sys

import bpy


def fingerprint(file):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    items=sorted((obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"),
                 key=lambda obj:obj["component_id"])
    digest=hashlib.sha256()
    v=f=0
    for obj in items:
        properties=[obj.get(name) for name in ("part_id","entity_id","geometry_revision","component_id","role","room_id")]
        digest.update(json.dumps(properties,ensure_ascii=False,separators=(",",":")).encode("utf8"))
        mesh=obj.data
        for a in mesh.vertices:
            digest.update(pack("<3f",*(obj.matrix_world@a.co)))
        for face in mesh.polygons:
            digest.update(pack("<IH",len(face.vertices),face.material_index))
            digest.update(pack("<"+"I"*len(face.vertices),*face.vertices))
        v+=len(mesh.vertices)
        f+=len(mesh.polygons)
    return {"actual_mesh_sha256":digest.hexdigest(),"objects":len(items),"vertices":v,"faces":f}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("blend",type=Path)
    cli.add_argument("output",type=Path)
    a=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    a.output.resolve().write_text(json.dumps(fingerprint(a.blend.resolve()),indent=2)+"\n",encoding="utf8")

