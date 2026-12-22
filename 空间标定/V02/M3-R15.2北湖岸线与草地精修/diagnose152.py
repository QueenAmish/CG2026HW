"""Identify visible surfaces at turf review pixels and lake-axis occluders."""
from pathlib import Path
import sys
from collections import Counter

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import DATA, EXTENT, OUT, WORK, read, write


def ray(scene,cam,u,v):
    frame=cam.data.view_frame(scene=scene)
    lo=np.min(frame,axis=0);hi=np.max(frame,axis=0)
    local=Vector((lo[0]+u*(hi[0]-lo[0]),hi[1]-v*(hi[1]-lo[1]),lo[2]))
    direction=(cam.matrix_world.to_3x3()@local).normalized()
    yes,xyz,norm,ix,obj,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),cam.matrix_world.translation,direction,distance=2500.)
    if not yes: return None
    mat=None
    if 0<=ix<len(obj.data.polygons):
        slot=obj.data.polygons[ix].material_index
        if slot<len(obj.material_slots) and obj.material_slots[slot].material:mat=obj.material_slots[slot].material.name
    return {"object":obj.name,"cid":obj.get("component_id"),"face":ix,"mat":mat,"xyz":[round(float(v),4) for v in xyz]}


def run():
    bpy.ops.wm.open_mainfile(filepath=str(OUT),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    samples={}
    for ident in ("F01","F03","F04","N04"):
        cam=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(ident+"_"))
        scene.camera=cam
        scene.render.resolution_x=1000
        scene.render.resolution_y=667 if ident=="F01" else 625
        scene.frame_set(1);bpy.context.view_layer.update()
        if ident=="F01":
            probes=[(x/1000,y/667) for x in [435,450,463,478,492,509,530,552,563] for y in [226,242,252,272]]
        else:
            probes=[(x,y) for x in (.17,.48,.76) for y in (.36,.58,.83)]
        samples[ident]=[{"uv":[u,v],"hit":ray(scene,cam,u,v)} for u,v in probes]
    print([(k,v) for k,v in zip(["total","diffuse","glossy","transmission","volume"],
          [getattr(scene.cycles,key) for key in ("max_bounces","diffuse_bounces","glossy_bounces","transmission_bounces","volume_bounces")])])
    print("ground",[(r["uv"],(r["hit"]["cid"],r["hit"]["mat"],r["hit"]["xyz"]) if r["hit"] else None) for r in samples["F03"]])
    write(WORK/"试审机位射线.json",samples)


if __name__=="__main__":
    run()
