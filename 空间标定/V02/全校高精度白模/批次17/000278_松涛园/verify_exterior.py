
"""Compare the retained architectural envelopes directly from both saved files."""
import argparse
from pathlib import Path
import hashlib,json,struct,sys
import bpy

p=argparse.ArgumentParser()
p.add_argument("candidate",type=Path)
p.add_argument("archived",type=Path)
p.add_argument("--output",type=Path)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])

def geometry(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    out={}
    for o in bpy.data.collections["Campus_Model"].all_objects:
        if o.get("white_model_group") not in ("roof","facade","site","basement") or o.type!="MESH":
            continue
        h=hashlib.sha256()
        for vtx in o.data.vertices:
            h.update(struct.pack("<3f",*(o.matrix_world@vtx.co)))
        for poly in o.data.polygons:
            h.update(struct.pack("<I",len(poly.vertices)))
            for index in poly.vertices:
                h.update(struct.pack("<I",index))
        out[o["component_id"]]=h.hexdigest()
    return out

old=geometry(a.archived)
new=geometry(a.candidate)
if old!=new:
    missing=set(old)-set(new)
    extra=set(new)-set(old)
    changed=[key for key in set(old)&set(new) if old[key]!=new[key]]
    raise ValueError(f"retained exterior mismatch: missing={missing} extra={extra} changed={changed}")
data={"part_id":"SYSU-SC-DRAFT-PART-000278","archived_display_revision":"SONGTAO-359-R01",
      "candidate_display_revision":"SONGTAO-359-R03","same_position_and_topology":True,
      "checked_meshes":len(old),"component_sha256":old}
if a.output:
    a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"retained exterior meshes: {len(old)}")

