
"""Saved mesh scope and dimensional review after the fourth-floor furniture revision."""

import argparse
import hashlib
import json
import struct
import sys

import bpy
from pathlib import Path


AFFECTED={"L4-ROUND-tables","fixtures-L4-BANQUET","L4-western-booths"}


def scan(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    records={}
    samples={}
    for obj in bpy.data.collections["Campus_Model"].all_objects:
        if obj.type!="MESH":
            continue
        label=obj["component_id"]
        h=hashlib.sha256()
        h.update(obj["white_model_group"].encode("utf-8"))
        h.update(obj["role"].encode("ascii"))
        for vertex in obj.data.vertices:
            h.update(struct.pack("<3f",*(obj.matrix_world@vertex.co)))
        for face in obj.data.polygons:
            name=obj.data.materials[face.material_index].name
            h.update(name.encode("utf-8")+b"\0")
            h.update(struct.pack("<I?",len(face.vertices),face.use_smooth))
            for index in face.vertices:
                h.update(struct.pack("<I",index))
            if label in AFFECTED:
                mat=samples.setdefault(label,{}).setdefault(name,{"polygon_count":0,"z_height_mm":set()})
                mat["polygon_count"]+=1
                mat["z_height_mm"].update(round((obj.matrix_world@obj.data.vertices[k].co).z*1000)
                                            for k in face.vertices)
        records[label]=h.hexdigest()
    for ms in samples.values():
        for mats in ms.values():
            mats["z_height_mm"]=sorted(mats["z_height_mm"])
    return records,samples


def compare(new,previous):
    before,_=scan(previous)
    after,samples=scan(new)
    if before.keys()!=after.keys():
        raise ValueError("stable component ID set was altered")
    changed={i for i,digest in after.items() if before[i]!=digest}
    if changed!=AFFECTED:
        raise ValueError(f"unexpected scope changed: {sorted(changed)}")
    for name in ("L4-ROUND-tables","fixtures-L4-BANQUET"):
        mat=samples[name]["turntable_glass"]["z_height_mm"]
        valid=[b-a for i,a in enumerate(mat) for b in mat[i+1:] if b-a==17]
        if not valid:
            raise ValueError("table insert lacks its independently measured 17 mm edge")
        assert "upholstery_piping" in samples[name]
        assert samples[name]["boothback"]["polygon_count"]>100
    assert "table_linen" in samples["L4-ROUND-tables"]
    assert samples["L4-western-booths"]["boothback"]["polygon_count"]>200
    assert samples["L4-western-booths"]["soil"]["polygon_count"]>=14
    return {
        "passed":True,"scope":"L4 furniture only","unchanged_mesh_components":len(before)-len(changed),
        "previous_blend_sha256":hashlib.sha256(previous.read_bytes()).hexdigest(),
        "candidate_blend_sha256":hashlib.sha256(new.read_bytes()).hexdigest(),
        "changed_mesh_components":sorted(changed),
        "test":"4F saved vertices, faces, material roles, linen, ironed upholstery welt and glass thickness",
        "material_readback":samples,
    }


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("candidate",type=Path)
    cli.add_argument("previous",type=Path)
    cli.add_argument("--output",type=Path)
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    data=compare(args.candidate,args.previous)
    if args.output:
        args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(data["unchanged_mesh_components"],data["changed_mesh_components"])

