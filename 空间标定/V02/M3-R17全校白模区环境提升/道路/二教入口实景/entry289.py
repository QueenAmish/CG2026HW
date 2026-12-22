"""Reversible N14 entry support and planter facing. The receiving building remains intact."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry289_data import ASSET, GROUP, N14, RECEIPT, REGISTRY, cid, read, xy


FLAG="r171_n14_entry_patch"
EXTERIOR="R17/DISPLAY/R17_Out_000289_000"
SUPPORT="R171/000289/N14/LANDING-SUPPORT"
FACE_SETS={"SITE-west-approach-decks","SITE-west-rail","SITE-west-planters",
           "SITE-west-planter-coping","SITE-west-canopy"}


def group(scene):
    return next((c for c in scene.collection.children if c.get(FLAG)==1),None)


def target(scene):
    matches=[o for o in scene.objects if cid(o)==EXTERIOR or o.name=="R17_Out_000289_000"]
    if len(matches)!=1:
        raise ValueError(f"N14 应有一张签名建筑外部网格，实际 {len(matches)}")
    return matches[0]


def original_faces(obj):
    rows=read(REGISTRY)["parts"]["R17_Out_000289"]
    ranges={r[0]:range(r[5],r[5]+r[6]) for r in rows if r[0] in FACE_SETS}
    if set(ranges)!=FACE_SETS or any(end.stop>len(obj.data.polygons) for end in ranges.values()):
        raise ValueError("N14 源构件定位索引与外部网格不符")
    return ranges


def source_digest(obj):
    results={}
    mat=obj.matrix_world
    for key,indices in original_faces(obj).items():
        rows=[]
        for idx in indices:
            poly=obj.data.polygons[idx]
            rows.append([idx,list(poly.vertices),[[round(t,6) for t in mat@obj.data.vertices[i].co]
                                                    for i in poly.vertices]])
        results[key]=sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()
    return results


def digest(obj):
    mat=obj.matrix_world
    v=[[round(q,6) for q in mat@p.co] for p in obj.data.vertices]
    f=[list(p.vertices) for p in obj.data.polygons]
    return sha256(json.dumps((v,f),separators=(",",":")).encode()).hexdigest()


def apply(scene):
    scene.view_layers[0].update()
    existing=group(scene)
    if existing:
        return {"applied":False,"objects":len(existing.objects)}
    if source_digest(target(scene))!=read(RECEIPT)["original_fingerprints"]:
        raise ValueError("N14 原踏步、扶手、花池或雨篷已更版，先核同坐标")
    ready=bpy.data.collections.get(GROUP)
    if ready is None:
        with bpy.data.libraries.load(str(ASSET),link=False) as (old,new):
            new.collections=[GROUP] if GROUP in old.collections else []
        if not new.collections:
            raise ValueError("N14 独立库没有原签接入集合")
        ready=new.collections[0]
    if ready.get(FLAG)!=1:
        raise ValueError("N14 集合签名标记不符")
    scene.collection.children.link(ready)
    return {"applied":True,"objects":len(ready.objects)}


def rollback(scene):
    ready=group(scene)
    if ready is not None:
        scene.collection.children.unlink(ready)
    return {"unlinked":bool(ready)}


def camera_hits(scene):
    pose=read(N14)
    location=Vector(pose["eye"])
    rotation=Matrix(pose["projection"]).to_3x3()
    deps=bpy.context.evaluated_depsgraph_get()
    records=[]
    for x in (488,494,500,506):
        for y in (277,281,285,288):
            direction=rotation@Vector(((x+.5-414)*36/828/28,(259-y-.5)*36/828/28,-1))
            hit,p,_,_,ob,_=scene.ray_cast(deps,location,direction.normalized(),distance=80)
            records.append({"pixel":[x,y],"id":cid(ob) if hit else None,
                            "world":[round(a,6) for a in p] if hit else None})
    return records


def travel_bvh(source):
    vertices=[];faces=[]
    xf=source.matrix_world
    for key in ("SITE-west-approach-decks","SITE-west-rail"):
        for f in original_faces(source)[key]:
            poly=source.data.polygons[f]
            faces.append(tuple(range(len(vertices),len(vertices)+len(poly.vertices))))
            vertices.extend(xf@source.data.vertices[i].co for i in poly.vertices)
    return BVHTree.FromPolygons(vertices,faces,epsilon=0)


def check_routes(source,objects):
    original=travel_bvh(source)
    add={}
    for obj in objects:
        m=obj.matrix_world
        add[cid(obj)]=BVHTree.FromPolygons([m@v.co for v in obj.data.vertices],
                                           [tuple(p.vertices) for p in obj.data.polygons],epsilon=0)
    issue=[]
    station_count=0
    for a,b,v in ((-3.0,5.55,29.98),(6.30,16.12,31.55),(14.53,16.12,34.11),(16.20,20.85,35.31)):
        for i in range(23):
            u=a+(b-a)*i/22
            point=xy(u,v)
            loc=Vector((*point,10))
            hit,*_=original.ray_cast(loc,Vector((0,0,-1)),4.)
            station_count+=1
            if hit is None:
                issue.append([u,v,"源踏板或坡面未命中"])
                continue
            for key,mesh in add.items():
                patch,*_=mesh.ray_cast(loc,Vector((0,0,-1)),4.)
                if patch and patch.z>=hit.z-.002:
                    issue.append([u,v,key,"净空有新增部件"])
    return station_count,issue


def section(scene,source,insert):
    old_faces=original_faces(source)["SITE-west-approach-decks"]
    transform=source.matrix_world
    points=[]
    faces=[]
    for idx in old_faces:
        polygon=source.data.polygons[idx]
        faces.append(tuple(range(len(points),len(points)+len(polygon.vertices))))
        points.extend(transform@source.data.vertices[v].co for v in polygon.vertices)
    deck=BVHTree.FromPolygons(points,faces,epsilon=0.)
    terrain_object=next(o for o in scene.objects if cid(o)=="CAMPUS/TERRAIN/0/1/0")

    def tree(obj):
        mat=obj.matrix_world
        return BVHTree.FromPolygons([mat@v.co for v in obj.data.vertices],
                                     [tuple(f.vertices) for f in obj.data.polygons],epsilon=0.)

    ground,new=tree(terrain_object),tree(insert)

    def level(bvh,station,across,up):
        pos=Vector((*xy(station,across),6.83 if up else 9.30))
        result,*_=bvh.ray_cast(pos,Vector((0.,0.,1. if up else -1.)),2.58)
        return round(result.z,6) if result else None

    checks=[]
    for u in (14.48,14.82,15.13,15.48,15.76,16.07,16.24,16.53):
        for v in (32.43,32.81,33.24):
            soil=level(ground,u,v,False)
            bottom=level(new,u,v,True)
            if soil is None or bottom is None:
                checks.append({"u":u,"v":v,"embedding_m":None})
            else:
                checks.append({"u":u,"v":v,"embedding_m":round(soil-bottom,6)})
    seat=[]
    for v in (32.47,32.84,33.22):
        soffit=level(deck,16.38,v,True)
        cap=level(new,16.38,v,False)
        seat.append({"v":v,"existing_soffit":soffit,"insert_top":cap,
                     "engagement_m":round(cap-soffit,6) if cap is not None and soffit is not None else None})
    rows={}
    for k,v in (("原右坡道",31.5557),("接缝中部",32.825),("原上台阶",34.11)):
        line=[]
        for i in range(140):
            u=13.9+i*.025
            line.append([u,level(ground,u,v,False),level(deck,u,v,False),level(deck,u,v,True),
                         level(new,u,v,False),level(new,u,v,True)])
        rows[k]=line
    passed=all(r["embedding_m"] is not None and .010<r["embedding_m"]<.075 for r in checks)
    passed=passed and all(r["engagement_m"] is not None and 0<=r["engagement_m"]<.004 for r in seat)
    return {"passed":passed,"terrain_embedding":checks,"soffit_bearing":seat,"profiles":rows}


def review_geometry(scene):
    ready=group(scene)
    if ready is None:
        return {"passed":False,"reason":"二教接地增量未追加"}
    scene.view_layers[0].update()
    expected=read(RECEIPT)
    source=target(scene)
    preserved=source_digest(source)==expected["original_fingerprints"]
    ids={cid(obj):digest(obj) for obj in ready.objects}
    matched=ids==expected["added_fingerprints"] and len(ready.objects)==len(ids)
    stations,route=check_routes(source,list(ready.objects))
    hit=camera_hits(scene)
    affected={tuple(row["pixel"]) for row in expected["n14_before"]
              if row["id"]==EXTERIOR or row["id"]=="R17_Out_000289_000"}
    covered=sum(h["id"]==SUPPORT for h in hit)
    center_test=next(h for h in hit if h["pixel"]==[494,281])["id"]==SUPPORT
    support=next((o for o in ready.objects if cid(o)==SUPPORT),None)
    bearing=section(scene,source,support) if support else {"passed":False}
    return {"passed":preserved and matched and not route and center_test and covered>=10 and bearing["passed"],
            "original_components_preserved":preserved,"objects":len(ids),"geometry_hash_match":matched,
            "route_stations":stations,"route_errors":route,"formerly_dark_screen_samples":len(affected),
            "front_support_screen_hits":covered,"n14_pixel_results":hit,"bearing_section":bearing}


def review(scene):
    result=review_geometry(scene)
    ready=group(scene)
    details=sorted({s.material.name for obj in ready.objects for s in obj.material_slots if s.material}) if ready else []
    result["finish_materials"]=details
    result["passed"]=result["passed"] and bool(details) and all(m.startswith("R17.1 二教西口 · ") for m in details)
    return result
