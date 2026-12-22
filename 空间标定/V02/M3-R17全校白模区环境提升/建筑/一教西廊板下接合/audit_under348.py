"""Identify underside exposures from both accepted cameras and the actual 348/ground solids."""

from bisect import bisect_right
from collections import defaultdict
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ENV=ROOT/"实景精修/装配/南校园地表与景观.blend"
AREA=ROOT/"工作/精修/分栋查地/末版地表坐标/场地索引.json"
BUILDING=ROOT/"实景精修/装配/实网格/000291.blend"
EDITABLE=ROOT/"实景精修/建筑/材质库/000291.blend"
INDEX=ROOT/"实景精修/装配/构件定位/000291.json.gz"
AXIS=ROOT/"预审/一教坡面与压边.json.gz"
VIEWS=ROOT/"工作/精修/站位初样"
APRONS=ROOT/"道路/一教西门收口/一教西门收口独立增量.blend"
PARKING=ROOT/"工作/精修/一教西廊通勤车布局R2.blend"
FRAME=json.loads(gzip.decompress(AXIS.read_bytes()).decode("utf-8"))["axis"]
ORIGIN=Vector(FRAME["toe"])
S=Vector(FRAME["s"])
U=Vector(FRAME["u"])


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def roundvec(value):
    return [round(float(x),6) for x in value]


def world(s,u,z):
    x,y=ORIGIN+s*S+u*U
    return Vector((x,y,z))


def local(p):
    q=Vector(p[:2])-ORIGIN
    return (q.dot(S),q.dot(U),p[2])


def append_scene(parking=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    parts=json.loads(AREA.read_text("utf-8"))["objects"]
    low=(123.,239.,12.9)
    high=(147.,272.,22.4)
    allow=[p["name"] for p in parts if all(p["maximum"][k]>=low[k] and p["minimum"][k]<=high[k] for k in range(3))]
    with bpy.data.libraries.load(str(ENV),link=True) as (_, chosen):
        chosen.objects=allow
    ground=[o for o in chosen.objects if o is not None]
    for o in ground:
        scene.collection.objects.link(o)
    with bpy.data.libraries.load(str(BUILDING),link=True) as (lib,chosen):
        chosen.collections=[n for n in lib.collections if n in {"R17_In_000291","R17_Out_000291"}]
    blocks=chosen.collections[:]
    for c in blocks:
        scene.collection.children.link(c)
    with bpy.data.libraries.load(str(APRONS),link=True) as (lib,chosen):
        chosen.collections=[n for n in lib.collections if "一教" in n]
    for c in chosen.collections:
        scene.collection.children.link(c)
        ground.extend(c.all_objects)
    if parking:
        with bpy.data.libraries.load(str(PARKING),link=True) as (lib,chosen):
            chosen.collections=lib.collections[:]
        for c in chosen.collections:
            scene.collection.children.link(c)
    bpy.context.view_layer.update()
    return scene,ground,blocks


class Audit:
    def __init__(self,scene):
        table=json.loads(gzip.decompress(INDEX.read_bytes()).decode("utf-8"))
        self.meshes=defaultdict(list)
        for rows in table["parts"].values():
            for row in rows:
                data=dict(zip(table["columns"],row,strict=True))
                self.meshes[data["mesh"]].append(data)
        self.starts={}
        for name,rows in self.meshes.items():
            rows.sort(key=lambda q:q["face_start"])
            self.starts[name]=[r["face_start"] for r in rows]
        self.scene=scene
        self.deps=bpy.context.evaluated_depsgraph_get()

    def locate(self,obj,index):
        if obj.name in self.meshes:
            start=bisect_right(self.starts[obj.name],index)-1
            if start>=0:
                row=self.meshes[obj.name][start]
                if index<row["face_start"]+row["face_count"]:
                    return row
        return {"component_id":obj.get("component_id") or obj.get("feature_id") or obj.name,"face_start":0}

    def impact(self,obj,i,p,n):
        poly=obj.data.polygons[i]
        mat=obj.material_slots[poly.material_index].material if obj.material_slots else None
        row=self.locate(obj,i)
        return {"id":row["component_id"],"role":row.get("role"),"room":row.get("room_id"),"mesh":obj.name,
                "face":i,"source_face":i-row["face_start"],"material":mat.name if mat else None,
                "pos":roundvec(p),"axes":roundvec(local(p)),"normal":roundvec(n)}

    def trace(self,start,direction,length=45.,maximum=4):
        ray=start.copy()
        found=[]
        for _ in range(maximum):
            remain=length-(ray-start).length
            if remain<=0:
                break
            ok,p,n,i,o,_=self.scene.ray_cast(self.deps,ray,direction,distance=remain)
            if not ok:
                break
            found.append(self.impact(o,i,p,n))
            ray=p+direction*.0012
        return found


def camera(name):
    base=VIEWS/f"{name}_二次合入"
    meta=json.loads(base.with_suffix(".json").read_text("utf-8"))
    with base.with_suffix(".png").open("rb") as f:
        w,h=struct.unpack(">II",f.read(24)[16:24])
    return Matrix(meta["projection"]),meta["lens"]*w/36.,w,h,meta


def direction(cam,pixel):
    m,lens,w,h,_=cam
    x,y=pixel
    v=Vector(((x+.5-w/2)/lens,(h/2-y-.5)/lens,-1.))
    return (m.to_3x3()@v).normalized()


def projected(cam,v):
    m,f,w,h,_=cam
    p=m.inverted()@v
    return [round(w/2-f*p.x/p.z,4),round(h/2+f*p.y/p.z,4)]


def ground_trees(grounds):
    trees=[]
    for obj in grounds:
        if obj.type!="MESH":
            continue
        data=obj.data
        points=[obj.matrix_world@v.co for v in data.vertices]
        faces=[tuple(f.vertices) for f in data.polygons]
        trees.append((obj,BVHTree.FromPolygons(points,faces)))
    return trees


def capture(audit,blocks,ground):
    stage=[]
    if blocks:
        objects={o for group in blocks for o in group.all_objects if o.type=="MESH"}
    else:
        objects={o for o in audit.scene.objects if o.type=="MESH" and o.get("component_id")}
    permitted={"floor","floor_finish","structure","foundation","wall","opening","door","door_frame",
               "column","column_finish","stair","stair_tread","ceiling","railing","window","window_frame"}
    for obj in sorted(objects,key=lambda q:q.name):
        verts=[obj.matrix_world@v.co for v in obj.data.vertices]
        frame=[local(v) for v in verts]
        for f in obj.data.polygons:
            points=[frame[i] for i in f.vertices]
            if not all(max(p[k] for p in points)>=lo and min(p[k] for p in points)<=hi
                       for k,(lo,hi) in enumerate(((-10.,-2.4),(-17.,-5.),(13.6,18.5)))):
                continue
            row=audit.locate(obj,f.index)
            if row.get("role",obj.get("role")) not in permitted:
                continue
            m=obj.material_slots[f.material_index].material if obj.material_slots else None
            stage.append({"id":row["component_id"],"role":row.get("role",obj.get("role")),"room":row.get("room_id"),
                          "mesh":obj.name,"face":f.index,"source_face":f.index-row["face_start"],
                          "mat":m.name if m else None,"verts":[roundvec(v) for v in points]})
    truth={}
    for obj,tree in ground_trees(ground):
        truth[obj.name]=obj.get("component_id") or obj.get("feature_id")
    return stage,truth


def main():
    scene,ground,blocks=append_scene(parking=True)
    probe=Audit(scene)
    trees=ground_trees(ground)
    plumb=[]
    down=Vector((0,0,-1))
    for u in (-16.,-14.,-13.,-12.25,-11.75,-11.5,-11.,-10.5,-10.,-9.5,-9.,-8.5,-8.,-7.8,-7.6,-7.48,-7.44,-7.38,-7.2,-7.,-6.5,-6.):
        for s in (-5.8,-5.4,-5.05,-4.76,-4.53,-4.506,-4.48,-4.32,-4.1,-3.8,-3.4,-2.9,-2.5):
            p=world(s,u,21.)
            hits=[probe.impact(o,i,q,n) for o,t in trees for q,n,i,_ in [t.ray_cast(p,down,8.)] if q is not None]
            plumb.append({"su":[s,u],"terrain":sorted(hits,key=lambda h:h["pos"][2],reverse=True),
                          "section":probe.trace(p,down,8.,7)})
    horizontal=[]
    axis=Vector((-S.x,-S.y,0.))
    for u in (-15.,-13.,-12.,-11.5,-11.,-10.5,-10.,-9.5,-9.,-8.5,-8.,-7.6,-7.44,-7.35,-6.6):
        for z in (14.50,14.8,15.4,16.,16.5,16.9,17.10,17.25,17.40,17.5,17.6,17.76):
            horizontal.append({"uz":[u,z],"first":probe.trace(world(0,u,z),axis,12.,7)})
    camera_checks={}
    for name in ("L25","L26"):
        cam=camera(name)
        tests=[]
        for u in (-12.,-11.5,-11.,-10.5,-10.,-9.5,-9.,-8.5,-8.,-7.6,-7.44,-7.25,-6.5):
            for z in (17.05,17.15,17.25,17.35,17.43,17.49,17.55,17.65,17.765):
                pix=projected(cam,world(-4.506,u,z))
                if 0<=pix[0]<cam[2] and 0<=pix[1]<cam[3]:
                    trace=probe.trace(cam[0].translation,direction(cam,(pix[0]-.5,pix[1]-.5)),40.,5)
                    tests.append({"uz":[u,z],"pixel":pix,"hits":trace})
        camera_checks[name]={"width_height":list(cam[2:4]),"lens_mm":cam[4]["lens"],
                             "matrix":[list(r) for r in cam[0]],"samples":tests}
    faces,truth=capture(probe,blocks,ground)
    result={"sources":{"area":digest(ENV),"aggregated_348":digest(BUILDING),"editable_348":digest(EDITABLE),
                       "old_axis":digest(AXIS),"apron":digest(APRONS),"parking":digest(PARKING)},"axis":FRAME,
            "ground_objects":truth,"vertical":plumb,"horizontal":horizontal,"views":camera_checks,
            "local_signed_faces":faces}
    raw=(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf-8")
    (HERE/"一教西南实网端口与三向射线.json.gz").write_bytes(gzip.compress(raw,mtime=0))
    print("under348",len(plumb),len(horizontal),len(faces),[(k,len(q["samples"])) for k,q in camera_checks.items()],len(raw),flush=True)


if __name__=="__main__":
    main()
