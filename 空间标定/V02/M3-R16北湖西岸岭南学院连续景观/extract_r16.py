"""Read the saved arrangement for the path, site, lens and planting passes."""
from pathlib import Path
from collections import Counter
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import WHITE,REVIEW,WORK,BUILD,ROOT,read,write,digest
import building_r16
from road_r16 import key, object_xyz, triangle_indices, attr_array


def surface_key(o):
    k=key(o)
    if not k or o.type!="MESH" or o.hide_render or not o.data.polygons: return False
    if not building_r16.in_local_extent(o):return False
    return (k in building_r16.GROUND_IDS or o.data.attributes.get("source_surface_code") is not None
            or k.startswith(("R16/ROAD/","R16/ENTRY038/","R16/BUILDING/000011/ENTRY/SUPPORT-"))
            or k in ("R16/FOUNTAIN/APRON","R15/CONTEXT/NORTH-LAKE","R152/SHORE/CAP","R152/SHORE/MORTAR"))


def read_surfaces(scene,name,source=WHITE):
    records=[]; stored={}
    for o in scene.objects:
        if not surface_key(o): continue
        k=key(o)
        v=object_xyz(o);f,parents=triangle_indices(o)
        tri=v[f]
        a=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
        keep=(a>5.e-10)
        if k in building_r16.GROUND_IDS or k.endswith("APRON") or k.endswith("NATIVE"):
            keep=np.abs(a)>5.e-10
        keep&=(tri[:,:,0].min(1)<174)&(tri[:,:,0].max(1)>-55)&(tri[:,:,1].min(1)<523)&(tri[:,:,1].max(1)>310)
        if not keep.any():continue
        token=f"a{len(records):02d}"
        parent=parents[keep]
        stored[token]=tri[keep]
        stored[token+"_face"]=parent
        for field,label in [("source_surface_code","code"),("r16_entry_walk_surface","walk"),("r16_room_subgrade","lower")]:
            if field in o.data.attributes:
                stored[token+"_"+label]=attr_array(o.data,field)[parent]
        slot=np.empty(len(o.data.polygons),np.int32);o.data.polygons.foreach_get("material_index",slot)
        stored[token+"_m"]=slot[parent]
        records.append({"k":k,"token":token,"name":o.name,"count":len(parent),"part":o.get("part_id"),
                        "slots":[s.material.name if s.material else "" for s in o.material_slots]})
    write(WORK/(name+"索引.json"),{"surfaces":records,"source":digest(source)})
    np.savez_compressed(WORK/(name+".npz"),**stored)
    return records


def run():
    source=WORK/"白模修前.blend" if "--before" in sys.argv else WHITE
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    current=read_surfaces(scene,"同坐标支承",source)
    reg=read(BUILD/"完模输入验签.json")
    models=building_r16.index_buildings(scene,reg)
    roles={}
    for code,m in models.items():
        roles[code]=[{"id":k,"role":o.get("role"),"room":o.get("room_id"),
          "visible":not o.hide_render,"bounds":[list(np.min(q,axis=0)),list(np.max(q,axis=0))]}
          for k,o in m.items() if o.type=="MESH" and (q:=[list(o.matrix_world@Vector(v)) for v in o.bound_box])]
    write(WORK/"四栋构件范围.json",roles)
    old=[]
    for o in scene.objects:
        if o.hide_render or o.type!="EMPTY" or not o.get("component_id"): continue
        x,y,z=o.matrix_world.translation
        if -55.<x<178. and 313.<y<529.:
            old.append([o["component_id"],x,y,z,o.get("display_height_m"),o.get("dbh_m")])
    write(WORK/"旧树和标记.json",old)
    print("Read active ground",len(current),"parts",list(roles),"prior tree bounds",len(old))


if __name__=="__main__": run()
