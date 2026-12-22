"""Read the original 124 hall rays, slab edge and lamp channels without modifying the asset."""

from bisect import bisect_right
from collections import Counter
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CODE="000284"
SOURCE=ROOT/"实景精修/建筑/材质库/000284.blend"
PACKED=ROOT/"实景精修/装配/实网格/000284.blend"
INDEX=ROOT/"实景精修/装配/构件定位/000284.json.gz"
PLAN=ROOT.parent/"全校高精度白模/批次20/000284_408栋生命科学楼1号楼/开工图坐标.json"
VIEW=ROOT/"建筑/原灯名复核/000284-124会议厅-同向样张.json"
PATCH="r171_408_hall_mount"
RIG="L1.124.AV_AND_ACOUSTICS"
CAP="COURT.TWO_LOW_CAPS_AND_2F_RING"
ROOM="PART.L1.124"
LAMPS=(48,60,72,84,96)
controls=json.loads(PLAN.read_text(encoding="utf-8"))
O=Vector((*controls["origin_xy_m"],0.))
U=Vector((*controls["u_axis"],0.))
V=Vector((*controls["v_axis"],0.))
UP=Vector((0.,0.,1.))


def xyz(x,y,z):
    return O+U*x+V*y+UP*z


def local(world):
    delta=world-O
    return Vector((delta.dot(U),delta.dot(V),world.z))


def traced(coords):
    return [round(float(c),6) for c in coords]


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def source_slot(material):
    for key in ("r17_source_surface","r17_finish_review_source","r17_appearance_source_name"):
        name=material.get(key)
        if isinstance(name,str) and name:
            return name.casefold().split("/")[-1].strip()
        if isinstance(name,bpy.types.Material):
            return name.name.casefold().split("/")[-1].strip()
    return material.name.casefold().split("/")[-1].strip()


class Saved:
    def __init__(self,scene):
        self.scene=scene
        self.parts={}
        self.reverse={}
        packed=bpy.data.collections.get("R17_In_000284")
        if packed and any(scene.objects.get(o.name) for o in packed.all_objects):
            self.mode="packed"
            with gzip.open(INDEX,"rt",encoding="utf-8") as stream:
                table=json.load(stream)
            if not table["part_id"].endswith(CODE):
                raise ValueError("Packed localization table does not belong to 000284")
            for c in ("R17_In_000284","R17_Out_000284"):
                for values in table["parts"].get(c,[]):
                    row=dict(zip(table["columns"],values,strict=True))
                    obj=scene.objects.get(row["mesh"])
                    if obj and obj.type=="MESH":
                        row["object"]=obj
                        self.parts[row["component_id"]]=row
        else:
            self.mode="editable"
            for obj in scene.objects:
                key=obj.get("component_id")
                if obj.type=="MESH" and key and not obj.get(PATCH) and not obj.get("r171_recovered_original_fittings"):
                    self.parts[key]={"component_id":key,"object":obj,"mesh":obj.name,"face_start":0,
                                     "face_count":len(obj.data.polygons),"vertex_start":0,"vertex_count":len(obj.data.vertices)}
        items={}
        for p in self.parts.values():
            items.setdefault(p["mesh"],[]).append(p)
        for name,parts in items.items():
            rows=sorted(parts,key=lambda t:t["face_start"])
            self.reverse[name]=([r["face_start"] for r in rows],rows)
        bpy.context.view_layer.update()
        self.deps=bpy.context.evaluated_depsgraph_get()

    def piece(self,obj,p):
        starts,rows=self.reverse.get(obj.name,([],[]))
        i=bisect_right(starts,p)-1
        item=rows[i] if i>=0 else None
        if item and p<item["face_start"]+item["face_count"]:
            return item["component_id"],p-item["face_start"]
        return obj.get("component_id") or obj.name,p

    def ray(self,origin,direction,length,original=True):
        start=origin
        for _ in range(24):
            remaining=length-(start-origin).length
            if remaining<=0:
                return None
            ok,p,n,i,obj,_=self.scene.ray_cast(self.deps,start,direction,distance=remaining)
            if not ok:
                return None
            if not obj.hide_render and (not original or not (obj.get(PATCH) or obj.get("r171_recovered_original_fittings"))):
                name,face=self.piece(obj,i)
                polygon=obj.data.polygons[i]
                material=obj.material_slots[polygon.material_index].material
                return {"component":name,"face":face,"point_m":traced(local(p)),"world_m":traced(p),
                        "normal":traced(n),"material":source_slot(material) if material else None}
            start=p+direction*.0011
        raise ValueError("Ray could not leave the lighting or mount overlay")

    def geometry(self,code):
        row=self.parts[code]
        obj=row["object"]
        start=row["vertex_start"]
        pts=[obj.matrix_world @ v.co for v in obj.data.vertices[start:start+row["vertex_count"]]]
        first=row["face_start"]
        faces=[tuple(j-start for j in f.vertices) for f in obj.data.polygons[first:first+row["face_count"]]]
        if any(not 0<=j<len(pts) for f in faces for j in f):
            raise ValueError(f"Range no longer matches {code}")
        return pts,faces

    def tree(self,code):
        return BVHTree.FromPolygons(*self.geometry(code))

    def lamp_faces(self):
        row=self.parts[RIG]
        obj=row["object"]
        out={}
        for index in LAMPS:
            p=obj.data.polygons[row["face_start"]+index]
            m=obj.material_slots[p.material_index].material
            pts=[local(obj.matrix_world @ obj.data.vertices[v].co) for v in p.vertices]
            if len(pts)!=4 or not 1.75<p.area<1.79 or not m or source_slot(m)!="white":
                raise ValueError(f"The registered 408 light face no longer matches, face {index}")
            out[index]={"range_x":[round(min(v.x for v in pts),6),round(max(v.x for v in pts),6)],
                        "y":round(sum(v.y for v in pts)/len(pts),6),"lens_z":round(sum(v.z for v in pts)/len(pts),6)}
        return out


def camera(scene):
    view=json.loads(VIEW.read_text(encoding="utf-8"))
    data=bpy.data.cameras.new("124 原会议厅视角")
    obj=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(obj)
    obj.matrix_world=Matrix(view["camera_world_matrix"])
    data.lens=view["focal_length_mm"]
    data.clip_start=.06
    scene.render.resolution_x,scene.render.resolution_y=view["pixels"]
    scene.render.resolution_percentage=100
    scene.camera=obj
    bpy.context.view_layer.update()
    return obj


def pixel_rays(saved, view,original=True):
    frame=view.data.view_frame(scene=saved.scene)
    left,right=min(p.x for p in frame),max(p.x for p in frame)
    bottom,top=min(p.y for p in frame),max(p.y for p in frame)
    depth=frame[0].z
    width=saved.scene.render.resolution_x
    height=saved.scene.render.resolution_y
    matrix=view.matrix_world
    samples=[]
    for y in range(80,181,7):
        for x in range(510,669,8):
            to=matrix.to_3x3()@Vector((left+(right-left)*(x+.5)/width,top-(top-bottom)*(y+.5)/height,depth))
            direction=to.normalized()
            start=matrix.translation+.06*direction
            hit=saved.ray(start,direction,65.,original=original)
            samples.append({"pixel":[x,y],"hit":hit})
    return samples


def section(saved):
    deck=saved.tree(CAP)
    slices=[]
    for y in (29.2,31.,33.1,36.05,39.,41.96,44.97,47.72,50.84,51.15):
        for x in (27.35,27.75,28.3,29.3,34.,39.,42.,43.8,44.0,44.2,44.4,44.6,44.77,44.86):
            cap,_,face,_=deck.ray_cast(xyz(x,y,21.90),UP,2.70)
            trial=saved.ray(xyz(x,y,22.06),UP,3.)
            slices.append({"x":x,"y":y,"low_cap":None if cap is None else [face,round(cap.z,6)],"first_up_hit":trial})
    return slices


if __name__=="__main__":
    scene=load(PACKED)
    eye=camera(scene)
    saved=Saved(scene)
    hits=pixel_rays(saved,eye)
    sliced=section(saved)
    report={"code":CODE,"source_sha256":sha(PACKED),"camera_m":[list(row) for row in eye.matrix_world],
            "first_camera_hits":hits,"ceiling_sections":sliced,"saved_lamp_intact":saved.lamp_faces()}
    (HERE/"黑带像素定位与原件剖查.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("camera hits",Counter(s["hit"]["component"] if s["hit"] else "SKY" for s in hits),flush=True)
    print("section east",[(row["x"],row["y"],row["low_cap"],row["first_up_hit"]["component"] if row["first_up_hit"] else None)
                         for row in sliced if row["x"]>=43.8 and row["y"] in (33.1,39.,44.97,50.84)],flush=True)
