"""Read both ends of the thin footing zone and the editable source controls."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_under348 import Audit, EDITABLE, FRAME, HERE, append_scene, local, roundvec, world

TILES={"CAMPUS/TERRAIN/0/0/0","CAMPUS/TERRAIN/0/1/0"}
NAMES=("L2_west_portico_bearing_slab","west_open_rectangular_portico_colonnade","west_gate_stone_risers_and_bearing_landing",
       "west_shallow_portico_deep_footing_deck","L1_west_portico_bearing_slab","inboard_foundation_wall_band")
DOWN=Vector((0,0,-1))
COMPONENT="R171/000291/WEST-PORTICO/SOUTH-PLINTH-BEARING"
TOP=17.538
BED=.072
START=-13.40
STOP=-7.795


def ground_bvh(ground):
    result=[]
    for tile in ground:
        key=tile.get("component_id") or tile.get("feature_id")
        if key in TILES:
            verts=[tile.matrix_world@v.co for v in tile.data.vertices]
            faces=[tuple(f.vertices) for f in tile.data.polygons]
            result.append((tile,key,verts,BVHTree.FromPolygons(verts,faces)))
    assert len(result)==len(TILES)
    return result


def read_ground(terrain,s,u):
    highest=None
    for tile,key,vertices,tree in terrain:
        p,n,i,_=tree.ray_cast(world(s,u,20.),DOWN,7.)
        if p is not None and (highest is None or p.z>highest["z"]):
            highest={"z":round(p.z,6),"normal":roundvec(n),"face":i,"tile":key,
                     "triangle":[roundvec(local(vertices[j])) for j in tile.data.polygons[i].vertices]}
    return highest


def editable_boxes():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    with bpy.data.libraries.load(str(EDITABLE),link=True) as (lib,selected):
        selected.collections=[n for n in lib.collections if n in {"Exterior_000291","Interior_000291"}]
    for collection in selected.collections:
        scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    result={}
    for obj in scene.objects:
        identity=obj.get("component_id","")
        name=identity.rsplit("/",1)[-1]
        if name not in NAMES or obj.type!="MESH":
            continue
        vertices=[local(obj.matrix_world@v.co) for v in obj.data.vertices]
        result[name]={"id":identity,"name":obj.name,"face_count":len(obj.data.polygons),
                      "min_suz":roundvec(min(p[k] for p in vertices) for k in range(3)),
                      "max_suz":roundvec(max(p[k] for p in vertices) for k in range(3)),
                      "material_slots":[m.name if m else None for m in obj.data.materials]}
    return result


def make_plan(terrain):
    cache={}

    def probe(u):
        if u not in cache:
            transition=max(0.,1.-(u-START)/.75)
            front=-4.522-.08*transition
            back=-4.705
            points=[]
            grade=[]
            for s in (front,back):
                sample=read_ground(terrain,s,u)
                assert sample and sample["z"]>=17.27 and sample["normal"][2]>.12,(s,u,sample)
                points.extend((world(s,u,sample["z"]-BED),world(s,u,TOP)))
                grade.append({"s":round(s,6),"u":u,**sample,"target":roundvec(world(s,u,sample["z"]))})
            cache[u]={"v":[roundvec(p) for p in points],"measurements":grade}
        return cache[u]

    def split(left,right):
        mid=round((left+right)/2.,8)
        a,b,c=[probe(u)["measurements"] for u in (left,right,mid)]
        error=max(abs((i["z"]+j["z"])*.5-k["z"]) for i,j,k in zip(a,b,c,strict=True))
        if error>.003 and right-left>.015:
            return split(left,mid)+split(mid,right)[1:]
        return [left,right]

    seed=[START]+[round(START+i*.25,6) for i in range(1,math.ceil((STOP-START)/.25))]+[STOP]
    rows=[seed[0]]
    for a,b in zip(seed,seed[1:]):
        rows.extend(split(a,b)[1:])
    verts=[p for u in rows for p in probe(u)["v"]]
    material=[]
    faces=[]
    # Watertight, with a buried bed, structural backing and solid south/north ends.
    for i in range(0,len(verts)-4,4):
        faces.extend(((i,i+4,i+5,i+1),(i+2,i+3,i+7,i+6),(i+1,i+5,i+7,i+3),(i,i+2,i+6,i+4)))
        material.extend((0,0,1,1))
    e=len(verts)-4
    faces.extend(((0,1,3,2),(e,e+2,e+3,e+1)))
    material.extend((0,0))
    if FRAME["s"][0]*FRAME["u"][1]-FRAME["s"][1]*FRAME["u"][0]<0:
        faces=[f[::-1] for f in faces]
    contacts=[p for u in rows for p in probe(u)["measurements"]]
    secondary=[{k:g[k] for k in ("s","u","z","tile","target")} for g in contacts]
    for left,right in zip(rows,rows[1:]):
        for g in probe(round((left+right)/2.,8))["measurements"]:
            secondary.append({k:g[k] for k in ("s","u","z","tile","target")})
    data={"component_id":COMPONENT,"axis":FRAME,"u_limits_m":[START,STOP],"shaft_start_u":-7.702305,
          "lower_grade_measured_m":14.385667,"existing_stair_south_u":-7.440031,"slab_underside_m":17.532,
          "top_m":TOP,"bed_embed_m":BED,"front_setback_m":[.015903,.095903],"vertices":verts,
          "faces":faces,"surface_indexes":material,"source_ground_measurements":secondary,"row_checks":contacts}
    (HERE/"西廊南段实网托脚控制.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main():
    scene,ground,_=append_scene(parking=False)
    terrain=ground_bvh(ground)
    building=Audit(scene)
    s_values=(-4.82,-4.73,-4.69,-4.635,-4.58,-4.55,-4.535,-4.522,-4.515,-4.506,-4.49,-4.45,-4.40)
    u_values=[round(-21.25+i*.125,6) for i in range(108)]+[round(-7.875+i*.01,6) for i in range(46)]
    data=[]
    for u in sorted(set(u_values)):
        section=[]
        for s in s_values:
            row=read_ground(terrain,s,u)
            if row:
                trace=building.trace(world(s,u,18.),DOWN,3.85,10)
                row["s"]=s
                row["slab"]=[q["pos"][2] for q in trace if q["id"].endswith("/L2_west_portico_bearing_slab")]
                row["column"]=[q["pos"][2] for q in trace if q["id"].endswith("/west_open_rectangular_portico_colonnade")]
                section.append(row)
        data.append({"u":u,"section":section})
    make_plan(terrain)
    boxes=editable_boxes()
    result={"tiles":sorted(TILES),"measured_rim":data,"editable_component_boxes":boxes}
    (HERE/"板底、柱边和地坪的密剖.json").write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("dense under348",len(data),list(boxes),flush=True)


if __name__=="__main__":
    main()
