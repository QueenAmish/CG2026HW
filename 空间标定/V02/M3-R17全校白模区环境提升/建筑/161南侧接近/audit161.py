"""Read the signed south approach, threshold repairs, façade materials and reception rays."""

from collections import Counter
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

HERE = Path(__file__).resolve().parent
R17 = HERE.parents[1]
sys.path.insert(0,str(R17/"建筑/活动中心湖侧"))
from audit301 import cid, load, material_state, save, sha, source_name

CODE = "000283"
SOURCE = R17/"实景精修/建筑/材质库/000283.blend"
STATION = R17/"工作/精修/站位初样"
PROTECTED = {"L1-S-PORCH-DECK","161-SOUTH-PORCH-APRON","R171/161/SOUTH/TERRACE-RETURN","R171/161/SOUTH/FLUSH-STONE"}
ENTRANCE = (-2.,2.)


def rounded(vec):
    return [round(float(v),6) for v in vec]


def obj_bounds(obj):
    points = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
    return [rounded([f(p[i] for p in points) for i in range(3)]) for f in (min,max)]


def near_south(obj):
    lo,hi = obj_bounds(obj)
    return lo[0]<=679. and hi[0]>=634. and lo[1]<=335. and hi[1]>=308. and lo[2]<=18.2


def inspect(scene):
    report, mats = {},{}
    for obj in scene.objects:
        if obj.type!="MESH" or not near_south(obj):
            continue
        key = cid(obj)
        if key not in PROTECTED and not re.search(r"entry|s-porch|south|s-main|central-facade|core-sill|corridor|notice|lobby|desk|light",key,re.I):
            continue
        slots = Counter(p.material_index for p in obj.data.polygons)
        results = []
        for i,slot in enumerate(obj.material_slots):
            mat = slot.material
            if not (mat and slots[i]):
                continue
            mats.setdefault(mat.name,material_state(mat))
            results.append({"slot":i,"faces":slots[i],"material":mat.name,"source":source_name(mat)})
        report[key] = {"object":obj.name,"role":obj.get("role"),"room":obj.get("room_id"),"bounds":obj_bounds(obj),
                       "bindings":results,"hidden_render":obj.hide_render,"collection":[a.name for a in obj.users_collection]}
    return report,mats


def rays(scene,key,stamp):
    row = load(STATION/f"{key}_{stamp}.json")
    m = Matrix(row["projection"])
    f = 36./row["lens"]
    grid = [(x,y) for x in (.06,.17,.24,.38,.45,.5,.54,.60,.73,.84,.94)
            for y in (.12,.27,.42,.51,.58,.66,.73,.79,.86,.93)]
    out = []
    deps = bpy.context.evaluated_depsgraph_get()
    for x,y in grid:
        direction = (m.to_3x3() @ Vector(((x-.5)*f,(.5-y)*f*.625,-1.))).normalized()
        at = m.translation.copy()
        names = []
        for _ in range(6):
            hit,p,n,face,obj,_ = scene.ray_cast(deps,at,direction,distance=140.)
            if not hit or face<0 or obj.type!="MESH" or face>=len(obj.data.polygons):
                break
            at = p+direction*.0025
            if obj.hide_render:
                continue
            i = obj.data.polygons[face].material_index
            material = obj.material_slots[i].material if i<len(obj.material_slots) else None
            base = source_name(material) if material else None
            names.append({"component_id":cid(obj),"world":rounded(p),"normal":rounded(n),"face":face,
                          "room":obj.get("room_id"),"source":base,"material":material.name if material else None})
            if not (base and "glass" in base.casefold()):
                break
        if names:
            out.append({"screen":[x,y],"sight":names})
    return out


def local_fixture(scene):
    obj = next(o for o in scene.objects if cid(o)=="L1-S-INFORMATION-DESK-AND-SEATING")
    ceiling = []
    for p in obj.data.polygons:
        face = obj.matrix_world@p.center
        n = obj.matrix_world.to_3x3()@p.normal
        if not 14.10<face.z<14.22 or n.z>-.92 or p.area<.10:
            continue
        material = obj.material_slots[p.material_index].material
        ceiling.append({"face_id":p.index,"center_world_m":rounded(face),"normal":rounded(n),
                        "area_m2":round(p.area,6),"material":material.name,
                        "points_world_m":[rounded(obj.matrix_world@obj.data.vertices[i].co) for i in p.vertices]})
    nearby = []
    register = load(R17/"建筑/室内照明/灯位/000283.json")
    for row in register["lights"]:
        x,y,z = row["source_center_m"]
        if 621.<x<690. and y<342. and z<15.:
            nearby.append(row)
    return {"mounted_entrance_fittings":ceiling,"existing_scheduled_corridor_lights":nearby}


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    data,mats = inspect(scene)
    positions = {key:rays(scene,key,stamp) for key,stamp in (("D06","廊下校色"),("D09","二次接边"))}
    save(HERE/"南廊实网与材质首击.json",{"source_sha256":sha(SOURCE),"nearby_components":data,"materials":mats,
         "saved_rays":positions,"lights":local_fixture(scene)})
    print("161 south slots",len(data),len(mats),len(positions["D06"]),len(positions["D09"]),flush=True)


if __name__=="__main__":
    main()
