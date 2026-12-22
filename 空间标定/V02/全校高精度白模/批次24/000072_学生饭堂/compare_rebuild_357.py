"""Compare two independently saved 357 collections, including world mesh attributes."""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

import bpy


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def mesh_hash(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    group=bpy.data.collections["Campus_Model"]
    bpy.context.view_layer.update()
    objects=sorted((o for o in group.all_objects if o.type=="MESH"),key=lambda o:o["component_id"])
    digest=hashlib.sha256()
    for o in objects:
        ident={"id":o["component_id"],"evidence":o["evidence_state"],"role":o["role"],
               "room":o.get("room_id"),"walk":o.get("walk_role"),
               "materials":[slot.material.name for slot in o.material_slots]}
        digest.update(json.dumps(ident,sort_keys=True,ensure_ascii=False).encode())
        for v in o.data.vertices:
            xyz=o.matrix_world@v.co
            digest.update(struct.pack("<3d",*[round(float(c),6) for c in xyz]))
        for polygon in o.data.polygons:
            face=tuple(polygon.vertices)
            digest.update(struct.pack(f"<HH?{len(face)}I",polygon.material_index,len(face),polygon.use_smooth,*face))
    return {"saved_blend_sha256":file_hash(path),"campus_mesh_sha256":digest.hexdigest(),"mesh_count":len(objects)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("original",type=Path)
    p.add_argument("isolated",type=Path)
    p.add_argument("report",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    files=[a.original/"model.json",a.isolated/"model.json"]
    compares=all(f.is_file() for f in files) and file_hash(files[0])==file_hash(files[1])
    result={"original":mesh_hash(a.original/"model.blend"),"isolated":mesh_hash(a.isolated/"model.blend"),
            "model_json_byte_equal":compares}
    result["passed"]=(compares and result["original"]["campus_mesh_sha256"]==result["isolated"]["campus_mesh_sha256"]
                      and result["original"]["mesh_count"]==result["isolated"]["mesh_count"])
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False))
    if not result["passed"]:
        raise RuntimeError("Isolated rebuild disagrees with the submitted building")


if __name__=="__main__":
    main()

