"""Locate which saved object owns pixels around the entrance apron."""

from pathlib import Path
import gzip
import json
import sys

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect_r05 import extract_object, read, write


blend = Path(sys.argv[-1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
scene=bpy.context.scene
scene.render.resolution_x=1360
scene.render.resolution_y=880
views=read(HERE/"入口机位.json")
queries=[
    (1,[(345,487),(391,509),(325,537),(427,556),(284,484),(455,510),(857,372),
        (273,502),(294,548),(359,564),(318,602),(354,471),(501,666)]),
    (0,[(211,581),(539,586),(855,596),(310,634),(1050,619),(975,585)]),
]
records=[]
models={}
for number,pixels in queries:
    name,loc,target,_,lens=views[number]["camera"]
    data=bpy.data.cameras.new(name+" · 取证")
    data.lens=lens
    rotation=(Vector(target)-Vector(loc)).to_track_quat("-Z","Y")
    xside=[v.x for v in data.view_frame(scene=scene)]
    yside=[v.y for v in data.view_frame(scene=scene)]
    z0=data.view_frame(scene=scene)[0].z
    for x,y in pixels:
        p=Vector((min(xside)+(max(xside)-min(xside))*x/1360,
                  max(yside)-(max(yside)-min(yside))*y/880,z0))
        ray=rotation@p.normalized()
        ok,xyz,_,face,obj,_=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector(loc),ray,distance=190.)
        if not ok:
            continue
        index=obj.data.polygons[face].material_index
        mat=obj.data.materials[index].name if index<len(obj.data.materials) and obj.data.materials[index] else ""
        item={"shot":name,"pixel":[x,y],"xyz":list(xyz),"object":obj.name,
              "component":obj.get("component_id"),"part":obj.get("part_id"),"material":mat}
        records.append(item)
        if obj.get("part_id") and obj.type=="MESH":
            component=str(obj["part_id"])[-6:]+"/"+str(obj.get("component_id"))
            models[component]=extract_object(obj)
write(HERE/"一教西阶可见对象回读.json",records)
with gzip.open(HERE/"取证暂存"/"一教西阶入镜构件.json.gz","wt",encoding="utf-8") as f:
    json.dump(models,f,ensure_ascii=False,separators=(",",":"))
for r in records:
    print(r,flush=True)
