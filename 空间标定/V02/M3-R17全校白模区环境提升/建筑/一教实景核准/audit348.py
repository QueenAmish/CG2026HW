"""Read effective façade slots and the prior physical stair signature from the current editable 348."""

from hashlib import file_digest
import json
from pathlib import Path
import re

import bpy
import numpy as np
from mathutils import Vector


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SOURCE = STAGE / "实景精修/建筑/材质库/000291.blend"
RE = re.compile(r"west|south|east_stair_gallery|side|retaining|threshold|entry|gate|facade|sill|riser|aluminum",re.I)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def cid(o):
    return str(o.get("component_id") or o.get("feature_id") or o.name)


def base_name(m):
    source = m.get("r17_source_surface")
    return source.name if isinstance(source,bpy.types.Material) else m.get("r17_finish_review_source") or m.name


def values(socket):
    if socket.is_linked:
        return [[l.from_node.type,l.from_socket.name] for l in socket.links]
    value=socket.default_value
    return round(value,5) if isinstance(value,float) else [round(v,5) for v in value]


def nodes(m):
    output = {"m":m.name,"source":base_name(m),"display_color":list(m.diffuse_color)}
    t=m.node_tree
    out=next((n for n in t.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output),None) if t else None
    sh=out.inputs["Surface"].links[0].from_node if out and out.inputs["Surface"].is_linked else None
    if sh and sh.type=="BSDF_PRINCIPLED":
        output["pbr"]={key:values(sh.inputs[key]) for key in ("Base Color","Roughness","Normal","Alpha",
                        "Transmission Weight","Metallic","IOR","Coat Weight")}
        if sh.inputs["Base Color"].is_linked:
            g=sh.inputs["Base Color"].links[0].from_node
            keys=("Source Color","Color Target","Color Mix","Color Variation","Micro Relief m","Material Roughness","Moisture")
            output["origin_node_group"] = g.node_tree.name if g.type=="GROUP" and g.node_tree else g.type
            output["effective_inputs"]={k:values(g.inputs[k]) for k in keys if g.inputs.get(k)}
    return output


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    exterior=bpy.data.collections.get("Exterior_000291")
    assert exterior
    data, material = [], {}
    for o in exterior.all_objects:
        if o.type!="MESH" or not RE.search(cid(o)):
            continue
        xyz=np.asarray([list(o.matrix_world@Vector(v)) for v in o.bound_box])
        if xyz[:,0].min()>180 and "east" not in cid(o).lower():
            continue
        faces=np.empty(len(o.data.polygons),dtype=np.int32)
        o.data.polygons.foreach_get("material_index",faces)
        used=np.bincount(faces)
        bindings=[]
        for j,k in enumerate(used):
            if k and j<len(o.material_slots) and (m:=o.material_slots[j].material):
                material.setdefault(m.name,nodes(m))
                bindings.append([j,m.name,int(k)])
        data.append({"id":cid(o),"object":o.name,"role":o.get("role"),"bounds_world_m":[xyz.min(0).round(6).tolist(),xyz.max(0).round(6).tolist()],
                     "slots":bindings,"visibility":[o.hide_render,o.hide_viewport],
                     "contact_marker":o.get("R17 · 门坪共面修订")})
    out={"source_sha256":sha(SOURCE),"source":str(SOURCE),"actual_slots":material,"exterior":data}
    (HERE/"实库有效材质和脚点.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(len(data),len(material),out["source_sha256"],flush=True)


if __name__=="__main__":
    main()
