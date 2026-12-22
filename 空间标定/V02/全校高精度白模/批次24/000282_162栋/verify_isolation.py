"""对比交付保存网格与独立目录复建结果。"""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import struct
import sys

import bpy

ROOT=Path(__file__).resolve().parent

def compare_index(folder):
    model_file=folder/"model.blend"
    manifest=json.loads((folder/"model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(model_file),load_ui=False)
    bpy.context.view_layer.update()
    col=bpy.data.collections[manifest["collection"]]
    summaries={}
    for obj in col.all_objects:
        if obj.type!="MESH":
            continue
        cid=obj["component_id"]
        h=hashlib.sha256()
        h.update(json.dumps({key:obj.get(key) for key in
                    ("part_id","entity_id","geometry_revision","component_id","role","evidence_state",
                     "source_ids_json","room_id","walk_role","model_level")},ensure_ascii=False,
                    sort_keys=True).encode("utf8"))
        h.update(struct.pack("<16f",*[v for col in obj.matrix_world for v in col]))
        mesh=obj.data
        verts=array("f",[0.0])*3*len(mesh.vertices)
        mesh.vertices.foreach_get("co",verts)
        loops=array("i",[0])*len(mesh.loops)
        mesh.loops.foreach_get("vertex_index",loops)
        mats=array("i",[0])*len(mesh.polygons)
        counts=array("i",[0])*len(mesh.polygons)
        mesh.polygons.foreach_get("material_index",mats)
        mesh.polygons.foreach_get("loop_total",counts)
        for item in (verts,loops,mats,counts):
            h.update(item.tobytes())
        h.update(json.dumps([mat.name for mat in mesh.materials],ensure_ascii=False).encode("utf8"))
        summaries[cid]=h.hexdigest()
    full=hashlib.sha256(json.dumps(summaries,sort_keys=True).encode("utf8")).hexdigest()
    save_hash=hashlib.file_digest(model_file.open("rb"),"sha256").hexdigest()
    return manifest,summaries,full,save_hash

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rebuild",type=Path)
    parser.add_argument("--reference",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path,default=ROOT/"隔离复建回读.json")
    p=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    base,one,base_hash,base_blend=compare_index(p.reference.resolve())
    rebuild,two,rebuild_hash,rebuild_blend=compare_index(p.rebuild.resolve())
    changes=sorted(key for key in one.keys()|two.keys() if one.get(key)!=two.get(key))
    report={"passed":not changes and base==rebuild,"components_in_release":len(one),
            "components_in_clean_reproduction":len(two),"different_component_ids":changes,
            "manifest_equal":base==rebuild,"source_blend_sha256":base_blend,
            "isolated_blend_sha256":rebuild_blend,"original_geometry_sha256":base_hash,
            "isolated_geometry_sha256":rebuild_hash,
            "scope":"矩阵、顶点、面拓扑、材质索引、房间归属和证据属性；隔离目录仅拷贝三份输入及生成脚本"}
    p.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if not report["passed"]:
        raise ValueError("Isolated model diverges")

if __name__=="__main__":
    main()
