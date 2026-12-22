"""Complete the approved white model with reversible materials and planting."""

import argparse
from collections import Counter
from hashlib import sha256
import importlib
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r15 import BASE, BASE_SHA, FINAL, REVIEW, WHITE, WORK, digest, read, write
from finish_city_r15 import apply as city_material


def geometry(scene):
    shared={}
    placed={}
    for obj in scene.objects:
        if obj.type!="MESH":
            continue
        m=obj.data
        if m not in shared:
            xyz=np.empty(len(m.vertices)*3,np.float32)
            loops=np.empty(len(m.loops),np.int32)
            outlines=np.empty(len(m.polygons),np.int32)
            m.vertices.foreach_get("co",xyz)
            m.loops.foreach_get("vertex_index",loops)
            m.polygons.foreach_get("loop_total",outlines)
            bits=sha256()
            for a in (xyz,loops,outlines):
                bits.update(a.tobytes())
            shared[m]=bits.hexdigest()
        placed[obj.name]=[shared[m],np.asarray(obj.matrix_world).ravel().tolist(),bool(obj.hide_render)]
    return placed


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("--city-test",action="store_true")
    arg.add_argument("--mapped-park",action="store_true")
    opts=arg.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    geom=read(REVIEW/"白模保存件验收.json")
    indoors=read(REVIEW/"室内地表保护终验.json")
    stamp=digest(WHITE)
    assert geom["passed"] and stamp==geom["scene_sha256"]==indoors["candidate_sha256"]
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    old=geometry(scene)
    steps=[("city_material",city_material)]
    if not opts.city_test:
        modules=[("campus_roads","finish_roads_r15"),
                 ("building_material","building_finish_r15")]
        steps.extend((key,importlib.import_module(module).apply) for key,module in modules)
        from grow_campus_r15 import apply as grow
        steps.append(("campus_planting",lambda view:grow(view,park=opts.mapped_park)))
        if not opts.mapped_park:
            steps.append(("riverfront_planting",importlib.import_module("vegetation_r15").apply))
    results={}
    for name,apply_stage in steps:
        print("R15 finish",name,flush=True)
        results[name]=apply_stage(scene)
        bpy.context.view_layer.update()
    updated=geometry(scene)
    changed=[name for name,value in old.items() if updated.get(name)!=value]
    assert not changed,changed[:32]
    out=WORK/"R15市政材质试片.blend" if opts.city_test else FINAL
    scene["edition"]="R15-city-test" if opts.city_test else "R15"
    scene["照明 · 00 时段"]=0
    scene.frame_set(1)
    scene.camera=scene.objects["N01_松园湖至滨江接续"]
    bpy.ops.file.pack_all()
    assert not bpy.data.libraries
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
    data={"white_source":stamp,"R14_source":BASE_SHA,"scene_sha256":digest(out),
          "preserved_white_mesh_objects":len(old),"additional_mesh_objects":len(updated)-len(old),
          "objects":dict(Counter(o.type for o in scene.objects)),
          "packed_images":sum(bool(x.packed_file) for x in bpy.data.images),"stages":results}
    write((WORK if opts.city_test else REVIEW)/"R15精修装配记录.json",data)
    print("R15 FINISH SAVED",data["scene_sha256"],flush=True)


if __name__=="__main__":
    main()
