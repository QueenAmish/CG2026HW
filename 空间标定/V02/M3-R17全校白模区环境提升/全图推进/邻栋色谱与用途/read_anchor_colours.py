"""Read representative wall and roof albedo from one signed exterior collection at a time."""

from collections import defaultdict
import json
from pathlib import Path
import re

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
LIBRARY=R17/"实景精修/建筑/材质库"
SIGNATURES=R17/"实景精修/台账/单栋来源和组装签名.json"
SAMPLES=(1,2,10,12,38,49,65,68,72,75,98,102,106,114,129,136,137,138,218,267,268,272,277,
         282,283,287,288,289,291,294,295)
OPENING=re.compile(r"pane|glass|louver|window|frame|door|fence|rail|gutter|soil|flower|curb|transparent|光源|窗|门扇")


def to_srgb(linear):
    def transfer(x):
        x=max(0.,min(1.,float(x)))
        return int(round(255*(12.92*x if x<.0031308 else 1.055*x**(1/2.4)-.055)))
    return "#"+"".join(f"{transfer(c):02X}" for c in linear[:3])


def classify(obj):
    role=str(obj.get("role", "")).lower()
    tag=str(obj.get("component_id",obj.name)).lower()
    if role.startswith("site") or tag.startswith(("site.","site_")) or OPENING.search(role):
        return None
    if role in {"roof","roofing","roof_shell","roof_cladding","canopy_roof"}:
        return "roof"
    if role in {"wall","wall_finish","facade","facade_panel","envelope","external_wall","curtain_wall"}:
        return "wall"
    if role in {"building_mass","shell","structure","masonry",""} and not OPENING.search(tag):
        if re.search(r"roof|瓦面|屋盖",tag) and not re.search(r"beam|access|equipment|border|under|rafter",tag):
            return "roof"
        if re.search(r"wall|facade|墙|外立面",tag) and not re.search(r"interior|partition|site|parapet",tag):
            return "wall"
    return None


def samples(obj,kind):
    mesh=obj.data
    n=len(mesh.polygons)
    if n==0:
        return []
    area=np.empty(n,dtype=np.float32)
    normals=np.empty(n*3,dtype=np.float32)
    slots=np.empty(n,dtype=np.int32)
    mesh.polygons.foreach_get("area",area)
    mesh.polygons.foreach_get("normal",normals)
    mesh.polygons.foreach_get("material_index",slots)
    normal_to_world=np.asarray(obj.matrix_world.to_3x3().inverted_safe().transposed(),dtype=np.float32)
    world=normals.reshape(n,3)@normal_to_world.T
    length=np.linalg.norm(world,axis=1)
    nz=world[:,2]/np.maximum(length,1e-8)
    accepted=(nz>.30) if kind=="roof" else (abs(nz)<.50)
    weights=np.bincount(slots[accepted],weights=area[accepted],minlength=len(obj.material_slots))
    return [(m.material,float(weight)) for m,weight in zip(obj.material_slots,weights) if m.material and weight>.04]


def read(code):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path=LIBRARY/(code+".blend")
    with bpy.data.libraries.load(str(path),link=True) as (available,request):
        request.collections=[n for n in available.collections if n in {"Exterior_"+code,"R17_Out_"+code}]
    totals={"wall":defaultdict(float),"roof":defaultdict(float)}
    for c in request.collections:
        for obj in c.all_objects:
            if obj.type!="MESH" or obj.hide_render:
                continue
            kind=classify(obj)
            if not kind:
                continue
            for material,area in samples(obj,kind):
                if OPENING.search(material.name.lower()) or float(material.diffuse_color[3])<.80:
                    continue
                rgb=tuple(float(x) for x in material.diffuse_color[:3])
                key=(material.name,to_srgb(rgb),tuple(round(x,5) for x in rgb))
                totals[kind][key]+=area
    report={"collection":[c.name for c in request.collections],"read_scope":"linked exterior only"}
    for kind,rows in totals.items():
        report[kind]=[{"slot":k[0],"srgb":k[1],"linear_preview_rgb":k[2],"face_area_m2":round(a,3),
                       "measured_mesh_fraction":round(a/sum(rows.values()),4)}
                      for k,a in sorted(rows.items(),key=lambda row:-row[1])[:8]]
    return report


def main():
    catalog={r["code"]:r for r in json.loads(SIGNATURES.read_text("utf-8"))}
    result={}
    for value in SAMPLES:
        code=f"{value:06d}"
        row=read(code)
        row["source_table_pbr_sha256"]=catalog[code]["pbr"]
        result[code]=row
        print(code,[(k,[(q["slot"],q["srgb"],q["measured_mesh_fraction"]) for q in row[k][:2]]) for k in ("wall","roof")],flush=True)
    payload={"scope":"representative read-only signed PBR swatches, not onsite colorimetry", "samples":result}
    (HERE/"签名高模室外色谱抽样.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
