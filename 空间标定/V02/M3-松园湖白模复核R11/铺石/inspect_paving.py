"""Read visible R11 ground, preserved Songyuan modules, and exclusion footprints."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WORK=HERE/"取证暂存"
DEFAULT=ROOT/"工作/白模检查.blend"
OLD={f"CAMPUS/PAVE/way/301016548/松园路/{i:03d}" for i in (2,3,4)}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def native(block,name,n,dtype):
    data=np.empty(n,dtype=dtype)
    block.foreach_get(name,data)
    return data


def xyz(ob):
    co=native(ob.data.vertices,"co",len(ob.data.vertices)*3,np.float32).reshape(-1,3)
    mat=np.asarray(ob.matrix_world,dtype=float)
    return co@mat[:3,:3].T+mat[:3,3]


def triangles(ob):
    ob.data.calc_loop_triangles()
    loop=ob.data.loop_triangles
    ids=native(loop,"vertices",len(loop)*3,np.int32).reshape(-1,3)
    faces=native(loop,"polygon_index",len(loop),np.int32)
    mat=native(loop,"material_index",len(loop),np.int32)
    return ids,faces,mat


def visible(ob):
    return ob.type=="MESH" and not ob.hide_render and any(not c.hide_render for c in ob.users_collection)


def ground_parts(scene):
    return [o for o in scene.objects if visible(o) and "source_surface_code" in o.data.attributes]


def capture(scene, sha):
    if "r11_road_receipt" not in scene:
        raise ValueError("铺石预读应在 R11 道路裁分和场地装配之后。")
    WORK.mkdir(exist_ok=True)
    raw,keys,trees,cover,frames=[],[],[],[],[]
    for ob in ground_parts(scene):
        vertices=xyz(ob)
        f,parent,_=triangles(ob)
        codes=native(ob.data.attributes["source_surface_code"].data,"value",len(ob.data.polygons),np.int32)[parent]
        raw.append(vertices[f]); keys.append(codes)
        frames.append({"id":ob.get("component_id",ob.name),"triangles":len(f),"material_names":[m.name for m in ob.data.materials]})
    result={"sha256":sha,"grounds":frames,"paving_original":[],"keep_visible_geometry":[],"nearby_woody_roots":trees}
    arrays={"ground_triangles":np.concatenate(raw),"ground_codes":np.concatenate(keys)}
    for ob in scene.objects:
        key=ob.get("component_id",ob.name)
        feature=ob.get("feature_id",key)
        part=ob.get("part_id","")
        if ob.type=="EMPTY" and ob.parent is None and part.startswith(("R10-TREES","R10-UNDERSTORY","R10-BUFFER")) and not ob.hide_render:
            trees.append({"id":key,"xyz":list(ob.matrix_world.translation)})
        if not visible(ob):
            continue
        if key.startswith(("R10.COVER.","R11.COVER.","R11/TURF/")) and "gc_keep" in ob.data.attributes:
            selected=native(ob.data.attributes["gc_keep"].data,"value",len(ob.data.vertices),bool)
            cover.append(xyz(ob)[selected,:2])
        if (feature in OLD or key.startswith(("R10.GARDEN.road.","R10.GARDEN.alumni.west.flush.",
                                             "R10.GARDEN.shore.north.","R10.GARDEN.songtao.south.lamp.",
                                             "R10.GARDEN.pavilion.terrace.")) or
             part.endswith("000274") and key in {"west-walk","west-step-lower","west-step-upper","west-deck-boards"}):
            prefix=f"obj_{len(result['paving_original'])+len(result['keep_visible_geometry'])}"
            ids,_,materials=triangles(ob)
            vertices=xyz(ob)
            arrays[prefix]=vertices[ids]
            arrays[prefix+"_materials"]=materials
            record={"key":prefix,"object":ob.name,"id":feature,"material_names":[m.name for m in ob.data.materials],
                    "bounds_xyz_m":[*vertices.min(axis=0).tolist(),*vertices.max(axis=0).tolist()]}
            result["paving_original" if feature in OLD else "keep_visible_geometry"].append(record)
    if len(cover):
        arrays["cover_points_xy"]=np.concatenate(cover)
    np.savez_compressed(WORK/"铺石前保存网格.npz",**arrays)
    (WORK/"铺石前保存索引.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PAVING BASE",sha,[(r["id"],r["triangles"]) for r in frames],len(trees),flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scene",type=Path,default=DEFAULT)
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    path=opts.scene.resolve()
    identity=digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    if digest(path)!=identity:
        raise ValueError("铺石基线在读取期间发生变化。")
    capture(bpy.context.scene, identity)


if __name__=="__main__":
    main()
