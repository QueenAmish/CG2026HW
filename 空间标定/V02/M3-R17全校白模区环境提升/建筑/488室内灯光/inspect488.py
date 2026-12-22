"""Read the L01 entry, L02 corridor and one original dorm room from the packed 488 mesh."""

from bisect import bisect_right
import gzip
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PART="000137"
PACKED=ROOT/"实景精修/装配/实网格/000137.blend"
INDEX=ROOT/"实景精修/装配/构件定位/000137.json.gz"
DESIGN=ROOT.parent/"全校高精度白模/批次22/000137_研究生宿舍/layout.json"
FRAME=json.loads(DESIGN.read_text(encoding="utf-8"))
O=Vector((*FRAME["origin"],0.))
U=Vector((*FRAME["east"],0.))
V=Vector((*FRAME["north"],0.))
UP=Vector((0.,0.,1.))
FAN="L02-ES-01-air-conditioner-and-fan"


def xyz(u,v,z):
    return O+U*u+V*v+UP*z


def local(world):
    p=world-O
    return Vector((p.dot(U),p.dot(V),world.z))


def rounded(values):
    return [round(float(value),6) for value in values]


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


class Saved:
    def __init__(self,scene):
        self.scene=scene
        self.pieces={}
        self.by_mesh={}
        bpy.context.view_layer.update()
        self.deps=bpy.context.evaluated_depsgraph_get()
        indoor=bpy.data.collections.get("R17_In_000137")
        if not indoor or not any(scene.objects.get(o.name) for o in indoor.all_objects):
            return
        with gzip.open(INDEX,"rt",encoding="utf-8") as f:
            data=json.load(f)
        if not data["part_id"].endswith(PART):
            raise ValueError("Wrong packed component table for 488")
        groups={}
        for group in ("R17_Out_000137","R17_In_000137"):
            for values in data["parts"].get(group,[]):
                row=dict(zip(data["columns"],values,strict=True))
                obj=scene.objects.get(row["mesh"])
                if obj and obj.type=="MESH":
                    row["object"]=obj
                    self.pieces[row["component_id"]]=row
                    groups.setdefault(obj.name,[]).append(row)
        for name,parts in groups.items():
            rows=sorted(parts,key=lambda part:part["face_start"])
            self.by_mesh[name]=([r["face_start"] for r in rows],rows)

    def face(self,obj,index):
        starts,rows=self.by_mesh.get(obj.name,([],[]))
        j=bisect_right(starts,index)-1
        row=rows[j] if j>=0 and index<starts[j]+rows[j]["face_count"] else None
        return row["component_id"] if row else obj.get("component_id") or obj.name

    def ray(self,origin,direction,limit):
        point=origin
        for _ in range(20):
            distance=limit-(point-origin).length
            if distance<=0.:
                return None
            hit,p,n,face,obj,_=self.scene.ray_cast(self.deps,point,direction,distance=distance)
            if not hit:
                return None
            if not (obj.hide_render or obj.get("r171_488_room_light")):
                return self.face(obj,face),p,n,face
            point=p+direction*.0011
        raise ValueError("The test ray could not exit the local 488 fitting envelope")

    def geometry(self,component):
        row=self.pieces[component]
        obj=row["object"]
        first=row["vertex_start"]
        verts=[obj.matrix_world @ v.co for v in obj.data.vertices[first:first+row["vertex_count"]]]
        start=row["face_start"]
        faces=[tuple(i-first for i in p.vertices) for p in obj.data.polygons[start:start+row["face_count"]]]
        if any(not 0<=i<len(verts) for face in faces for i in face):
            raise ValueError(f"A face is outside the original 488 component range: {component}")
        return verts,faces

    def tree(self,component):
        return BVHTree.FromPolygons(*self.geometry(component))


PROBES=(
    ("entry",27.15,.70,15.81),("desk",27.15,2.40,15.81),("return",27.05,3.50,15.81),
    ("neck",25.66,4.96,15.81),("lift-first",24.98,6.18,15.81),
    ("lift-front",24.98,8.70,15.81),("stair-first",24.94,11.52,15.81),
    ("east-pass-a",25.86,12.30,19.21),("east-pass-b",28.14,12.35,19.21),
    ("east-pass-c",31.57,12.35,19.21),("east-pass-d",36.02,12.35,19.21),
    ("dorm-room",28.00,10.24,19.21),
)


if __name__=="__main__":
    saved=Saved(load(PACKED))
    for label,u,v,floor in PROBES:
        above=saved.ray(xyz(u,v,floor+1.80),UP,2.4)
        print(label,u,v, "above",[above[0],rounded(local(above[1])),rounded(above[2])] if above else None,flush=True)
        if not above:
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                hit=saved.ray(xyz(u,v,floor+2.40),U*dx+V*dy,2.5)
                print("wall",(dx,dy),[hit[0],rounded(local(hit[1])),rounded(hit[2])] if hit else None,flush=True)
    points=[local(v) for v in saved.geometry(FAN)[0]]
    neighborhood=[p for p in points if (p.xy-Vector((28.00,8.69))).length<.65]
    print("fan",len(neighborhood),max((p.xy-Vector((28.00,8.69))).length for p in neighborhood),
          [min(p.z for p in neighborhood),max(p.z for p in neighborhood)],flush=True)
