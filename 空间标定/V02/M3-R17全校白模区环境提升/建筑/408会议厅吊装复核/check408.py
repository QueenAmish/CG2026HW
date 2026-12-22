"""Verify geometry, five legacy lamps, local finishes and the exact saved camera."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"原灯名复核")]
from inspect408 import CODE,PACKED,SOURCE,Saved,camera,load,pixel_rays,sha
import hall408_mounts as hall
import recovered_lights17 as legacy

TEMP=HERE/"000284-124局部复开.blend"


def signature(scene,slots=False):
    digest=sha256()
    count=0
    for obj in sorted(scene.objects,key=lambda o:o.name):
        if obj.type!="MESH" or obj.get(hall.PATCH) or obj.get(legacy.MARK):
            continue
        count+=1
        metadata=[obj.name,obj.get("component_id"),obj.get("part_id"),obj.get("geometry_revision"),
                  obj.hide_render,sorted(c.name for c in obj.users_collection)]
        if slots:
            metadata.append([s.material.name if s.material else None for s in obj.material_slots])
        digest.update(repr(metadata).encode("utf-8"))
        digest.update(np.asarray(obj.matrix_world).tobytes())
        fields=[(obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
                (obj.data.polygons,"loop_start",1,np.int32)]
        if slots:
            fields.append((obj.data.polygons,"material_index",1,np.int32))
        for collection,attr,n,dtype in fields:
            data=np.empty(len(collection)*n,dtype=dtype)
            collection.foreach_get(attr,data)
            digest.update(data.tobytes())
    return count,digest.hexdigest()


def legacy_status(scene):
    scene[legacy.indoor17.CAMERA_SWITCH]=0
    first=legacy.apply(scene,CODE)
    assert first["passed"] and first["areas"]==5
    scene[legacy.CLOCK]=2
    scene["照明 · 000284 原灯使用"]=1
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    result=legacy.review(scene,CODE)
    assert result["passed"] and result["areas"]==5
    assert abs(sum(r["current_watts"] for r in result["registrations"])-410.)<.003
    return result


def mark_ray(survey,eye):
    old=json.loads((HERE/"原黑带颜色与实网命中.json").read_text(encoding="utf-8-sig"))
    new={tuple(r["pixel"]):r["hit"] for r in pixel_rays(survey,eye,original=False)}
    found=[]
    for record in old["dark_samples"]:
        hit=new[tuple(record["pixel"])]
        found.append({**record,"updated_hit":hit})
    counts=Counter(r["updated_hit"]["component"] if r["updated_hit"] else "sky" for r in found)
    escaping=[r for r in found if not r["updated_hit"] or r["updated_hit"]["point_m"][2]>22.30]
    return {"old_dark_samples":len(found),"new_first_hit_counts":dict(counts),"continued_above_room":escaping,"rays":found}


def examine(path,save):
    source=sha(path)
    scene=load(path)
    signed=signature(scene,slots=True)
    geom=signature(scene)
    if not save:
        paints=hall.apply_finishes(scene,CODE)
        assert paints["passed"] and not hall.group_for(scene).objects
        assert hall.review(scene)["material_faces"]==paints["material_faces"] and signature(scene)==geom
        assert hall.restore(scene)["passed"] and signature(scene,slots=True)==signed
    # The two halves can be attached before or after the already published optical supplement.
    if save:
        before=legacy_status(scene)
    else:
        before=None
    patch=hall.apply(scene,finishes=False)
    assert patch["passed"],patch["errors"]
    assert len(patch["hangers"])==35 and len(patch["soffit_returns"])==2 and not patch["material_faces"]
    assert signature(scene,slots=True)==signed
    calibrated=hall.apply(scene,finishes=True)
    assert calibrated["passed"] and signature(scene)==geom,calibrated["errors"]
    assert calibrated["material_faces"]["fabric"]>1000 and calibrated["material_faces"]["panel"]>40
    assert hall.apply(scene)==calibrated
    optical=legacy_status(scene)
    assert [p["source_face"] for p in optical["registrations"][0]["source_checks"]]==list(hall.LAMPS)
    if before:
        assert optical["registrations"][0]["current_watts"]==before["registrations"][0]["current_watts"]
    results=None
    stamp=None
    if save:
        view=camera(scene)
        results=mark_ray(Saved(scene),view)
        print("408 original black-band sample",results["new_first_hit_counts"],"remaining above room",len(results["continued_above_room"]),flush=True)
        assert len(results["continued_above_room"])==0,results["continued_above_room"]
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(TEMP),compress=True)
        stamp=sha(TEMP)
        scene=load(TEMP)
        assert signature(scene)==geom
        reopened=hall.review(scene)
        assert reopened["passed"] and reopened["material_faces"]==calibrated["material_faces"]
        assert legacy.review(scene,CODE)["areas"]==5
        assert mark_ray(Saved(scene),scene.camera)==results
    assert hall.restore(scene)["passed"] and signature(scene,slots=True)==signed
    assert sha(path)==source
    return {"passed":True,"input_source_sha256":source,"original_meshes":signed[0],"original_exact_slots_sha256":signed[1],
            "unchanged_positions_and_face_order_sha256":geom[1],"fixture_hardware":calibrated,"optical_review":optical,
            "zone_preview_ray_tests":results,"local_saved_and_reopened_sha256":stamp,"restored_original_slots":True}


def linked_assembly():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    names=("R17_Out_000284","R17_In_000284")
    with bpy.data.libraries.load(str(PACKED),link=True) as (available,needed):
        assert set(names)<=set(available.collections)
        needed.collections=list(names)
    for c in needed.collections:
        scene.collection.children.link(c)
    bpy.context.view_layer.update()
    assert all(c.library for c in needed.collections)
    base=signature(scene,slots=True)
    refused=hall.apply_finishes(scene,CODE)
    assert refused["finish_input"]=="local_editable_required" and hall.group_for(scene) is None
    on=hall.apply(scene,CODE,finishes=False)
    actual=legacy_status(scene)
    assert on["passed"] and len(on["hangers"])==35 and len(on["soffit_returns"])==2 and actual["areas"]==5
    assert signature(scene,slots=True)==base
    temp=HERE/"000284-124链接复开临时.blend"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(temp),compress=True)
    fingerprint=sha(temp)
    scene=load(temp)
    assert all(bpy.data.collections.get(n).library for n in names)
    assert hall.review(scene)["passed"] and legacy.review(scene,CODE)["areas"]==5
    assert hall.restore(scene)["passed"] and signature(scene,slots=True)==base
    temp.unlink()
    return {"passed":True,"source_groups_linked":names,"original_mesh_count":base[0],
            "original_material_binding_sha256":base[1],"geometry_reopened_sha256":fingerprint,
            "optional_finishes_require_local_derivative":True,"groups_restored":True,"legacy_light_count":actual["areas"]}


def main():
    packed=examine(PACKED,True)
    raw=examine(SOURCE,False)
    assert packed["fixture_hardware"]["material_faces"]==raw["fixture_hardware"]["material_faces"]
    linked=linked_assembly()
    report={"passed":True,"packed":packed,"editable":raw,"linked":linked,"entry_sha256":sha(HERE/"hall408_mounts.py"),
            "original_optical_overlay_sha256":sha(legacy.HERE/"recovered_lights17.py")}
    (HERE/"实体吊装与原灯兼容复验.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("408 lights",packed["optical_review"]["areas"],"hangars",len(packed["fixture_hardware"]["hangers"]),
          "faces",packed["fixture_hardware"]["material_faces"],flush=True)


if __name__=="__main__":
    main()
