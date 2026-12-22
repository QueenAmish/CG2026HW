"""Index component-level replacement from the existing R19.5 501 geometry."""

import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parent
PRIOR=ROOT.parents[1]/"批次31"/ROOT.name


def meshes(base):
    target=base/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    bpy.context.view_layer.update()
    records={}
    for o in bpy.data.collections["Campus_Model"].all_objects:
        if o.type!="MESH":
            continue
        mesh=o.data
        m_index=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get("material_index",m_index)
        vert=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get("co",vert)
        loop=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get("vertex_index",loop)
        face=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get("loop_start",face)
        slots=[m.get("surface_role",m.name) if m else "unassigned" for m in mesh.materials]
        checksum=hashlib.blake2b(digest_size=20)
        for values in (m_index,vert,loop,face,np.array(o.matrix_world,dtype=np.float32)):
            checksum.update(values.tobytes())
        checksum.update("|".join(slots).encode("utf-8"))
        records[o["component_id"]]={"value":checksum.hexdigest(),"role":o["role"],
                                   "material_roles":slots,
                                   "site_reference":bool(o.get("integration_context_only",False))}
    return records


def run():
    old=meshes(PRIOR)
    new=meshes(ROOT)
    reused=[]
    replaced={}
    for key in sorted(old.keys() & new.keys()):
        if old[key]["value"]==new[key]["value"]:
            reused.append(key)
        else:
            replaced[key]=new[key]["material_roles"]
    added={key:new[key]["material_roles"] for key in sorted(new.keys()-old.keys())}
    removed={key:old[key]["role"] for key in sorted(old.keys()-new.keys())}
    old_model=json.loads((PRIOR/"model.json").read_text(encoding="utf-8"))
    new_model=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    material_to_r195={
        "aluminum":"stainless",
        "iron_grille":"iron",
        "concrete_band":"weathered stone/concrete",
        "wood_red":"weathered red lacquered wood",
        "pipe_light":"offwhite",
        "pipe_red":"red oxide",
        "ink":"ink",
        "sign_blue":"indigo",
        "sign_white":"paper",
        "sign_brushed_metal":"brushed",
        "door_dark":"iron with dark metal paint",
        "brick":"red brick",
        "brick_trim":"red facing brick, selected lighter faces",
        "brick_mortar":"red brick with recessed grey mortar field",
        "window_glass":"existing R19.5 clear glazing shader",
        "roof_tile":"existing green fired tiles",
        "roof_ridge":"existing green ridge tiles",
    }
    report={
        "part_id":new_model["part_id"],
        "before_stage":"R19.5",
        "before_model":"R19.5 中 501 建筑采用批次31完整白模，另有 103 受控灯光和总图场地",
        "after_stage":"R19.6",
        "before_model_sha256":hashlib.sha256((PRIOR/"model.blend").read_bytes()).hexdigest(),
        "after_model_sha256":hashlib.sha256((ROOT/"model.blend").read_bytes()).hexdigest(),
        "count":{"removed":len(removed),"added":len(added),"replaced":len(replaced),"unchanged":len(reused)},
        "remove_from_R19_5":removed,
        "replace_same_id_from_new":replaced,
        "append_new_component":added,
        "unchanged":reused,
        "r19_5_scene_only_keep":{"controlled_luminaire_ids_glob":"R195/081/light-103-*",
                "reason":"原 103 室真实设备及通行均保持，保留总图受控灯光驱动和场地对象。"},
        "never_append_local_site_references":[key for key,v in new.items() if v["site_reference"]],
        "resurface_new_material_roles":material_to_r195,
        "known_baseline_finish_layers":["R19.5 批次外墙着色保留分面和玻璃设置，再应用到新构件。",
                   "新增浅灰、铁件和文字材质提供单独表面语义。"],
        "routes_identical":old_model["paths"]==new_model["paths"],
        "levels_identical":old_model["levels"]==new_model["levels"],
        "rooms_identical":old_model["rooms"]==new_model["rooms"],
        "entry_landing_control_axis_identical":old_model["entrance"]==new_model["entrance"],
    }
    (ROOT/"构件增删替换.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",
                                             encoding="utf-8")
    print(json.dumps(report["count"],ensure_ascii=False))
    print("unchanged paths levels rooms entrance:",
          report["routes_identical"],report["levels_identical"],report["rooms_identical"],
          report["entry_landing_control_axis_identical"])
    print("new package sha:",report["after_model_sha256"])


if __name__=="__main__":
    run()
