"""Sample the released R14 road context and invert the photographed wedge camera."""

import json
from pathlib import Path
from shutil import copyfile
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r13 import HERE, WORK, get, log_key, sha, visible, world_xyz, write
from verify_r14 import Roadbed, load
from road_r14 import CODE, ZONE, faces


BASE=HERE.parent/"松园湖_道路与植被样板R14.blend"
COPY=WORK/"R14收边输入副本.blend"
CAPTURE=WORK/"R14收边活动承托.npz"
REPORT=WORK/"R14收边活动承托.json"


def capture(scene):
    view=json.loads((HERE/"同机位近景/R14_复验机位.json").read_text(encoding="utf-8"))["west_R14_pbr.png"]
    camera=Vector(view["eye"])
    facing=(Vector(view["target"])-camera).to_track_quat("-Z","Y")
    ground=Roadbed(scene)
    pixels=[(x,y) for x in (12,37,60,83,100,129,625,650,675,698,724,755,788,825)
            for y in (373,384,395,405,420,432,450)]
    reports=[]
    for x,y in pixels:
        d=(facing@Vector(((x/896.-.5)*36./view["lens_mm"],(.5-y/560.)*36./view["lens_mm"]*560./896.,-1.))).normalized()
        p,_,i,_=ground.mesh.ray_cast(camera,d,120.)
        if p:
            reports.append({"pixel":[x,y],"xyz":list(p),"code":ground.codes[i],"material":ground.materials[i],
                            "r14_zone":ground.zones[i]})
    arrays={}
    sources=[]
    for obj in scene.objects:
        if not visible(obj) or CODE not in obj.data.attributes:
            continue
        ix=str(len(sources))
        p=world_xyz(obj)
        f=faces(obj.data)
        code=get(obj.data.attributes[CODE].data,"value",len(f),np.int32)
        m=get(obj.data.polygons,"material_index",len(f),np.int32)
        z=obj.data.attributes.get(ZONE)
        zones=get(z.data,"value",len(f),np.int32) if z else np.zeros(len(f),dtype=np.int32)
        arrays[ix+"_tri"]=p[f]
        arrays[ix+"_code"]=code
        arrays[ix+"_slots"]=m
        arrays[ix+"_zone"]=zones
        sources.append({"id":log_key(obj),"array":ix,"materials":[s.material.name if s.material else "" for s in obj.material_slots]})
    np.savez_compressed(CAPTURE,**arrays)
    return {"source_sha256":sha(COPY),"surfaces":sources,"west_foreground_camera":view,"road_edge_pixel_probes":reports}


if __name__=="__main__":
    if not COPY.exists():
        copyfile(BASE,COPY)
    scene=load(COPY)
    result=capture(scene)
    write(REPORT,result)
    print("R14 EDGE CAPTURE",result["source_sha256"],len(result["surfaces"]),
          [(p["pixel"],[round(x,3) for x in p["xyz"]],p["code"]) for p in result["road_edge_pixel_probes"] if p["code"] in {0,10,13}],flush=True)
