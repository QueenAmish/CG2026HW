"""Read one existing signed building without creating fixtures or writing the library."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

import bpy

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
CODES = ("000074","000098","000102","000137","000272","000284")
TOKENS = re.compile(r"lamp|light|fluoresc|chandel|pendant|lumina|bulb|led[-_]|sconce|灯|镇流|光源|照明|troffer",re.I)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def signed_source(code):
    return STAGE/"实景精修/建筑/材质库"/(code+".blend")


def exported_cache(code):
    return STAGE/"实景精修/装配/实网格"/(code+".blend")


def source_material(material):
    props = ("r17_source_surface","r17_finish_review_source","r17_appearance_source_name")
    for key in props:
        value = material.get(key)
        if isinstance(value,bpy.types.Material):
            return value.name
        if isinstance(value,str) and value:
            return value
    return material.name


def native_reports(scene,code):
    sources = {}
    objects = []
    for obj in scene.objects:
        component = str(obj.get("component_id") or obj.get("feature_id") or obj.name)
        label = " ".join([component,obj.name,str(obj.get("title","")),str(obj.get("role",""))])
        if obj.type=="LIGHT":
            sources[component] = {"type":obj.data.type,"origin_m":list(obj.matrix_world.translation),"watts":obj.data.energy,
                                  "hidden":obj.hide_render}
            continue
        if obj.type!="MESH":
            continue
        name_hits = [source_material(slot.material) for slot in obj.material_slots if slot.material and TOKENS.search(source_material(slot.material))]
        if not (TOKENS.search(label) or name_hits):
            continue
        counts = Counter(p.material_index for p in obj.data.polygons)
        active = {i:source_material(slot.material) for i,slot in enumerate(obj.material_slots) if slot.material}
        mounted = []
        matrix = obj.matrix_world
        normal_transform = matrix.inverted_safe().to_3x3().transposed()
        for face in obj.data.polygons:
            normal = (normal_transform@face.normal).normalized()
            if normal.z>-.65 or face.area<.001:
                continue
            p = matrix@face.center
            mounted.append({"face":face.index,"area_m2":round(face.area,7),"z_m":round(p.z,6),
                            "world_center_m":[round(v,6) for v in p],"material":active.get(face.material_index)})
        detail = {"metadata":{key:obj.get(key) for key in ("component_id","role","room_id","level","evidence_state","source_ids_json")},
                  "name":obj.name,"source":component,"lens_material_words":name_hits,
                  "groups":[g.name for g in obj.users_collection],"is_hidden":obj.hide_render,
                  "used_materials":{n:counts[i] for i,n in active.items()},"downward_faces":mounted}
        objects.append(detail)
    native = sorted(objects,key=lambda row:row["source"])
    return {"code":code,"mesh_candidates":native,"signed_light_objects":sources,"number_of_scene_objects":len(scene.objects)}


def audit(code):
    source = signed_source(code)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    out = native_reports(scene,code)
    previous = read(STAGE/"建筑/室内照明/灯位"/(code+".json"))
    out.update(source_sha256=digest(source),previous_lighting_count=len(previous["lights"]),previous_title=previous["building"],
               automatic_prior_candidate_meshes=previous["recorded_meshes"],previous_omissions=previous["omissions"])
    write(HERE/(code+"-原始实灯扫描.json"),out)
    print(code,len(out["mesh_candidates"]),len(out["signed_light_objects"]),flush=True)


if __name__=="__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    if len(args)!=1 or args[0] not in CODES:
        raise SystemExit("Supply exactly one of the six currently unregistered part IDs")
    audit(args[0])
