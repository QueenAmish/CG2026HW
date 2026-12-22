"""Read the two signed West Lake camera rays against local saved meshes only."""

from bisect import bisect_right
from collections import Counter
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
import bpy
from mathutils import Matrix,Vector

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCENE_ROOT=ROOT/"实景精修"
SURFACE=SCENE_ROOT/"装配/南校园地表与景观.blend"
BUILDINGS=SCENE_ROOT/"装配/实网格"
INDEX=SCENE_ROOT/"装配/构件定位"
VIEWS=SCENE_ROOT/"检查图/场景实景复核"
CODES=("000218","000267")
SURFACE_SHA="df346c903e913a778dd8f3d05d8f4e6a5c7843766e941e40869f94fe580e288d"
ROI={"W09":{"white_tip":(464,329),"white_low":(462,334),"white_right":(465,332),"mid_grey":(474,325),
            "left_grey":(452,324),"far_grey":(496,326),"lake_near":(463,345),"beside_columns":(427,319)},
     "W10":{"white_tip":(723,348),"white_low":(719,352),"white_left":(716,353),"middle_bank":(739,348),
             "middle_bank_foot":(748,358),"left_arch_bank":(648,354),"right_bank":(865,349),"water_below":(733,376)}}


def sha(file):
    with file.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def coords(seq):
    return [round(float(s),6) for s in seq]


def names(available):
    return [x for x in available if x.startswith(("E-02 N-02","E-03 N-02","E-02 N-01","R171/609/WESTLAKE/",
                                                  "R171/BRIDGE/609/")) or any(q in x for q in ("西湖石桥","园西湖桥","西湖桥","小西湖"))]


def append_scene(figsize=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    with bpy.data.libraries.load(str(SURFACE),link=True) as (available,selected):
        selected.objects=names(available.objects)
    chosen=[x for x in selected.objects if x is not None]
    for obj in chosen:
        scene.collection.objects.link(obj)
    if figsize:
        for code in CODES:
            use=[f"R17_Out_{code}",f"R17_In_{code}"]
            with bpy.data.libraries.load(str(BUILDINGS/(code+".blend")),link=True) as (available,part):
                part.collections=[n for n in use if n in available.collections]
            for c in part.collections:
                scene.collection.children.link(c)
    bpy.context.view_layer.update()
    return scene,chosen


class Reader:
    def __init__(self,scene):
        self.scene=scene
        self.index={}
        for code in CODES:
            with gzip.open(INDEX/(code+".json.gz"),"rt",encoding="utf-8") as f:
                table=json.load(f)
            for rows in table["parts"].values():
                for row in rows:
                    mapped=dict(zip(table["columns"],row,strict=True))
                    self.index.setdefault(mapped["mesh"],[]).append(mapped)
        for key,rows in self.index.items():
            rows.sort(key=lambda r:r["face_start"])
            self.index[key]=([r["face_start"] for r in rows],rows)
        bpy.context.view_layer.update()
        self.deps=bpy.context.evaluated_depsgraph_get()

    def owner(self,obj,face):
        if obj.name in self.index:
            starts,rows=self.index[obj.name]
            j=bisect_right(starts,face)-1
            if j>=0 and face<rows[j]["face_start"]+rows[j]["face_count"]:
                return rows[j]["component_id"],face-rows[j]["face_start"]
        return obj.get("component_id") or obj.name,face

    def trace(self,eye,axis,count=1,maximum=92.):
        hits=[]
        start=eye
        for _ in range(32):
            remain=maximum-(start-eye).length
            if remain<=0.:
                break
            ok,p,n,i,obj,_=self.scene.ray_cast(self.deps,start,axis,distance=remain)
            if not ok:
                break
            if obj.type=="MESH" and not obj.hide_render:
                key,source_face=self.owner(obj,i)
                face=obj.data.polygons[i]
                mat=obj.material_slots[face.material_index].material if len(obj.material_slots)>face.material_index else None
                vertices=[coords(obj.matrix_world @ obj.data.vertices[j].co) for j in face.vertices]
                hits.append({"key":key,"mesh":obj.name,"face":i,"original_component_face":source_face,
                             "slot":face.material_index,"material":mat.name if mat else None,
                             "rgb_linear_preview":coords(mat.diffuse_color[:3]) if mat else None,
                             "xyz":coords(p),"normal":coords(n),"polygon_world":vertices,
                             "distance_m":round((p-eye).length,6)})
                if len(hits)>=count:
                    break
            start=p+axis*.0013
        return hits


def view(scene,name):
    label=VIEWS/(name+"_日间复核")
    data=json.loads(label.with_suffix(".json").read_text(encoding="utf-8"))
    with label.with_suffix(".png").open("rb") as f:
        w,h=struct.unpack(">II",f.read(24)[16:24])
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.resolution_percentage=100
    camera=bpy.data.cameras.new(name)
    camera.lens=data["lens"]
    obj=bpy.data.objects.new(name,camera)
    scene.collection.objects.link(obj)
    scene.camera=obj
    obj.matrix_world=Matrix(data["projection"])
    bpy.context.view_layer.update()
    return obj,w,h,data


def axis_for(scene,camera,w,h,pixel):
    corners=camera.data.view_frame(scene=scene)
    x,y=pixel
    left,right=min(q.x for q in corners),max(q.x for q in corners)
    low,top=min(q.y for q in corners),max(q.y for q in corners)
    v=Vector((left+(x+.5)/w*(right-left),top-(y+.5)/h*(top-low),corners[0].z))
    return (camera.matrix_world.to_3x3()@v).normalized()


def diagnose(scene,name):
    camera,w,h,original=view(scene,name)
    reader=Reader(scene)
    eye=camera.matrix_world.translation
    sample={}
    for key,pixel in ROI[name].items():
        direction=axis_for(scene,camera,w,h,pixel)
        direct=reader.trace(eye,direction,5)
        bounce=[]
        if direct and any(s in (direct[0]["material"] or "") for s in ("园西湖","water","水面","wLake")):
            normal=Vector(direct[0]["normal"])
            reflected=(direction-2*direction.dot(normal)*normal).normalized()
            bounce=reader.trace(Vector(direct[0]["xyz"])+reflected*.009,reflected,3)
        sample[key]={"pixel":list(pixel),"along":direct,"reflected":bounce}
    center=ROI[name]["white_tip"]
    dense=[]
    width,height=(14,11)
    for i in range(center[0]-width,center[0]+width+1,2):
        for j in range(center[1]-height,center[1]+height+1,2):
            hs=reader.trace(eye,axis_for(scene,camera,w,h,(i,j)),1)
            dense.append({"pixel":[i,j],"first":hs[0] if hs else None})
    return {"resolution":[w,h],"camera_world_matrix":original["projection"],"actual_property_lens_mm":original["lens"],
            "original_output_sha256":original["h"],"named_samples":sample,"dense_first_surfaces":dense}


def main():
    actual=sha(SURFACE)
    assert actual==SURFACE_SHA
    scene,objects=append_scene()
    cases={name:diagnose(scene,name) for name in ROI}
    report={"signed_surface_sha256":actual,"append_only":True,"surface_objects":[[o.name,o.get("component_id")] for o in objects],
            "buildings":{c:sha(BUILDINGS/(c+".blend")) for c in CODES},"views":cases}
    (HERE/"原双机位像素首击与反射复核.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("selected public",[(o.name,o.get("component_id")) for o in objects],flush=True)
    for name,case in cases.items():
        for key,x in case["named_samples"].items():
            print(name,key,x["pixel"],[(k["key"],k["xyz"],k["material"]) for k in x["along"][:2]],flush=True)
        print("outer samples",name,Counter((d["first"] or {}).get("key") for d in case["dense_first_surfaces"]),flush=True)


if __name__=="__main__":main()
