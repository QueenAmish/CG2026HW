"""Reopen the accepted full Lingnan models and record the actual occupied geometry."""

from collections import Counter
import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
WORK=HERE/"取证暂存"
R09=V02/"M3-核心区步行接合R09"
IDS=("000010","000011","000037","000038")


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def registered():
    rows=read(R09/"建筑装配清单.json")["detailed"]
    by_part={r["part_id"][-6:]:r for r in rows if r["part_id"][-6:] in IDS}
    project=V02.parents[1]
    return {k:(by_part[k],project/by_part[k]["source"],project/by_part[k]["manifest"]) for k in IDS}


def bounds(o):
    q=np.asarray([tuple(o.matrix_world@Vector(p)) for p in o.bound_box],dtype=np.float64)
    return [q.min(0).tolist(),q.max(0).tolist()]


def describe(o):
    return {"component_id":o.get("component_id",o.name),"name":o.name,"type":o.type,"role":o.get("role",""),
            "walk":o.get("walk_role",""),"level":o.get("level_id",o.get("level","")),"room":o.get("room_id",""),
            "bounds":bounds(o),"faces":len(o.data.polygons) if o.type=="MESH" else 0,
            "collections":[c.name for c in o.users_collection],"visible":not o.hide_render,
            "materials":[s.material.name for s in o.material_slots if s.material]}


def inspect(code,row,source,manifest):
    sha=digest(source)
    if sha!=row["source_sha256"] or row["state"]!="accepted_white_model":
        raise RuntimeError(f"Accepted model changed: {code}: {sha}")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    cfg=read(manifest)
    if cfg["part_id"]!=row["part_id"] or cfg["geometry_revision"]!=row["geometry_revision"]:
        raise RuntimeError(f"Incorrect approved registry identity: {code}")
    campus=bpy.data.collections[row["source_collection"]]
    items=[describe(o) for o in campus.all_objects if o.type in {"MESH","FONT","CURVE"}
           and o.get("part_id")==row["part_id"]]
    roles=Counter(v["role"] for v in items)
    meter={"part":code,"part_id":row["part_id"],"entity_id":row["entity_id"],"name":row["name"],
           "geometry_revision":row["geometry_revision"],"registry_state":row["state"],
           "model_path":source.relative_to(V02).as_posix(),"model_sha256":sha,
           "manifest_path":manifest.relative_to(V02).as_posix(),"manifest_sha256":digest(manifest),
           "collection":campus.name,"scope_actual_component_count":len(items),"roles":dict(roles),
           "manifest_level_count":len(cfg["levels"]),"manifest_room_count":len(cfg["rooms"]),
           "levels":cfg["levels"],"site_contacts":cfg.get("site_contacts",[]),
           "source_scene":bpy.context.scene.name,"model_world_bounds":[
               [min(v["bounds"][0][i] for v in items) for i in range(3)],
               [max(v["bounds"][1][i] for v in items) for i in range(3)]],
           "room_objects_in_collection":sum(bool(v["room"]) for v in items)}
    print("INPUT",code,len(items),roles,flush=True)
    return meter,items


if __name__=="__main__":
    WORK.mkdir(exist_ok=True)
    result={k:inspect(k,*values) for k,values in registered().items()}
    (HERE/"完模输入验签.json").write_text(json.dumps({k:v[0] for k,v in result.items()},ensure_ascii=False,indent=2),encoding="utf8")
    (WORK/"原件构件盘点.json").write_text(json.dumps({k:v[1] for k,v in result.items()},ensure_ascii=False,indent=1),encoding="utf8")
