"""Read the fixture transfer and protect unrelated signed geometry before aggregation."""

from hashlib import sha256
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from probe348near import CODE,LAMP,PREFIX,ROOT,SOURCE,UP,by_id,coords,load,optical_blocks,sha,visible_hit
import west_near348 as near
from rebind348near import patch_plan

sys.path.insert(0,str(ROOT/"建筑/室内照明"))
import indoor17

OLD_LAMPS=ROOT/"建筑/室内照明/灯位/000291.json"
PACKED_LAMPS=ROOT/"实景精修/装配/室内照明/灯位/000291.json"
ARCHIVED_LAMPS=ROOT/"工作/精修/一教西廊原核/装配/室内照明/灯位/000291.json"


def signature(scene, protect=True):
    digest=sha256();count=0
    for obj in sorted(scene.objects,key=lambda v:v.name):
        key=str(obj.get("component_id") or "")
        if obj.type!="MESH" or obj.get(near.MARK):
            continue
        if protect and (key==LAMP or key.startswith((PREFIX+"panel/",PREFIX+"relief/",PREFIX+"rail/"))):
            continue
        m=obj.data
        content=[obj.name,key,obj.get("part_id"),obj.hide_render,sorted(c.name for c in obj.users_collection)]
        if not protect:
            content.append([(s.link,s.material.name if s.material else None) for s in obj.material_slots])
        digest.update(repr(content).encode("utf-8"))
        digest.update(np.asarray(obj.matrix_world).tobytes())
        for part,name,n,fmt in ((m.vertices,"co",3,np.float32),(m.loops,"vertex_index",1,np.int32),(m.polygons,"loop_start",1,np.int32)):
            values=np.empty(len(part)*n,dtype=fmt)
            part.foreach_get(name,values)
            digest.update(values.tobytes())
        count+=1
    return count,digest.hexdigest()


def width(points,axis):
    samples=[Vector(v).dot(axis) for v in points]
    return max(samples)-min(samples)


def transfer(scene,result):
    src=ARCHIVED_LAMPS
    plan=json.loads(src.read_text(encoding="utf-8"))
    rooms=[r for r in plan["lights"] if r["component"]==LAMP]
    if [r["source_face"] for r in rooms]!=list(near.OPTICAL):
        raise ValueError("The exact four published west porch sources were not found")
    index=by_id(scene)
    islands=optical_blocks(index[LAMP])
    changes=[]
    for old,current,support in zip(rooms,islands,result["lamp_supports"],strict=True):
        i=str(old["source_face"])
        p=result["old_optical_faces"][i]
        q=result["new_optical_faces"][i]
        assert len(p["vertices_world_m"])==len(q["vertices_world_m"]) and p["native_face"]==q["native_face"]
        axis=Vector(old["axis"])
        cross=UP.cross(axis)
        size=[]
        for n,edge in enumerate((axis,cross)):
            size.append(round(old["size_m"][n]*width(q["vertices_world_m"],edge)/width(p["vertices_world_m"],edge),6))
        center=Vector(q["center_world_m"])
        origin=center-UP*.028
        below=visible_hit(scene,origin,-UP,distance=5.5)
        assert below and origin.z-below["world"][2]>1.9
        installed=support["support"][0]
        new={**old,"source_face":q["native_face"],"source_center_m":coords(center),"face_center_m":coords(center),
             "source_surface_normal":q["normal_world"],"origin_m":coords(origin),"size_m":size,
             "support_below":{"object":below["id"],"z_m":below["world"][2],"normal":below["normal"],"role":"floor"},
             "structure_above":{"object":installed["id"],"z_m":installed["world"][2],"normal":installed["normal"],"role":"floor"},
             "height_to_first_surface_m":round(origin.z-below["world"][2],6),
             "source_evidence":"photo_estimated", "fixture_binding":"lens_face"}
        changes.append({"id":old["id"],"previous_native_face":p,"new_native_face":q,"layout":support["evidence"],
                        "old_housing_bounds_local_m":support["old_bounds"],"new_housing_bounds_local_m":current["bounds"],
                        "five_saved_fixing_points":support["support"],"new_registered_row":new})
    original_evidence=json.loads((HERE/"原照像素与西廊保存实件.json").read_text(encoding="utf-8"))
    assert plan["source_sha256"]==original_evidence["signed_source_sha256"]
    out={"code":CODE,"replace_only_ids":[r["id"] for r in changes],"old_plan_sha256":sha(src),
         "source_before_near_variant_sha256":plan["source_sha256"],"resolved_fixture_count":4,
         "explicit_rebind_required_for_new_face_geometry":True,"matches":changes}
    (HERE/"西檐四条灯面重绑.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return out


def main():
    source_sha=sha(SOURCE)
    scene=load()
    if near.group_for(scene):
        raise ValueError("The current editable library already includes the near-view variant. Use check_installed348.py for it.")
    assert near.old.review(scene,CODE)["passed"]
    pristine=signature(scene,False)
    area=signature(scene)
    current=json.loads((PACKED_LAMPS if PACKED_LAMPS.exists() else OLD_LAMPS).read_text(encoding="utf-8"))
    original_index=indoor17.component_index(scene,[CODE])[CODE]
    initially_matched={item["id"] for item in current["lights"] if indoor17.match_anchor(original_index,item)}
    result=near.apply(scene,CODE)
    if not result["passed"]:
        raise ValueError(json.dumps(result["errors"],ensure_ascii=False))
    assert len(result["openings"])==12 and near.apply(scene,CODE)==result
    assert signature(scene)==area and near.old.review(scene,CODE)["passed"]
    rows=transfer(scene,result)
    corrected=patch_plan(current)
    active=indoor17.component_index(scene,[CODE])[CODE]
    matched={item["id"] for item in corrected["lights"] if indoor17.match_anchor(active,item)}
    assert matched==initially_matched and set(rows["replace_only_ids"])<=matched
    assert all(a==b or a["id"] in rows["replace_only_ids"] for a,b in zip(current["lights"],corrected["lights"],strict=True))
    assert near.restore(scene,CODE)["passed"] and signature(scene,False)==pristine and sha(SOURCE)==source_sha
    record={"code":CODE,"passed":True,"sealed_source_sha256":source_sha,"entry_sha256":sha(HERE/"west_near348.py"),
            "protected_meshes":area[0],"protected_mesh_sha256":area[1],"reversible_source_sha256":pristine[1],
            "signed_original_openings_and_stair_paths_untouched":True,"readback":result,
            "rebound_optics":rows["resolved_fixture_count"],"runtime_inherited_plan_matches_before_and_after":len(matched),
            "runtime_plan_total":len(current["lights"]),"wrote_full_scene":False}
    (HERE/"西廊近看实体与撤销回读.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("348 near",record["protected_meshes"],"preserved; openings",len(result["openings"]),
          "related old slots",result["retuned_slots"],"explicit rebind",record["rebound_optics"],flush=True)


if __name__=="__main__":main()
