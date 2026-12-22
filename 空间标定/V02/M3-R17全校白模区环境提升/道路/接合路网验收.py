"""Bind road materials on the signed contact scene, then reopen to audit world geometry."""

import gzip
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(HERE))
import road_materials17 as finishes
import r17_extra
import routes17


PRE = ROOT / "预审"
BASE = PRE / "接合地表白模.blend"
BASE_SHA = "58153f8c3516bcdc3d2aadb20e09cccf7c676c9bfa2159469345eba553030881"
TARGET = HERE / "接合路网材质.blend"
COMPARISON = HERE / "接合路网材料原件指纹.json.gz"
READBACK = HERE / "接合路网材质保存版回读.json"
ORIGIN_TILE = "CAMPUS/TERRAIN/0/1/1"


def digest(path):
    with Path(path).open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def json_read(path):
    raw=Path(path).read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix==".gz" else raw)


def json_write(path, data):
    text=json.dumps(data,ensure_ascii=False,allow_nan=False,sort_keys=True,
                    indent=None if path.suffix==".gz" else 2)+"\n"
    if path.suffix==".gz":
        path.write_bytes(gzip.compress(text.encode("utf-8"),compresslevel=6,mtime=0))
    else:
        path.write_text(text,encoding="utf-8")


def pull(items,key,shape,dtype):
    result=np.empty(shape,dtype=dtype)
    items.foreach_get(key,result.ravel())
    return result


def array_sha(value,dtype):
    return sha256(np.ascontiguousarray(value,dtype=dtype).tobytes()).hexdigest()


def stable_id(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def geometry_fingerprint(scene):
    records={}
    for obj in sorted(scene.objects,key=lambda o:o.name):
        if obj.type!="MESH":
            continue
        data=obj.data
        verts=pull(data.vertices,"co",(len(data.vertices),3),"f4").astype("f8")
        matrix=np.asarray(obj.matrix_world,dtype="f8")
        world=verts@matrix[:3,:3].T+matrix[:3,3]
        loops=pull(data.loops,"vertex_index",len(data.loops),"i4")
        lengths=pull(data.polygons,"loop_total",len(data.polygons),"i4")
        smooth=pull(data.polygons,"use_smooth",len(data.polygons),np.bool_)
        materials=pull(data.polygons,"material_index",len(data.polygons),"i4")
        records[obj.name]={"id":stable_id(obj),"role":obj.get("environment_role"),"vertices":len(verts),
                           "faces":len(lengths),"world_vertices_sha256":array_sha(world,"<f8"),
                           "local_matrix_sha256":array_sha(matrix,"<f8"),
                           "mesh_order_sha256":array_sha(np.concatenate([lengths,loops]),"<i4"),
                           "material_index_sha256":array_sha(materials,"<i4"),"smooth_flags_sha256":array_sha(smooth,"u1"),
                           "source_slots":[mat.name if mat else None for mat in data.materials],
                           "object_slot_reference":[[slot.link,slot.material.name if slot.material else None] for slot in obj.material_slots],
                           "visible_state":[obj.hide_render,obj.hide_viewport],
                           "geometry_role":obj.get("r17_extra_surface_kind")}
    return records


def material_comparison(before,after,scene):
    mismatches=[]
    touched=[]
    for name in sorted(set(before)|set(after)):
        a,b=before.get(name),after.get(name)
        if a is None or b is None:
            mismatches.append({"object":name,"field":"object_presence"}); continue
        delta=[k for k in a if k!="object_slot_reference" and a[k]!=b[k]]
        if delta:
            mismatches.append({"object":name,"fields":delta})
        if a["object_slot_reference"]!=b["object_slot_reference"]:
            obj=scene.objects[name]
            item=json.loads(obj.get(finishes.MATERIAL_STATE,"{}"))
            allowed={row["index"]:row for row in item.get("slots",[])}
            observed={i for i,(source,final) in enumerate(zip(a["object_slot_reference"],b["object_slot_reference"],strict=True))
                      if source!=final}
            if observed!=set(allowed) or any(a["object_slot_reference"][i][1]!=allowed[i]["previous_reference"] or
                    b["object_slot_reference"][i]!=["OBJECT",allowed[i]["display"]] for i in observed):
                mismatches.append({"object":name,"field":"unregistered_slot_display_change"})
            touched.append({"id":b["id"],"name":name,"slot_count":len(observed)})
    return {"passed":not mismatches,"mesh_count":len(after),"material_objects":len(touched),
            "material_slots":sum(q["slot_count"] for q in touched),"changes":touched,"errors":mismatches}


def by_id(scene,key):
    target=[ob for ob in scene.objects if stable_id(ob)==key]
    if len(target)!=1:
        raise ValueError(f"场景组件需要唯一 ID：{key}")
    return target[0]


def landing_readback(scene):
    wall=by_id(scene,finishes.BANK_COMPONENT)
    ground=by_id(scene,"CAMPUS/TERRAIN/0/1/0")
    plan=json_read(PRE / "一教坡面与压边.json.gz")
    stamps=json.loads(wall[finishes.MATERIAL_STATE])["slots"]
    slots=[]
    for i,row in enumerate(stamps):
        source=wall.data.materials[row["index"]]
        visible=wall.material_slots[row["index"]].material
        if int(source.get("r17_bank_slot",-1))!=i or int(visible.get("r17_bank_slot",-1))!=i:
            raise ValueError(f"一教压边的源槽身份错误 {i}")
        slots.append({"slot":i,"source":source.name,"display":visible.name,"family":row["family"]})
    ground_m=ground.matrix_world.copy()
    wall_m=wall.matrix_world.copy()
    ground_inv=ground_m.inverted()
    wall_inv=wall_m.inverted()
    rows=[]
    for point in plan["wall_supports"]:
        xy=point["xy"]
        base,_=routes17.cast_surface(ground,ground_m,ground_inv,xy,point["soil"]+1.)
        surface,_=routes17.cast_surface(wall,wall_m,wall_inv,xy,point["cap_at_xy"]+1.)
        rows.append({"xy":xy,"ground_height_m":base,"exterior_top_m":surface,
                     "geometry_passed":base is not None and surface is not None and
                     abs(base-point["soil"])<.002 and abs(surface-point["cap_at_xy"])<.009})
    return {"passed":len(slots)==6 and all(q["geometry_passed"] for q in rows),"material_slots":slots,
            "geometry_controls":len(rows),"failures":[q for q in rows if not q["geometry_passed"]]}


def validate_display_release():
    stamp=json_read(PRE / "分区放行.json")
    if stamp.get("status")!="display_work" or not stamp.get("roads"):
        raise ValueError("分区放行记录尚未进入道路显示工序")
    if digest(BASE)!=BASE_SHA or Path(bpy.data.filepath).resolve()!=BASE.resolve():
        raise ValueError("预审接合场景指纹不符")


def build(scene):
    validate_display_release()
    scene.view_layers[0].update()
    before=geometry_fingerprint(scene)
    origin=by_id(scene,ORIGIN_TILE)
    assert float(origin.matrix_world.translation.y)==128.
    assigned=finishes.assign(scene)
    verify=finishes.review(scene)
    after=geometry_fingerprint(scene)
    diff=material_comparison(before,after,scene)
    json_write(COMPARISON,{"source_sha256":BASE_SHA,"source_scene":str(BASE.name),"data":before,
                           "assignment":assigned,"source_world_origin":list(origin.matrix_world.translation)})
    if not verify["passed"] or not diff["passed"]:
        json_write(READBACK,{"passed":False,"phase":"assignment","materials":verify,"changes":diff})
        raise RuntimeError("材质装配与源几何或材质原槽不符")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True)
    print("r17_roads_materials",assigned["objects"],assigned["bound_slots"],len(after),flush=True)


def reopen(scene):
    if Path(bpy.data.filepath).resolve()!=TARGET.resolve():
        raise ValueError("打开接合路网材质保存件以重开复验")
    scene.view_layers[0].update()
    assembly=json_read(COMPARISON)
    after=geometry_fingerprint(scene)
    compared=material_comparison(assembly["data"],after,scene)
    material=finishes.review(scene)
    ordinary=routes17.review_geometry(scene)
    extra=r17_extra.review_geometry(scene)
    teaching=landing_readback(scene)
    tile=by_id(scene,ORIGIN_TILE)
    tile_record=after[tile.name]
    world_reference=assembly["data"][tile.name]["world_vertices_sha256"]
    origin={"passed":tile_record["world_vertices_sha256"]==world_reference,
            "object_id":ORIGIN_TILE,"matrix_origin_m":list(tile.matrix_world.translation),
            "world_vertices_sha256":tile_record["world_vertices_sha256"]}
    passed=all(row["passed"] for row in (compared,material,ordinary,extra,teaching,origin))
    json_write(READBACK,{"passed":passed,"file":TARGET.name,"output_sha256":digest(TARGET),
                         "source_sha256":assembly["source_sha256"],"material_assignment":assembly["assignment"],
                         "materials":material,"geometry_comparison":compared,"adjusted_tile_world":origin,
                         "base_pavement_and_bridges":ordinary,"extra_road_and_shore":extra,"first_teaching_west":teaching,
                         "external_libraries":[lib.filepath for lib in bpy.data.libraries]})
    if not passed:
        raise RuntimeError("重开后的接合路网材质复核失败")
    print("r17_roads_reopened",material["objects"],material["bound_slots"],compared["mesh_count"],flush=True)


if __name__=="__main__":
    [phase]=sys.argv[sys.argv.index("--")+1:]
    {"build":build,"reopen":reopen}[phase](bpy.context.scene)
