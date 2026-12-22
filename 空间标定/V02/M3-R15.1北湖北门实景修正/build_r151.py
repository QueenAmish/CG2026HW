"""Assemble the approved display patch on a separately saved copy of R15."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r151 import ART, BASE, BASE_SHA, CHECK, OUT, R15, digest, put_path, write

put_path(R15)
from compose_finish_r15 import geometry

from surface_r151 import materials
from vegetation_r151 import apply

OLD_PLANTING="R15/GREEN/CAMPUS/"
NATIVE_ROOM_STAMP="R15-original-mesh-fingerprint"


def protected_geometry(scene):
    data=geometry(scene)
    return {name:value for name,value in data.items() if not str(scene.objects[name].get("component_id","")).startswith(OLD_PLANTING)}


def mesh_fingerprint(rows):
    frozen=json.dumps(rows,sort_keys=True,separators=(",",":"),allow_nan=False)
    return sha256(frozen.encode("utf-8")).hexdigest()


def main():
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    before=protected_geometry(scene)
    signature=mesh_fingerprint(before)
    added_materials=materials(scene)
    print("Surface scope",len(added_materials), flush=True)
    new=apply(scene)
    bpy.context.view_layer.update()
    after={name:row for name,row in protected_geometry(scene).items() if name in before}
    assert before==after
    assert digest(BASE)==BASE_SHA
    scene["edition"]="R15.1"
    scene["r151_r15_source_sha256"]=BASE_SHA
    scene["r151_r15_protected_signature"]=signature
    scene["r151_mask_sha256"]=digest(ART/"场地表面PBR分区.png")
    scene["r151_tree_count"]=len(new["trees"])
    scene["r151_tree_registration"]="aerial crown group and optional CHM height cue. Root placement and final radii inferred."
    scene["r151_surface_registration"]="aggregate apron, shared grass hue, garden soil and finished stone"
    scene["照明 · 00 时段"]=0
    scene.camera=scene.objects["N01_松园湖至滨江接续"]
    scene.frame_set(1)
    bpy.ops.file.pack_all()
    assert not bpy.data.libraries
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True,relative_remap=False)
    result={"scene_sha256":digest(OUT),"r15_source_sha256":BASE_SHA,"protected_mesh_count":len(before),
            "protected_world_geometry_sha256":signature,
            "packed_images":sum(bool(i.packed_file) for i in bpy.data.images),
            "added_tree_count":len(new["trees"]),"new_tree_zones":dict(Counter(t["zone"] for t in new["trees"])),
            "ground_slot_overrides":added_materials,"landscape":new}
    write(CHECK/"R15.1装配记录.json",result)
    print("R151 saved",result["added_tree_count"],result["new_tree_zones"],result["scene_sha256"],flush=True)


if __name__=="__main__":
    main()
