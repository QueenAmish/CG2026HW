"""Reopen the two recolored source glyph meshes and the local packed alternative."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture_lingnan171 import BUILD,STAGE,append,digest
from sign_lingnan171 import IDS,apply,apply_cached,cached_records,review,review_cached,known_material


def mesh_hash(objects):
    bag = {}
    for o in objects:
        m = o.data
        xyz = np.empty(len(m.vertices)*3,np.float32)
        loop = np.empty(len(m.loops),np.int32)
        m.vertices.foreach_get("co",xyz)
        m.loops.foreach_get("vertex_index",loop)
        bag[o.name] = sha256(xyz.tobytes()+loop.tobytes()+np.asarray(o.matrix_world).tobytes()).hexdigest()
    return bag


def one(mode):
    scene = bpy.context.scene
    if mode == "raw":
        source = BUILD
        objects = append(source,IDS.__contains__)
        before = {o.name:[s.material.name for s in o.material_slots] for o in objects}
        f,g = apply,review
    else:
        source = STAGE/"实景精修/装配/实网格/000038.blend"
        index = STAGE/"实景精修/装配/构件定位/000038.json.gz"
        rows = cached_records(index)
        names = {r["mesh"] for r in rows.values()}
        objects = append(source,names.__contains__)
        before = {o.name:[p.material_index for p in o.data.polygons] for o in objects}
        f = lambda sc:apply_cached(sc,index)
        g = lambda sc:review_cached(sc,index)
    geometry = mesh_hash(objects)
    result = f(scene)
    assert result["passed"] and f(scene)==result
    out = HERE/"复验"
    temporary = out/(mode+"-字槽暂存.blend")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(temporary),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    readback = g(scene)
    assert readback==result and mesh_hash([scene.objects[n] for n in geometry])==geometry
    fixed = known_material().node_tree.nodes.get("Principled BSDF")
    report = {"passed":True,"source_sha256":digest(source),"entry_sha256":digest(HERE/"sign_lingnan171.py"),
              "source_kind":mode,"reopened":readback,"geometry_signature":geometry,
              "linear_color":list(fixed.inputs["Base Color"].default_value),"metallic":fixed.inputs["Metallic"].default_value}
    if mode=="cached":
        chosen = {}
        for r in rows.values():
            chosen.setdefault(r["mesh"],set()).update(range(r["face_start"],r["face_start"]+r["face_count"]))
        unchanged = 0
        for name,old in before.items():
            for p,j in zip(scene.objects[name].data.polygons,old,strict=True):
                if p.index not in chosen[name]:
                    assert p.material_index==j
                    unchanged += 1
        report["untouched_other_face_slots"] = unchanged
    else:
        report["original_slots"] = before
    (out/(mode+"-北门字槽回读.json")).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    temporary.unlink()
    print(mode,readback,flush=True)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode",required=True,choices=("raw","cached"))
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    one(args.mode)
