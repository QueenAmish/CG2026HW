"""Verify material placement in both editable and packed 609 files after independent reopening."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit609 import CACHE, INDEX, SOURCE, cid, load, local, save, sha
from dining609 import APPLIED, CODE, CURTAIN_ID, apply, face_design, review


def scene_at(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def get_array(values,key,n,kind):
    a = np.empty(len(values)*n,dtype=kind)
    values.foreach_get(key,a)
    return a.tobytes()


def geometry(scene):
    result = {}
    for obj in scene.objects:
        if obj.type!="MESH" or cid(obj)==CURTAIN_ID:
            continue
        m = obj.data
        h = sha256(np.asarray(obj.matrix_world).tobytes())
        for xs,key,n,kind in ((m.vertices,"co",3,np.float32),(m.loops,"vertex_index",1,np.int32),
                (m.polygons,"loop_start",1,np.int32),(m.polygons,"loop_total",1,np.int32)):
            h.update(get_array(xs,key,n,kind))
        attrs = [obj.get(k) for k in ("component_id","part_id","entity_id","geometry_revision")]
        h.update(repr([attrs,obj.hide_render,obj.hide_viewport,sorted(g.name for g in obj.users_collection)]).encode("utf8"))
        result[obj.name] = h.hexdigest()
    return result


def effective(scene):
    return {obj.name:[((obj.material_slots[p.material_index].material.name if obj.material_slots[p.material_index].material else None)
                      if p.material_index<len(obj.material_slots) else None) for p in obj.data.polygons]
            for obj in scene.objects if obj.type=="MESH" and cid(obj)!=CURTAIN_ID}


def check(mode):
    source = SOURCE if mode=="editable" else CACHE
    scene = scene_at(source)
    original = sha(source)
    g = geometry(scene)
    before = effective(scene)
    representation,bindings,_ = face_design(scene,INDEX)
    assert representation==mode
    expected = {obj.name:{i for (_,material,name),indices in recipes if material.get(APPLIED)!=name for i in indices}
                for obj,recipes in bindings.items()}
    expected = {name:indices for name,indices in expected.items() if indices}
    result = apply(scene,CODE)
    assert result["passed"] and apply(scene,CODE)==result
    temporary = HERE/(mode+"-609复开临时保存.blend")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary),compress=True)
    temp_fingerprint = sha(temporary)
    scene = scene_at(temporary)
    after = effective(scene)
    changed = {name:{j for j,(a,b) in enumerate(zip(prev,after[name],strict=True)) if a!=b}
               for name,prev in before.items()}
    actual_changes = {name:ix for name,ix in changed.items() if ix}
    assert g==geometry(scene)
    assert actual_changes==expected,(set(actual_changes)^set(expected),
                                    [(name,len(indices),len(expected.get(name,()))) for name,indices in actual_changes.items()
                                     if indices!=expected.get(name)])
    reopened = review(scene,CODE)
    assert reopened==result and sha(source)==original
    drape = next(obj for obj in scene.objects if cid(obj)==CURTAIN_ID)
    coordinates = np.asarray([local(drape.matrix_world@v.co) for v in drape.data.vertices])
    lo,hi = coordinates.min(0),coordinates.max(0)
    assert (lo>np.asarray((1.39,13.62,13.58))).all() and (hi<np.asarray((3.7,13.72,16.06))).all()
    native_patch = next((obj for obj in scene.objects if cid(obj)=="site-local-display-patch-native-fit"),None)
    assert (native_patch and native_patch.hide_render) if mode=="editable" else native_patch is None
    surfaces = Counter()
    for row in reopened["binding_receipt"]:
        surfaces[(row["component_id"],row["recipe"])]+=row["count"]
    external_paths = sorted({node.image.filepath for m in bpy.data.materials if m.get(APPLIED)
                             for node in m.node_tree.nodes if node.type=="TEX_IMAGE" and node.image and not node.image.packed_file})
    assert not external_paths
    rec = {"passed":True,"mode":mode,"source_sha256":original,"script_sha256":sha(HERE/"dining609.py"),
           "face_index_sha256":sha(INDEX),"temporary_file_sha256":temp_fingerprint,
           "preserved_geometry_objects":len(g),"unaffected_faces":sum(map(len,before.values()))-sum(map(len,expected.values())),
           "underlying_site_patch_kept_hidden":bool(native_patch.hide_render) if native_patch else "kept excluded from packed display",
           "curtain_local_bounds_m":[lo.tolist(),hi.tolist()],"curtain_faces":len(drape.data.polygons),
           "same_recipe_face_counts":[[k,t,n] for (k,t),n in sorted(surfaces.items())],
           "external_image_dependencies":external_paths,"reopened":reopened}
    save(HERE/(mode+"-独立保存回读.json"),rec)
    temporary.unlink()
    print(mode,{k:v for k,v in reopened.items() if k!="binding_receipt"},flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--only",choices=("editable","packed"))
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.only:
        check(args.only)
        return
    check("editable")
    check("packed")
    raw = load(HERE/"editable-独立保存回读.json")
    packed = load(HERE/"packed-独立保存回读.json")
    assert raw["same_recipe_face_counts"]==packed["same_recipe_face_counts"]
    assert raw["curtain_local_bounds_m"]==packed["curtain_local_bounds_m"]
    print("609 editable and packed effective material ranges match",flush=True)


if __name__=="__main__":
    main()
