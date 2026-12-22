"""Compare the two saved campus collections by their stable component IDs."""

import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from elevation32 import MATERIAL_FINISH, TERMINAL_N_X
from build124 import D, Z, local


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def marker(data,level,path):
    array=np.empty(level*len(data),dtype=path[1])
    data.foreach_get(path[0],array)
    return array.tobytes()


def snapshot(folder):
    manifest=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    path=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    collection=bpy.data.collections[manifest["collection"]]
    out={}
    slab_rects=[]
    for obj in collection.all_objects:
        if obj.type!="MESH":
            continue
        mesh=obj.data
        component=obj.get("component_id")
        if not component or component in out:
            raise RuntimeError(f"Unstable component ID: {obj.name}")
        geo=hashlib.sha256()
        geo.update(np.asarray(obj.matrix_world,dtype="<f4").tobytes())
        geo.update(marker(mesh.vertices,3,("co","<f4")))
        geo.update(marker(mesh.loops,1,("vertex_index","<i4")))
        geo.update(marker(mesh.polygons,1,("loop_total","<i4")))
        face_mat=hashlib.sha256(marker(mesh.polygons,1,("material_index","<i4"))).hexdigest()
        out[component]={"geometry":geo.hexdigest(),"role":obj["role"],"materials":[m.name for m in mesh.materials],
                        "material_faces":face_mat,"walk_role":obj.get("walk_role"),"room_id":obj.get("room_id")}
        if component=="L2-slab":
            for face in mesh.polygons:
                points=[obj.matrix_world@mesh.vertices[i].co for i in face.vertices]
                if any(abs(p.z-Z[1])>.0001 for p in points):
                    continue
                coords=np.asarray([local(p)[:2] for p in points]); l=coords.min(0);h=coords.max(0)
                slab_rects.append(tuple(round(float(v),4) for v in (l[0],h[0],l[1],h[1])))
    return file_digest(path),manifest,out,slab_rects


def verify_slab_delta(before,after):
    xs=sorted({v for row in before+after for v in row[:2]})
    ys=sorted({v for row in before+after for v in row[2:]})
    removed=0.
    def contains(x,y,rows):
        return any(a<x<b and c<y<d for a,b,c,d in rows)
    for x0,x1 in zip(xs,xs[1:]):
        for y0,y1 in zip(ys,ys[1:]):
            x,y=(x0+x1)/2,(y0+y1)/2
            a,b=contains(x,y,before),contains(x,y,after)
            if a==b:
                continue
            if b or y<D-.0001 or not 4.8999<=x<=TERMINAL_N_X+.0001:
                raise ValueError(f"The L2 interior slab or an unrelated exterior edge changed: {x} {y}")
            removed+=(x1-x0)*(y1-y0)
    return removed


def main():
    old=ROOT.parents[1]/"批次31"/ROOT.name
    old_hash,old_meta,a,before_slab=snapshot(old)
    new_hash,new_meta,b,after_slab=snapshot(ROOT)
    slab_exterior_trim_m2=verify_slab_delta(before_slab,after_slab)
    removed=sorted(a.keys()-b.keys())
    added=sorted(b.keys()-a.keys())
    replaced=sorted(cid for cid in a.keys() & b.keys() if a[cid]!=b[cid])
    protected=sorted(cid for cid,ob in a.items()
                     if ob["role"] in {"floor","stair","site","sign","furniture"} or ob["room_id"]
                     or cid.startswith(("entry-","L1-porch","L2-porch","north-entry-"))
                     or re.match(r"^L[123]-(S\d\d|N\d\d|EW|EE)",cid))
    changed_protected=sorted((set(removed+replaced)&set(protected))-{ "L2-slab" })
    invariants={key:old_meta[key]==new_meta[key] for key in (
        "part_id","entity_id","geometry_revision","local_transform","frozen_plan_xy",
        "display_footprint_xy","levels","rooms","room_access","paths","site_contacts","entries")}
    # Entry objects already replaced or added in R19.5 are outside the patch.
    if changed_protected or not all(invariants.values()):
        raise ValueError(f"Protected components changed {changed_protected}; manifest invariants {invariants}")
    details={}
    for cid in removed+added+replaced:
        details[cid]={
            "before":None if cid not in a else {k:v for k,v in a[cid].items() if k not in {"geometry","material_faces"}},
            "after":None if cid not in b else {k:v for k,v in b[cid].items() if k not in {"geometry","material_faces"}},
            "geometry_changed":a.get(cid,{}).get("geometry")!=b.get(cid,{}).get("geometry"),
            "material_changed":any(a.get(cid,{}).get(k)!=b.get(cid,{}).get(k) for k in ("materials","material_faces")),
        }
    result={
        "part_id":new_meta["part_id"],"baseline":"批次31","display_revision":new_meta["display_revision"],
        "baseline_model_sha256":old_hash,"revised_model_sha256":new_hash,
        "delete":removed,"add":added,"replace":replaced,
        "counts":{"baseline":len(a),"revised":len(b),"delete":len(removed),"add":len(added),"replace":len(replaced),
                  "unchanged":len(a)-len(removed)-len(replaced),"protected_meshes_verified":len(protected)},
        "manifest_invariants":invariants,"verified_L2_west_exterior_trim_area_m2":slab_exterior_trim_m2,
        "material_semantics":{f"124 {name}":descr for name,(_,descr) in MATERIAL_FINISH.items()},
        "details":details,
    }
    (ROOT/"component_id_delta.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"passed":True,"model_sha256":new_hash,**result["counts"]},ensure_ascii=False))


if __name__=="__main__":
    main()
